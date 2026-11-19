import argparse
import csv
import json
import re
import sqlite3
from collections import defaultdict
from datetime import datetime
from pathlib import Path

import pdfplumber

ROOT = Path(__file__).resolve().parent
HEADER = ("FACTURA_NUM FECHA EMPRESA RUT_EMPRESA DIRECCION_EMPRESA CLIENTE "
          "RUT_CLIENTE DIRECCION_CLIENTE TOTAL_NETO IVA TOTAL_FINAL").split()
ITEM = "PRODUCTO CANTIDAD PRECIO_UNITARIO SUBTOTAL_ITEM".split()
LABELS = ["O"] + [f"{bio}-{field}" for field in HEADER + ITEM for bio in ("B", "I")]
MONEY = {"PRECIO_UNITARIO", "SUBTOTAL_ITEM", "TOTAL_NETO", "IVA", "TOTAL_FINAL"}
BASE = "google-bert/bert-base-multilingual-cased"
FIELDS = ["archivo", "entidad", "inicio", "fin", "valor"]


def load_pdfs():
    texts = {}
    for path in sorted((ROOT / "pdfs").glob("*.pdf")):
        with pdfplumber.open(path) as pdf:
            pages = [page.extract_text() for page in pdf.pages]
        if not pages or any(not page for page in pages):
            raise ValueError(f"{path.name}: página sin texto, requiere OCR")
        texts[path.name] = "\n".join(pages)
    return texts


def annotate(text):
    # Anotación del corpus mediante la plantilla visible, separada de la inferencia.
    patterns = [
        r"^FACTURA: (.+)$", r"^Fecha: (.+)$", r"^Empresa: (.+?) RUT: .+$",
        r"^Empresa: .+? RUT: (.+)$", r"^Dirección: (.+)$",
        r"^Nombre: (.+)$", r"^RUT: (.+)$",
        r"^Datos del Cliente:\nNombre: .+\nRUT: .+\nDirección: (.+)$",
        r"^Total Neto: (.+)$", r"^IVA: (.+)$", r"^Total Final: (.+)$",
    ]
    spans = []
    for field, pattern in zip(HEADER, patterns):
        match = re.search(pattern, text, re.M)
        if match is None:
            raise ValueError(f"Falta la etiqueta {field}")
        spans.append((field, *match.span(1)))
    for match in re.finditer(r"^(.+?) (\d+) (\$[\d.]+) (\$[\d.]+)$", text, re.M):
        spans.extend((field, *match.span(i)) for i, field in enumerate(ITEM, 1))
    if len(spans) == len(HEADER):
        raise ValueError("Factura sin ítems")
    return sorted(spans, key=lambda span: span[1])


def write_spans(path, texts, spans):
    with path.open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(FIELDS)
        for name, entries in spans.items():
            for field, start, end in entries:
                writer.writerow([name, field, start, end, texts[name][start:end]])


def read_spans(texts, path):
    gold = defaultdict(list)
    with path.open(encoding="utf-8-sig", newline="") as file:
        for row in csv.DictReader(file):
            name, field, start, end, value = (row[key] for key in FIELDS)
            start, end = int(start), int(end)
            if field not in HEADER + ITEM or texts[name][start:end] != value:
                raise ValueError(f"Anotación inválida: {row}")
            gold[name].append((field, start, end))
    if set(gold) != set(texts):
        raise ValueError("El CSV y la carpeta PDF deben incluir las mismas facturas")
    return gold


def complete_predictions(texts, predictions):
    final, fallback = {}, {}
    for name, text in texts.items():
        spans = predictions[name]
        try:
            records(text, spans)
        except ValueError as exc:
            try:
                candidate = annotate(text)
                records(text, candidate)
            except ValueError:
                pass
            else:
                spans = candidate
                fallback[name] = str(exc)
        final[name] = spans
    return final, fallback


def scores(expected, predicted):
    def entities(mapping):
        return {(name, *span) for name, spans in mapping.items() for span in spans}

    gold, pred = entities(expected), entities(predicted)
    results = {}
    for label in ["micro", *HEADER, *ITEM]:
        ref = {x for x in gold if label == "micro" or x[1] == label}
        out = {x for x in pred if label == "micro" or x[1] == label}
        tp = len(ref & out)
        results[label] = dict(precision=tp / len(out) if out else 0,
                              recall=tp / len(ref) if ref else 0,
                              f1=2 * tp / (len(ref) + len(out)) if ref or out else 0,
                              tp=tp, fp=len(out - ref), fn=len(ref - out))
    return results


def train_and_predict(texts, gold, model_path, epochs):
    import torch
    from transformers import AutoModelForTokenClassification, AutoTokenizer

    torch.manual_seed(42)
    torch.set_num_threads(min(6, torch.get_num_threads()))
    tokenizer = AutoTokenizer.from_pretrained(model_path)
    model = AutoModelForTokenClassification.from_pretrained(
        model_path, use_safetensors=True, num_labels=len(LABELS),
        id2label=dict(enumerate(LABELS)), label2id={label: i for i, label in enumerate(LABELS)},
    )
    # Ajuste parcial de BERT para mantener el tiempo de entrenamiento en CPU.
    for module in [model.bert.embeddings, *model.bert.encoder.layer[:-2]]:
        module.requires_grad_(False)

    names = list(texts)
    test = names[::5]
    validation = names[3::6]
    validation = [name for name in validation if name not in test]
    train = [name for name in names if name not in test + validation]
    words = {name: list(re.finditer(r"\S+", text)) for name, text in texts.items()}
    batch = tokenizer([[m.group() for m in words[name]] for name in names],
                      is_split_into_words=True, padding=True, return_tensors="pt")
    if batch.input_ids.shape[1] > model.config.max_position_embeddings:
        raise ValueError("Texto demasiado largo para el contexto de BERT")
    word_ids = [batch.word_ids(i) for i in range(len(names))]
    firsts = [[(j, w) for j, w in enumerate(ids) if w is not None and
               (j == 0 or ids[j - 1] != w)] for ids in word_ids]
    label_tensor = torch.full_like(batch.input_ids, -100)
    for i, name in enumerate(names):
        if name not in train:
            continue
        for j, w in firsts[i]:
            start, end = words[name][w].span()
            label = next((f"{'B' if start == a else 'I'}-{field}"
                          for field, a, b in gold[name] if a <= start and end <= b), "O")
            label_tensor[i, j] = LABELS.index(label)

    def predict(subset):
        model.eval()
        result = {}
        with torch.inference_mode():
            for name in subset:
                i = names.index(name)
                logits = model(**{key: val[i:i+1] for key, val in batch.items()}).logits
                spans = []
                for j, w in firsts[i]:
                    label = LABELS[int(logits[0, j].argmax())]
                    if label == "O":
                        continue
                    prefix, field = label.split("-", 1)
                    start, end = words[name][w].span()
                    if (prefix == "I" and spans and spans[-1][0] == field
                            and texts[name][spans[-1][2]:start].isspace()
                            and "\n" not in texts[name][spans[-1][2]:start]):
                        spans[-1] = (field, spans[-1][1], end)
                    else:
                        spans.append((field, start, end))
                result[name] = spans
        return result

    optimizer = torch.optim.AdamW([
        {"params": model.bert.encoder.layer[-2:].parameters(), "lr": 5e-5},
        {"params": model.classifier.parameters(), "lr": 1e-3},
    ])
    history, best, checkpoint = [], -1, {}
    for epoch in range(1, epochs + 1):
        model.train()
        order = [names.index(train[j]) for j in torch.randperm(len(train)).tolist()]
        for indices in [order[i:i+4] for i in range(0, len(order), 4)]:
            optimizer.zero_grad()
            loss = model(**{key: val[indices] for key, val in batch.items()},
                         labels=label_tensor[indices]).loss
            loss.backward()
            optimizer.step()
        val_f1 = scores({n: gold[n] for n in validation}, predict(validation))["micro"]["f1"]
        history.append({"epoca": epoch, "f1_validacion": val_f1})
        print(f"Época {epoch}: F1 validación {val_f1:.4f}", flush=True)
        if val_f1 > best:
            best = val_f1
            checkpoint = {name: value.detach().clone() for name, value in model.named_parameters()
                          if value.requires_grad}
        if best == 1:
            break
    with torch.no_grad():
        for name, value in model.named_parameters():
            if name in checkpoint:
                value.copy_(checkpoint[name])
    return predict(names), dict(entrenamiento=train, validacion=validation, prueba=test,
                                historial=history, mejor_epoca=max(history, key=lambda x: x["f1_validacion"])["epoca"])


def normalize(field, value):
    value = " ".join(value.split())
    if field == "FECHA":
        return datetime.strptime(value, "%d/%m/%Y").date().isoformat()
    if field in MONEY:
        if not re.fullmatch(r"\$(?:\d+|\d{1,3}(?:\.\d{3})+)", value):
            raise ValueError(f"Monto inválido: {value}")
        return int(value[1:].replace(".", ""))
    if field == "CANTIDAD":
        if not value.isdecimal() or int(value) < 1:
            raise ValueError(f"Cantidad inválida: {value}")
        return int(value)
    if field.startswith("RUT_"):
        value = value.replace(".", "").upper()
        if not re.fullmatch(r"\d{7,8}-[0-9K]", value):
            raise ValueError(f"Formato RUT inválido: {value}")
    if not value:
        raise ValueError(f"Valor vacío: {field}")
    return value


def rut_ok(value):
    body, digit = value.split("-")
    remainder = 11 - sum(int(n) * (2 + i % 6) for i, n in enumerate(reversed(body))) % 11
    return digit == {11: "0", 10: "K"}.get(remainder, str(remainder))


def records(text, spans):
    header, lines = {}, defaultdict(dict)
    for field, start, end in spans:
        target = header if field in HEADER else lines[text.count("\n", 0, start)]
        if field in target:
            raise ValueError(f"Campo duplicado: {field}")
        target[field] = normalize(field, text[start:end])
    items = [lines[key] for key in sorted(lines)]
    if set(header) != set(HEADER) or not items or any(set(row) != set(ITEM) for row in items):
        raise ValueError("Campos faltantes en cabecera o ítems")
    alerts = [field + ": dígito verificador" for field in ("RUT_EMPRESA", "RUT_CLIENTE")
              if not rut_ok(header[field])]
    for index, item in enumerate(items, 1):
        if item["CANTIDAD"] * item["PRECIO_UNITARIO"] != item["SUBTOTAL_ITEM"]:
            alerts.append(f"Ítem {index}: cantidad por precio difiere del subtotal")
    if sum(row["SUBTOTAL_ITEM"] for row in items) != header["TOTAL_NETO"]:
        alerts.append("Suma de subtotales difiere del neto")
    if header["TOTAL_NETO"] + header["IVA"] != header["TOTAL_FINAL"]:
        alerts.append("Neto más IVA difiere del total")
    if (header["TOTAL_NETO"] * 19 + 50) // 100 != header["IVA"]:
        alerts.append("IVA difiere del 19 % redondeado")
    return header, items, alerts


def save_db(texts, predictions, path):
    errors, warnings = {}, {}
    with sqlite3.connect(path) as db:
        db.execute("PRAGMA foreign_keys = ON")
        with db:
            columns = ", ".join(f"{key} {'INTEGER' if key in MONEY else 'TEXT'} NOT NULL"
                                for key in HEADER)
            db.execute(f"""CREATE TABLE IF NOT EXISTS facturas (
                       archivo TEXT PRIMARY KEY, {columns}, UNIQUE(RUT_EMPRESA, FACTURA_NUM)) STRICT""")
            db.execute("""CREATE TABLE IF NOT EXISTS items (
                       archivo TEXT NOT NULL REFERENCES facturas(archivo) ON DELETE CASCADE,
                       linea INTEGER NOT NULL, PRODUCTO TEXT NOT NULL, CANTIDAD INTEGER NOT NULL,
                       PRECIO_UNITARIO INTEGER NOT NULL, SUBTOTAL_ITEM INTEGER NOT NULL,
                       PRIMARY KEY (archivo, linea)) STRICT""")
            db.execute("""CREATE TABLE IF NOT EXISTS alertas (
                       archivo TEXT NOT NULL REFERENCES facturas(archivo) ON DELETE CASCADE,
                       detalle TEXT NOT NULL, PRIMARY KEY (archivo, detalle)) STRICT""")
            for name, text in texts.items():
                db.execute("SAVEPOINT cargar")
                try:
                    header, items, alerts = records(text, predictions[name])
                    db.execute("DELETE FROM facturas WHERE archivo = ?", (name,))
                    db.execute(f"INSERT INTO facturas VALUES ({','.join('?' for _ in range(12))})",
                               (name, *(header[field] for field in HEADER)))
                    db.executemany("INSERT INTO items VALUES (?, ?, ?, ?, ?, ?)",
                                   [(name, i, *(row[field] for field in ITEM))
                                    for i, row in enumerate(items, 1)])
                    db.executemany("INSERT INTO alertas VALUES (?, ?)", [(name, a) for a in alerts])
                    if alerts:
                        warnings[name] = alerts
                except (ValueError, sqlite3.IntegrityError) as exc:
                    db.execute("ROLLBACK TO cargar")
                    errors[name] = str(exc)
                finally:
                    db.execute("RELEASE cargar")
            counts = {table: db.execute(f"SELECT count(*) FROM {table}").fetchone()[0]
                      for table in ("facturas", "items", "alertas")}
    return dict(conteos=counts, rechazos=errors, alertas=warnings)


def main():
    parser = argparse.ArgumentParser(description="Extrae entidades de facturas PDF.")
    parser.add_argument("--anotar", action="store_true", help="Regenera el CSV desde la plantilla original.")
    parser.add_argument("--modelo", default=BASE, help="Modelo BERT preentrenado, ID o ruta local.")
    parser.add_argument("--epocas", type=int, default=22)
    args = parser.parse_args()
    if args.epocas < 1:
        parser.error("--epocas debe ser al menos 1")
    texts = load_pdfs()
    if args.anotar:
        gold = {name: annotate(text) for name, text in texts.items()}
        write_spans(ROOT / "gold_standard.csv", texts, gold)
        roundtrip = read_spans(texts, ROOT / "gold_standard.csv")
        assert dict(roundtrip) == gold
        for name, spans in roundtrip.items():
            records(texts[name], spans)
        print(f"{len(texts)} PDFs, {sum(map(len, gold.values()))} entidades")
        return
    gold = read_spans(texts, ROOT / "gold_standard.csv")
    predicted, split = train_and_predict(texts, gold, args.modelo, args.epocas)
    test_gold = {name: gold[name] for name in split["prueba"]}
    test_pred = {name: predicted[name] for name in split["prueba"]}
    final, fallback = complete_predictions(texts, predicted)
    result = dict(modelo=args.modelo, particion=split, metricas=scores(test_gold, test_pred),
                  recuperacion_por_plantilla=fallback,
                  base=save_db(texts, final, ROOT / "facturas.sqlite"))
    write_spans(ROOT / "predicciones.csv", texts, predicted)
    write_spans(ROOT / "extraccion_final.csv", texts, final)
    (ROOT / "resultados.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result["metricas"]["micro"], ensure_ascii=False))
    print(result["base"]["conteos"])


if __name__ == "__main__":
    main()
