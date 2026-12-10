import json
import math
import re
from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.lib.utils import simpleSplit
from reportlab.platypus import (
    Flowable,
    PageBreak,
    Paragraph,
    Preformatted,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)


ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / "Informe_EP3.md"
OUTPUT = ROOT / "Informe_EP3.pdf"
RESULTS = ROOT / "resultados.json"
NAVY = colors.HexColor("#183153")
BLUE = colors.HexColor("#2D6A9F")
PALE_BLUE = colors.HexColor("#F1F6FA")
GREEN = colors.HexColor("#2E7D5B")
PALE_GREEN = colors.HexColor("#EAF5EF")
AMBER = colors.HexColor("#C17A15")
PALE_AMBER = colors.HexColor("#FFF5E5")
RED = colors.HexColor("#B74444")
PALE_RED = colors.HexColor("#FBEDED")
TEXT = colors.HexColor("#253244")
MUTED = colors.HexColor("#607184")
WHITE = colors.white


STYLES = getSampleStyleSheet()
STYLES.add(ParagraphStyle(
    name="ReportTitle", parent=STYLES["Title"], fontName="Helvetica-Bold",
    fontSize=23, leading=28, textColor=NAVY, alignment=TA_LEFT,
    spaceAfter=8 * mm,
))
STYLES.add(ParagraphStyle(
    name="ReportSubtitle", parent=STYLES["Heading2"], fontName="Helvetica",
    fontSize=13, leading=17, textColor=BLUE, spaceAfter=4 * mm,
))
STYLES.add(ParagraphStyle(
    name="ReportHeading2", parent=STYLES["Heading2"], fontName="Helvetica-Bold",
    fontSize=15, leading=19, textColor=NAVY, spaceBefore=5 * mm,
    spaceAfter=2.5 * mm, keepWithNext=True,
))
STYLES.add(ParagraphStyle(
    name="ReportHeading3", parent=STYLES["Heading3"], fontName="Helvetica-Bold",
    fontSize=11, leading=14, textColor=BLUE, spaceBefore=3 * mm,
    spaceAfter=1.5 * mm, keepWithNext=True,
))
STYLES.add(ParagraphStyle(
    name="ReportBody", parent=STYLES["BodyText"], fontName="Helvetica",
    fontSize=9.2, leading=13.2, textColor=TEXT, spaceAfter=2.4 * mm,
))
STYLES.add(ParagraphStyle(
    name="ReportBullet", parent=STYLES["BodyText"], fontName="Helvetica",
    fontSize=9.2, leading=12.5, textColor=TEXT, leftIndent=12,
    firstLineIndent=-8, bulletIndent=0, spaceAfter=1.5 * mm,
))
STYLES.add(ParagraphStyle(
    name="ReportCode", parent=STYLES["Code"], fontName="Courier",
    fontSize=8, leading=10.5, textColor=TEXT, backColor=PALE_BLUE,
    borderColor=colors.HexColor("#D7E2EC"), borderWidth=0.5,
    borderPadding=7, spaceBefore=1.5 * mm, spaceAfter=3 * mm,
))
STYLES.add(ParagraphStyle(
    name="DiagramTitle", parent=STYLES["Heading2"], fontName="Helvetica-Bold",
    fontSize=15, leading=18, textColor=NAVY, alignment=TA_LEFT,
))
STYLES.add(ParagraphStyle(
    name="DiagramText", parent=STYLES["BodyText"], fontName="Helvetica",
    fontSize=9, leading=12, textColor=MUTED,
))
STYLES.add(ParagraphStyle(
    name="ReportTableCell", parent=STYLES["BodyText"], fontName="Helvetica",
    fontSize=8, leading=10, textColor=TEXT,
))
STYLES.add(ParagraphStyle(
    name="ReportTableHeader", parent=STYLES["ReportTableCell"],
    fontName="Helvetica-Bold", textColor=WHITE,
))


def inline_markup(text):
    parts = re.split(r"(\*\*.+?\*\*|`[^`]+`)", text)
    output = []
    for part in parts:
        if part.startswith("**") and part.endswith("**"):
            output.append(f"<b>{escape(part[2:-2])}</b>")
        elif part.startswith("`") and part.endswith("`"):
            output.append(f'<font name="Courier">{escape(part[1:-1])}</font>')
        else:
            output.append(escape(part))
    return "".join(output)


def draw_arrow(canvas, points, label=None, label_at=None):
    canvas.saveState()
    canvas.setStrokeColor(BLUE)
    canvas.setFillColor(BLUE)
    canvas.setLineWidth(1.25)
    for start, end in zip(points, points[1:]):
        canvas.line(start[0], start[1], end[0], end[1])
    (x1, y1), (x2, y2) = points[-2], points[-1]
    angle = math.atan2(y2 - y1, x2 - x1)
    size = 5
    left = (x2 - size * math.cos(angle - 0.48),
            y2 - size * math.sin(angle - 0.48))
    right = (x2 - size * math.cos(angle + 0.48),
             y2 - size * math.sin(angle + 0.48))
    canvas.setLineWidth(0)
    path = canvas.beginPath()
    path.moveTo(x2, y2)
    path.lineTo(left[0], left[1])
    path.lineTo(right[0], right[1])
    path.close()
    canvas.drawPath(path, fill=1, stroke=0)
    if label and label_at:
        canvas.setFont("Helvetica-Bold", 7)
        canvas.setFillColor(NAVY)
        canvas.drawCentredString(label_at[0], label_at[1], label)
    canvas.restoreState()


class BPMNDiagram(Flowable):
    width = 510
    height = 515

    def __init__(self, kind):
        super().__init__()
        self.width = 510
        self.height = 515
        self.kind = kind

    def draw(self):
        canvas = self.canv
        canvas.saveState()
        if self.kind == "flujo":
            self.draw_flow(canvas)
        elif self.kind == "entrenamiento":
            self.draw_training(canvas)
        elif self.kind == "persistencia":
            self.draw_persistence(canvas)
        canvas.restoreState()

    def header(self, canvas, title, subtitle, lanes):
        canvas.setFillColor(NAVY)
        canvas.setFont("Helvetica-Bold", 14)
        canvas.drawString(0, self.height - 18, title)
        canvas.setFillColor(MUTED)
        canvas.setFont("Helvetica", 8)
        canvas.drawString(0, self.height - 33, subtitle)
        for bottom, top, label in lanes:
            canvas.setFillColor(PALE_BLUE)
            canvas.setStrokeColor(colors.HexColor("#D6E0E9"))
            canvas.setLineWidth(0.7)
            canvas.roundRect(0, bottom, self.width, top - bottom, 5, fill=1, stroke=1)
            canvas.setFillColor(MUTED)
            canvas.setFont("Helvetica-Bold", 7)
            canvas.drawString(8, top - 12, label.upper())

    @staticmethod
    def task(canvas, x, y, label, width=118, height=48, fill=WHITE, font_size=7.1):
        canvas.saveState()
        canvas.setFillColor(fill)
        canvas.setStrokeColor(BLUE)
        canvas.setLineWidth(1.15)
        canvas.roundRect(x - width / 2, y - height / 2, width, height, 7, fill=1, stroke=1)
        lines = []
        for paragraph in label.split("\n"):
            lines.extend(simpleSplit(paragraph, "Helvetica", font_size, width - 12) or [""])
        line_height = font_size + 2
        baseline = y + (len(lines) - 1) * line_height / 2 - font_size * 0.35
        canvas.setFillColor(TEXT)
        canvas.setFont("Helvetica", font_size)
        for index, line in enumerate(lines):
            canvas.drawCentredString(x, baseline - index * line_height, line)
        canvas.restoreState()

    @staticmethod
    def gateway(canvas, x, y, label, size=25):
        canvas.saveState()
        canvas.setFillColor(PALE_AMBER)
        canvas.setStrokeColor(AMBER)
        canvas.setLineWidth(1.25)
        path = canvas.beginPath()
        path.moveTo(x, y + size)
        path.lineTo(x + size, y)
        path.lineTo(x, y - size)
        path.lineTo(x - size, y)
        path.close()
        canvas.drawPath(path, fill=1, stroke=1)
        lines = simpleSplit(label, "Helvetica-Bold", 6.1, size * 1.45)
        canvas.setFillColor(TEXT)
        canvas.setFont("Helvetica-Bold", 6.1)
        baseline = y + (len(lines) - 1) * 7 / 2 - 2
        for index, line in enumerate(lines):
            canvas.drawCentredString(x, baseline - index * 7, line)
        canvas.restoreState()

    @staticmethod
    def event(canvas, x, y, caption, end=False, radius=13):
        canvas.saveState()
        canvas.setFillColor(PALE_RED if end else PALE_GREEN)
        canvas.setStrokeColor(RED if end else GREEN)
        canvas.setLineWidth(2 if end else 1.5)
        canvas.circle(x, y, radius, fill=1, stroke=1)
        if end:
            canvas.setLineWidth(2.2)
            canvas.setStrokeColor(RED)
            canvas.circle(x, y, radius - 4, fill=0, stroke=1)
        canvas.setFillColor(TEXT)
        canvas.setFont("Helvetica", 6.5)
        for index, line in enumerate(simpleSplit(caption, "Helvetica", 6.5, 68)):
            canvas.drawCentredString(x, y - radius - 9 - index * 8, line)
        canvas.restoreState()

    def legend(self, canvas):
        y = 16
        self.event(canvas, 14, y, "", radius=7)
        canvas.setFillColor(TEXT)
        canvas.setFont("Helvetica", 6.8)
        canvas.drawString(25, y - 2, "evento")
        self.task(canvas, 86, y, "", width=24, height=14)
        canvas.drawString(101, y - 2, "tarea")
        self.gateway(canvas, 156, y, "", size=8)
        canvas.drawString(168, y - 2, "compuerta exclusiva")
        draw_arrow(canvas, [(260, y), (286, y)])
        canvas.drawString(290, y - 2, "flujo de secuencia")
        canvas.setFillColor(MUTED)
        canvas.drawRightString(self.width, y - 2, "Notación BPMN 2.0")

    def draw_flow(self, canvas):
        self.header(canvas, "BPMN 1 | Proceso principal: PDF a SQLite",
                    "Flujo normal de ejecución; la rama OCR documenta un límite actual del prototipo.",
                    [(48, 190, "Datos, validaciones y persistencia"),
                     (190, 382, "Modelo y recuperación por plantilla"),
                     (382, 470, "Documentos de entrada")])
        self.event(canvas, 30, 430, "Inicio")
        self.task(canvas, 120, 430, "Leer PDF con pdfplumber\nconservar saltos de línea", 110, 50)
        self.gateway(canvas, 240, 430, "¿Todos los PDF\ntienen texto?")
        self.task(canvas, 370, 430, "Detener ejecución:\nse requiere OCR", 120, 48, PALE_RED)
        self.event(canvas, 475, 430, "OCR no disponible", end=True)

        self.task(canvas, 135, 330, "Ajustar BERT con la partición\n20 entrenamiento / 4 validación\n6 reservadas para prueba", 144, 55)
        self.task(canvas, 300, 330, "Predecir entidades BIO y\nreconstruir sus tramos", 140, 48)
        self.gateway(canvas, 440, 330, "¿Campos y\nvalores válidos?")
        self.task(canvas, 300, 220, "Recuperar con la\nplantilla conocida", 126, 44, PALE_AMBER)
        self.gateway(canvas, 440, 220, "¿Recuperación\nválida?")
        self.event(canvas, 185, 60, "Fin: rechazo", end=True, radius=10)

        self.task(canvas, 425, 100, "Normalizar fechas, RUT\ny montos CLP", 120, 44)
        self.task(canvas, 260, 100, "Comprobar campos,\nRUT y totales;\npreparar alertas", 140, 52)
        self.task(canvas, 110, 100, "Insertar factura,\nítems y alertas en\ntransacción SQLite", 135, 52)
        self.event(canvas, 25, 100, "Fin", end=True, radius=11)

        draw_arrow(canvas, [(43, 430), (65, 430)])
        draw_arrow(canvas, [(175, 430), (215, 430)])
        draw_arrow(canvas, [(240, 405), (240, 372), (135, 372), (135, 358)], "Sí", (250, 390))
        draw_arrow(canvas, [(265, 430), (310, 430)], "No", (288, 440))
        draw_arrow(canvas, [(430, 430), (461, 430)])
        draw_arrow(canvas, [(207, 330), (230, 330)])
        draw_arrow(canvas, [(370, 330), (415, 330)])
        draw_arrow(canvas, [(415, 330), (380, 330), (380, 220), (363, 220)], "No", (394, 315))
        draw_arrow(canvas, [(465, 330), (465, 160), (425, 122)], "Sí", (477, 305))
        draw_arrow(canvas, [(363, 220), (415, 220)])
        draw_arrow(canvas, [(440, 195), (440, 160), (425, 122)], "Sí", (452, 177))
        draw_arrow(canvas, [(465, 220), (500, 220), (500, 60), (195, 60)], "No", (230, 52))
        draw_arrow(canvas, [(365, 100), (330, 100)])
        draw_arrow(canvas, [(190, 100), (177, 100)])
        draw_arrow(canvas, [(42, 100), (37, 100)])
        self.legend(canvas)

    def draw_training(self, canvas):
        self.header(canvas, "BPMN 2 | Ajuste y evaluación del modelo",
                    "Separación por factura para evitar compartir documentos entre particiones.",
                    [(48, 245, "Medición final sobre prueba reservada"),
                     (252, 470, "Preparación, ajuste y selección")])
        self.event(canvas, 25, 425, "Inicio")
        self.task(canvas, 105, 425, "Leer y validar\n454 anotaciones", 100, 46)
        self.task(canvas, 215, 425, "Separar por factura:\n20 train / 4 validación /\n6 prueba", 118, 52)
        self.task(canvas, 345, 425, "Etiquetar BIO;\ncongelar embeddings\ny primeras 10 capas", 124, 52)
        self.task(canvas, 458, 425, "Ajustar últimas 2 capas\ny clasificador", 92, 50)
        self.task(canvas, 455, 330, "Medir F1 en validación\ny actualizar checkpoint\nsi mejora", 110, 52)
        self.gateway(canvas, 315, 330, "¿22 épocas\no F1 = 1?")
        self.task(canvas, 185, 330, "Continuar con\nla siguiente época", 110, 46, PALE_AMBER)

        self.task(canvas, 390, 155, "Restaurar mejor época\n(época 16)", 120, 48)
        self.task(canvas, 255, 155, "Predecir las seis\nfacturas de prueba", 118, 48)
        self.task(canvas, 115, 155, "Calcular precisión,\nrecall y F1 exactos", 112, 48)
        self.event(canvas, 25, 155, "Fin", end=True)

        draw_arrow(canvas, [(38, 425), (55, 425)])
        draw_arrow(canvas, [(155, 425), (156, 425)])
        draw_arrow(canvas, [(274, 425), (283, 425)])
        draw_arrow(canvas, [(407, 425), (412, 425)])
        draw_arrow(canvas, [(455, 400), (455, 356)])
        draw_arrow(canvas, [(400, 330), (340, 330)])
        draw_arrow(canvas, [(290, 330), (240, 330)], "No", (265, 339))
        draw_arrow(canvas, [(185, 353), (185, 382), (455, 382), (455, 400)])
        draw_arrow(canvas, [(315, 305), (315, 232), (390, 179)], "Sí", (326, 270))
        draw_arrow(canvas, [(330, 155), (314, 155)])
        draw_arrow(canvas, [(196, 155), (171, 155)])
        draw_arrow(canvas, [(59, 155), (38, 155)])
        self.legend(canvas)

    def draw_persistence(self, canvas):
        self.header(canvas, "BPMN 3 | Validación y persistencia por factura",
                    "La recuperación es estructural; las inconsistencias aritméticas generan alertas.",
                    [(48, 198, "Transacción y resultado de carga"),
                     (205, 350, "Validación de datos y recuperación"),
                     (357, 470, "Extracción y normalización")])
        self.event(canvas, 25, 435, "Inicio")
        self.task(canvas, 105, 435, "Recibir tramos\npredichos por BERT", 105, 46)
        self.task(canvas, 220, 435, "Normalizar tipos\ny campos", 108, 46)
        self.gateway(canvas, 350, 435, "¿Estructura\nválida?")

        self.task(canvas, 400, 320, "Verificar RUT,\nsubtotal, neto e IVA", 122, 48)
        self.task(canvas, 250, 320, "Conservar valores;\nregistrar alertas", 120, 48, PALE_AMBER)
        self.task(canvas, 100, 320, "Insertar cabecera,\nítems y alertas", 110, 48)
        self.gateway(canvas, 100, 145, "¿Inserción\ncorrecta?")
        self.event(canvas, 25, 90, "Fin: cargada", end=True, radius=12)
        self.task(canvas, 220, 165, "Revertir transacción\ny registrar rechazo", 130, 48, PALE_RED)
        self.event(canvas, 355, 165, "Fin: rechazada", end=True, radius=12)

        self.task(canvas, 400, 230, "Releer texto con\nplantilla conocida", 122, 46, PALE_AMBER)
        self.gateway(canvas, 260, 230, "¿Recuperación\nválida?")
        self.task(canvas, 390, 88, "Dejar sin carga\ny registrar rechazo", 112, 44, PALE_RED)
        self.event(canvas, 490, 88, "Fin: rechazada", end=True, radius=11)

        draw_arrow(canvas, [(38, 435), (52, 435)])
        draw_arrow(canvas, [(158, 435), (166, 435)])
        draw_arrow(canvas, [(274, 435), (325, 435)])
        draw_arrow(canvas, [(350, 410), (350, 370), (400, 370), (400, 344)], "Sí", (361, 388))
        draw_arrow(canvas, [(375, 435), (480, 435), (480, 230), (461, 230)], "No", (425, 420))
        draw_arrow(canvas, [(339, 320), (310, 320)])
        draw_arrow(canvas, [(190, 320), (155, 320)])
        draw_arrow(canvas, [(100, 296), (100, 170)])
        draw_arrow(canvas, [(75, 145), (37, 102)], "Sí", (54, 122))
        draw_arrow(canvas, [(125, 145), (145, 145), (145, 165), (155, 165)], "No", (136, 132))
        draw_arrow(canvas, [(285, 165), (343, 165)])
        draw_arrow(canvas, [(285, 230), (339, 230)])
        draw_arrow(canvas, [(260, 255), (260, 275), (400, 275), (400, 296)], "Sí", (274, 265))
        draw_arrow(canvas, [(235, 230), (140, 230), (140, 88), (334, 88)], "No", (185, 218))
        draw_arrow(canvas, [(446, 88), (479, 88)])
        self.legend(canvas)


def metric_table():
    with RESULTS.open(encoding="utf-8") as file:
        metrics = json.load(file)["metricas"]
    labels = [
        ("micro", "Micro (total)"),
        ("FACTURA_NUM", "N.º de factura"),
        ("FECHA", "Fecha"),
        ("EMPRESA", "Empresa"),
        ("RUT_EMPRESA", "RUT emisor"),
        ("DIRECCION_EMPRESA", "Dirección emisor"),
        ("CLIENTE", "Cliente"),
        ("RUT_CLIENTE", "RUT cliente"),
        ("DIRECCION_CLIENTE", "Dirección cliente"),
        ("PRODUCTO", "Producto"),
        ("CANTIDAD", "Cantidad"),
        ("PRECIO_UNITARIO", "Precio unitario"),
        ("SUBTOTAL_ITEM", "Subtotal ítem"),
        ("TOTAL_NETO", "Neto"),
        ("IVA", "IVA"),
        ("TOTAL_FINAL", "Total final"),
    ]
    data = [["Entidad", "Precisión", "Recall", "F1", "VP / FP / FN"]]
    for key, label in labels:
        item = metrics[key]
        data.append([
            label,
            f"{item['precision']:.1%}",
            f"{item['recall']:.1%}",
            f"{item['f1']:.1%}",
            f"{item['tp']} / {item['fp']} / {item['fn']}",
        ])
    table = Table(data, colWidths=[61 * mm, 27 * mm, 27 * mm, 25 * mm, 34 * mm],
                  repeatRows=1, hAlign="LEFT")
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), NAVY),
        ("TEXTCOLOR", (0, 0), (-1, 0), WHITE),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTNAME", (0, 1), (-1, -1), "Helvetica"),
        ("FONTSIZE", (0, 0), (-1, -1), 8),
        ("TEXTCOLOR", (0, 1), (-1, -1), TEXT),
        ("ALIGN", (1, 0), (-1, -1), "CENTER"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [WHITE, PALE_BLUE]),
        ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#D7E0E8")),
        ("FONTNAME", (0, 1), (0, 1), "Helvetica-Bold"),
        ("LINEBELOW", (0, 1), (-1, 1), 1.1, BLUE),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]))
    return table


def parse_markdown():
    lines = SOURCE.read_text(encoding="utf-8").splitlines()
    story = []
    paragraph = []
    code = []
    in_code = False
    list_items = []
    table_lines = []

    def flush_paragraph():
        if paragraph:
            text = " ".join(line.strip() for line in paragraph)
            story.append(Paragraph(inline_markup(text), STYLES["ReportBody"]))
            paragraph.clear()

    def flush_list():
        if list_items:
            for item in list_items:
                story.append(Paragraph(
                    f"&bull; {inline_markup(item)}", STYLES["ReportBullet"]))
            list_items.clear()

    def flush_table():
        if not table_lines:
            return
        rows = []
        for line in table_lines:
            cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
            if cells and all(re.fullmatch(r":?-{3,}:?", cell) for cell in cells):
                continue
            rows.append(cells)
        if rows:
            count = len(rows[0])
            data = [
                [Paragraph(inline_markup(cell), STYLES[
                    "ReportTableHeader" if row_index == 0 else "ReportTableCell"
                ]) for cell in row]
                for row_index, row in enumerate(rows)
            ]
            widths = ([28, 78, 34, 34] if count == 4 else [174 / count] * count)
            table = Table(data, colWidths=[value * mm for value in widths],
                          repeatRows=1, hAlign="LEFT")
            table.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), NAVY),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [WHITE, PALE_BLUE]),
                ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#D7E0E8")),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("ALIGN", (1, 1), (-1, -1), "CENTER"),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ]))
            story.append(table)
            story.append(Spacer(1, 3 * mm))
        table_lines.clear()

    for line in lines:
        if line.startswith("```"):
            flush_paragraph()
            flush_list()
            flush_table()
            if in_code:
                story.append(Preformatted("\n".join(code), STYLES["ReportCode"]))
                code.clear()
                in_code = False
            else:
                in_code = True
            continue
        if in_code:
            code.append(line)
            continue
        marker = line.strip()
        if marker.startswith(":::bpmn "):
            flush_paragraph()
            flush_list()
            flush_table()
            story.append(PageBreak())
            story.append(BPMNDiagram(marker.split(maxsplit=1)[1]))
            story.append(PageBreak())
            continue
        if marker == ":::metricas":
            flush_paragraph()
            flush_list()
            flush_table()
            story.append(metric_table())
            story.append(Spacer(1, 3 * mm))
            continue
        if marker == ":::":
            continue
        if marker.startswith("|"):
            flush_paragraph()
            flush_list()
            table_lines.append(marker)
            continue
        if not marker:
            flush_paragraph()
            flush_list()
            flush_table()
        elif marker.startswith("#"):
            flush_paragraph()
            flush_list()
            flush_table()
            level = len(marker) - len(marker.lstrip("#"))
            title = marker[level:].strip()
            style = {
                1: STYLES["ReportTitle"],
                2: STYLES["ReportSubtitle"] if "Transformers" in title
                else STYLES["ReportHeading2"],
                3: STYLES["ReportHeading3"],
            }.get(level, STYLES["ReportHeading3"])
            story.append(Paragraph(inline_markup(title), style))
        elif marker.startswith("- "):
            flush_paragraph()
            flush_table()
            list_items.append(marker[2:])
        else:
            flush_table()
            paragraph.append(marker)
    flush_paragraph()
    flush_list()
    flush_table()
    if in_code:
        raise ValueError("Bloque de código Markdown sin cierre")
    return story


def draw_page(canvas, document):
    canvas.saveState()
    width, _ = letter
    canvas.setStrokeColor(colors.HexColor("#D8E1E9"))
    canvas.setLineWidth(0.5)
    canvas.line(document.leftMargin, 14 * mm, width - document.rightMargin, 14 * mm)
    canvas.setFillColor(MUTED)
    canvas.setFont("Helvetica", 7.5)
    canvas.drawString(document.leftMargin, 9.5 * mm, "CLIENTECORP S.A. | EVALUACIÓN PARCIAL 3")
    canvas.drawRightString(width - document.rightMargin, 9.5 * mm, str(document.page))
    canvas.restoreState()


def main():
    if not SOURCE.is_file() or not RESULTS.is_file():
        raise FileNotFoundError("Falta Informe_EP3.md o resultados.json en la carpeta.")
    document = SimpleDocTemplate(
        str(OUTPUT),
        pagesize=letter,
        rightMargin=17 * mm,
        leftMargin=17 * mm,
        topMargin=16 * mm,
        bottomMargin=20 * mm,
        title="Evaluación Parcial 3 | Extracción de facturas con Transformers",
        author="ClienteCorp S.A. | AVY1103",
    )
    document.build(parse_markdown(), onFirstPage=draw_page, onLaterPages=draw_page)
    print(f"Informe generado: {OUTPUT.name}")


if __name__ == "__main__":
    main()
