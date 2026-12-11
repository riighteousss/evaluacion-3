"""Generate editable BPMN 2.0 files for the evaluation report."""

from pathlib import Path
import xml.etree.ElementTree as ET


ROOT = Path(__file__).resolve().parent / "diagramas"
BPMN = "http://www.omg.org/spec/BPMN/20100524/MODEL"
BPMNDI = "http://www.omg.org/spec/BPMN/20100524/DI"
DC = "http://www.omg.org/spec/DD/20100524/DC"
DI = "http://www.omg.org/spec/DD/20100524/DI"
XSI = "http://www.w3.org/2001/XMLSchema-instance"

ET.register_namespace("bpmn", BPMN)
ET.register_namespace("bpmndi", BPMNDI)
ET.register_namespace("dc", DC)
ET.register_namespace("di", DI)
ET.register_namespace("xsi", XSI)


def tag(namespace, name):
    return f"{{{namespace}}}{name}"


def build_diagram(model):
    definitions = ET.Element(tag(BPMN, "definitions"), {
        "id": model["id"] + "_Definitions",
        "targetNamespace": "https://riighteousss.github.io/evaluacion-3/bpmn",
        "exporter": "Evaluacion_3",
        "exporterVersion": "1.0",
    })
    collaboration = ET.SubElement(definitions, tag(BPMN, "collaboration"), {
        "id": model["id"] + "_Collaboration",
    })
    participant_id = model["id"] + "_Participant"
    ET.SubElement(collaboration, tag(BPMN, "participant"), {
        "id": participant_id,
        "name": model["title"],
        "processRef": model["id"],
    })
    process = ET.SubElement(definitions, tag(BPMN, "process"), {
        "id": model["id"],
        "name": model["title"],
        "isExecutable": "false",
    })

    lane_set = ET.SubElement(process, tag(BPMN, "laneSet"), {
        "id": model["id"] + "_LaneSet",
    })
    for lane in model["lanes"]:
        lane_element = ET.SubElement(lane_set, tag(BPMN, "lane"), {
            "id": lane["id"],
            "name": lane["name"],
        })

    nodes = {node["id"]: node for node in model["nodes"]}
    incoming = {node_id: [] for node_id in nodes}
    outgoing = {node_id: [] for node_id in nodes}
    for flow in model["flows"]:
        incoming[flow["target"]].append(flow["id"])
        outgoing[flow["source"]].append(flow["id"])

    for node in model["nodes"]:
        if node["type"] == "startEvent":
            element = ET.SubElement(process, tag(BPMN, "startEvent"), {
                "id": node["id"],
                "name": node["name"],
            })
        elif node["type"] == "endEvent":
            element = ET.SubElement(process, tag(BPMN, "endEvent"), {
                "id": node["id"],
                "name": node["name"],
            })
        elif node["type"] == "exclusiveGateway":
            element = ET.SubElement(process, tag(BPMN, "exclusiveGateway"), {
                "id": node["id"],
                "name": node["name"],
            })
        else:
            element = ET.SubElement(process, tag(BPMN, "task"), {
                "id": node["id"],
                "name": node["name"],
            })
        for flow_id in incoming[node["id"]]:
            ET.SubElement(element, tag(BPMN, "incoming")).text = flow_id
        for flow_id in outgoing[node["id"]]:
            ET.SubElement(element, tag(BPMN, "outgoing")).text = flow_id
        ET.SubElement(
            next(lane for lane in lane_set if lane.get("id") == node["lane"]),
            tag(BPMN, "flowNodeRef"),
        ).text = node["id"]

    for flow in model["flows"]:
        attributes = {
            "id": flow["id"],
            "sourceRef": flow["source"],
            "targetRef": flow["target"],
        }
        if flow.get("name"):
            attributes["name"] = flow["name"]
        ET.SubElement(process, tag(BPMN, "sequenceFlow"), attributes)

    diagram = ET.SubElement(definitions, tag(BPMNDI, "BPMNDiagram"), {
        "id": model["id"] + "_Diagram",
        "name": model["title"],
    })
    plane = ET.SubElement(diagram, tag(BPMNDI, "BPMNPlane"), {
        "id": model["id"] + "_Plane",
        "bpmnElement": model["id"] + "_Collaboration",
    })
    pool_height = max(lane["y"] + lane["height"] for lane in model["lanes"])
    pool_width = model["width"]
    pool = ET.SubElement(plane, tag(BPMNDI, "BPMNShape"), {
        "id": participant_id + "_di",
        "bpmnElement": participant_id,
        "isHorizontal": "true",
        "isExpanded": "true",
    })
    ET.SubElement(pool, tag(DC, "Bounds"), {
        "x": "0", "y": "0", "width": str(pool_width), "height": str(pool_height),
    })

    for lane in model["lanes"]:
        shape = ET.SubElement(plane, tag(BPMNDI, "BPMNShape"), {
            "id": lane["id"] + "_di",
            "bpmnElement": lane["id"],
            "isHorizontal": "true",
        })
        ET.SubElement(shape, tag(DC, "Bounds"), {
            "x": "0",
            "y": str(lane["y"]),
            "width": str(pool_width),
            "height": str(lane["height"]),
        })

    for node in model["nodes"]:
        shape = ET.SubElement(plane, tag(BPMNDI, "BPMNShape"), {
            "id": node["id"] + "_di",
            "bpmnElement": node["id"],
            "isMarkerVisible": "true",
        })
        ET.SubElement(shape, tag(DC, "Bounds"), {
            "x": str(node["x"]),
            "y": str(node["y"]),
            "width": str(node["width"]),
            "height": str(node["height"]),
        })

    for flow in model["flows"]:
        edge = ET.SubElement(plane, tag(BPMNDI, "BPMNEdge"), {
            "id": flow["id"] + "_di",
            "bpmnElement": flow["id"],
        })
        points = flow.get("waypoints") or default_waypoints(
            nodes[flow["source"]], nodes[flow["target"]]
        )
        for x, y in points:
            ET.SubElement(edge, tag(DI, "waypoint"), {
                "x": str(x), "y": str(y),
            })

    return ET.ElementTree(definitions)


def center(node):
    return node["x"] + node["width"] / 2, node["y"] + node["height"] / 2


def default_waypoints(source, target):
    sx, sy = center(source)
    tx, ty = center(target)
    if tx > sx:
        start = (source["x"] + source["width"], sy)
        end = (target["x"], ty)
        if abs(ty - sy) < 1:
            return [start, end]
        middle_x = (start[0] + end[0]) / 2
        return [start, (middle_x, sy), (middle_x, ty), end]
    if tx < sx:
        start = (source["x"], sy)
        end = (target["x"] + target["width"], ty)
        if abs(ty - sy) < 1:
            return [start, end]
        middle_x = min(start[0], end[0]) - 30
        return [start, (middle_x, sy), (middle_x, ty), end]
    start = (sx, source["y"] + source["height"])
    end = (tx, target["y"])
    if ty < sy:
        start = (sx, source["y"])
        end = (tx, target["y"] + target["height"])
    middle_y = (start[1] + end[1]) / 2
    return [start, (sx, middle_y), (tx, middle_y), end]


def node(node_id, kind, name, lane, x, y, width=None, height=None):
    if kind in ("startEvent", "endEvent"):
        width = width or 36
        height = height or 36
    elif kind == "exclusiveGateway":
        width = width or 50
        height = height or 50
    else:
        width = width or 150
        height = height or 64
    return {
        "id": node_id,
        "type": kind,
        "name": name,
        "lane": lane,
        "x": x,
        "y": y,
        "width": width,
        "height": height,
    }


def flow(flow_id, source, target, name=None, waypoints=None):
    result = {"id": flow_id, "source": source, "target": target}
    if name:
        result["name"] = name
    if waypoints:
        result["waypoints"] = waypoints
    return result


MODELS = [
    {
        "id": "FacturaPrincipal",
        "title": "Extracción de facturas PDF a SQLite",
        "width": 1460,
        "lanes": [
            {"id": "LaneEntrada", "name": "Documentos de entrada", "y": 0, "height": 130},
            {"id": "LaneModelo", "name": "Modelo y recuperación por plantilla", "y": 130, "height": 230},
            {"id": "LaneDatos", "name": "Validación y persistencia", "y": 360, "height": 200},
        ],
        "nodes": [
            node("Inicio", "startEvent", "Inicio", "LaneEntrada", 35, 44),
            node("LeerPDF", "task", "Leer PDF con pdfplumber y conservar saltos de línea",
                 "LaneEntrada", 105, 30, 165, 64),
            node("TieneTexto", "exclusiveGateway", "¿Todos los PDF tienen texto?",
                 "LaneEntrada", 325, 37),
            node("FinOCR", "endEvent", "Fin: OCR no disponible", "LaneEntrada", 535, 44),
            node("AjustarBERT", "task", "Ajustar BERT con las particiones por factura",
                 "LaneModelo", 390, 175, 175, 64),
            node("PredecirBIO", "task", "Predecir entidades BIO y reconstruir tramos",
                 "LaneModelo", 610, 175, 175, 64),
            node("EstructuraValida", "exclusiveGateway", "¿Campos y valores válidos?",
                 "LaneModelo", 840, 182),
            node("RecuperarPlantilla", "task", "Recuperar desde la plantilla conocida",
                 "LaneModelo", 620, 280, 170, 64),
            node("RecuperacionValida", "exclusiveGateway", "¿Recuperación válida?",
                 "LaneModelo", 865, 287),
            node("FinRechazo", "endEvent", "Fin: factura rechazada", "LaneModelo", 1110, 294),
            node("Normalizar", "task", "Normalizar fechas, RUT y montos CLP",
                 "LaneDatos", 685, 415, 160, 64),
            node("Validar", "task", "Comprobar campos y totales; conservar alertas",
                 "LaneDatos", 900, 415, 170, 64),
            node("GuardarSQLite", "task", "Guardar factura, ítems y alertas en transacción SQLite",
                 "LaneDatos", 1120, 415, 185, 64),
            node("FinCarga", "endEvent", "Fin: factura cargada", "LaneDatos", 1370, 429),
        ],
        "flows": [
            flow("F01", "Inicio", "LeerPDF"),
            flow("F02", "LeerPDF", "TieneTexto"),
            flow("F03", "TieneTexto", "AjustarBERT", "Sí",
                 [(350, 87), (350, 154), (477, 154), (477, 175)]),
            flow("F04", "TieneTexto", "FinOCR", "No"),
            flow("F05", "AjustarBERT", "PredecirBIO"),
            flow("F06", "PredecirBIO", "EstructuraValida"),
            flow("F07", "EstructuraValida", "Normalizar", "Sí",
                 [(865, 232), (865, 385), (765, 385), (765, 415)]),
            flow("F08", "EstructuraValida", "RecuperarPlantilla", "No",
                 [(840, 207), (810, 207), (810, 312), (790, 312)]),
            flow("F09", "RecuperarPlantilla", "RecuperacionValida"),
            flow("F10", "RecuperacionValida", "Normalizar", "Sí",
                 [(890, 337), (890, 390), (765, 390), (765, 415)]),
            flow("F11", "RecuperacionValida", "FinRechazo", "No"),
            flow("F12", "Normalizar", "Validar"),
            flow("F13", "Validar", "GuardarSQLite"),
            flow("F14", "GuardarSQLite", "FinCarga"),
        ],
    },
    {
        "id": "AjusteEvaluacion",
        "title": "Ajuste y evaluación de BERT",
        "width": 1400,
        "lanes": [
            {"id": "LaneAjuste", "name": "Preparación, ajuste y selección", "y": 0, "height": 330},
            {"id": "LanePrueba", "name": "Evaluación final sobre prueba reservada", "y": 330, "height": 180},
        ],
        "nodes": [
            node("Inicio", "startEvent", "Inicio", "LaneAjuste", 25, 62),
            node("LeerGold", "task", "Leer y validar 454 anotaciones",
                 "LaneAjuste", 100, 48, 145, 64),
            node("SepararDocs", "task", "Separar por factura: 20 entrenamiento, 4 validación y 6 prueba",
                 "LaneAjuste", 285, 48, 175, 64),
            node("EtiquetarBIO", "task", "Tokenizar y asignar etiquetas BIO",
                 "LaneAjuste", 500, 48, 165, 64),
            node("Entrenar", "task", "Ajustar últimas capas de BERT y clasificador",
                 "LaneAjuste", 700, 48, 170, 64),
            node("MedirValidacion", "task", "Medir F1 de validación y guardar mejor checkpoint",
                 "LaneAjuste", 910, 48, 180, 64),
            node("FinEntrenamiento", "exclusiveGateway", "¿22 épocas o F1 = 1?",
                 "LaneAjuste", 1135, 55),
            node("SiguienteEpoca", "task", "Continuar con la época siguiente",
                 "LaneAjuste", 1115, 200, 175, 64),
            node("Restaurar", "task", "Restaurar mejor época (16)",
                 "LanePrueba", 470, 375, 165, 64),
            node("PredecirPrueba", "task", "Predecir las seis facturas reservadas",
                 "LanePrueba", 700, 375, 175, 64),
            node("CalcularMetricas", "task", "Calcular precisión, recall y F1 exactos",
                 "LanePrueba", 940, 375, 175, 64),
            node("Fin", "endEvent", "Fin", "LanePrueba", 1190, 389),
        ],
        "flows": [
            flow("E01", "Inicio", "LeerGold"),
            flow("E02", "LeerGold", "SepararDocs"),
            flow("E03", "SepararDocs", "EtiquetarBIO"),
            flow("E04", "EtiquetarBIO", "Entrenar"),
            flow("E05", "Entrenar", "MedirValidacion"),
            flow("E06", "MedirValidacion", "FinEntrenamiento"),
            flow("E07", "FinEntrenamiento", "SiguienteEpoca", "No",
                 [(1185, 105), (1185, 200)]),
            flow("E08", "SiguienteEpoca", "Entrenar", None,
                 [(1115, 232), (1080, 290), (785, 290), (785, 112)]),
            flow("E09", "FinEntrenamiento", "Restaurar", "Sí",
                 [(1160, 105), (1160, 350), (552, 350), (552, 375)]),
            flow("E10", "Restaurar", "PredecirPrueba"),
            flow("E11", "PredecirPrueba", "CalcularMetricas"),
            flow("E12", "CalcularMetricas", "Fin"),
        ],
    },
    {
        "id": "ValidacionPersistencia",
        "title": "Validación y persistencia por factura",
        "width": 1500,
        "lanes": [
            {"id": "LaneExtraccion", "name": "Extracción y normalización", "y": 0, "height": 150},
            {"id": "LaneValidacion", "name": "Validación y recuperación", "y": 150, "height": 210},
            {"id": "LanePersistencia", "name": "Transacción y resultado de carga", "y": 360, "height": 220},
        ],
        "nodes": [
            node("Inicio", "startEvent", "Inicio", "LaneExtraccion", 25, 50),
            node("RecibirTramos", "task", "Recibir tramos predichos por BERT",
                 "LaneExtraccion", 95, 36, 155, 64),
            node("NormalizarDatos", "task", "Normalizar tipos y campos",
                 "LaneExtraccion", 290, 36, 150, 64),
            node("EstructuraCompleta", "exclusiveGateway", "¿Estructura válida?",
                 "LaneExtraccion", 500, 43),
            node("RecuperarTexto", "task", "Releer texto con plantilla conocida",
                 "LaneExtraccion", 675, 36, 165, 64),
            node("PlantillaValida", "exclusiveGateway", "¿Recuperación válida?",
                 "LaneExtraccion", 900, 43),
            node("RechazoEstructura", "endEvent", "Fin: sin carga, estructura inválida",
                 "LaneExtraccion", 1130, 50, 42, 42),
            node("ValidarCampos", "task", "Validar campos, RUT y totales",
                 "LaneValidacion", 690, 215, 165, 64),
            node("HayAlertas", "exclusiveGateway", "¿Se detectan inconsistencias?",
                 "LaneValidacion", 915, 222),
            node("GuardarAlertas", "task", "Registrar alertas y conservar valores",
                 "LaneValidacion", 1075, 275, 175, 64),
            node("Insertar", "task", "Insertar cabecera, ítems y alertas en transacción",
                 "LanePersistencia", 985, 430, 190, 64),
            node("InsercionCorrecta", "exclusiveGateway", "¿Inserción correcta?",
                 "LanePersistencia", 1225, 437),
            node("FinCarga", "endEvent", "Fin: cargada", "LanePersistencia", 1425, 444),
            node("Revertir", "task", "Revertir transacción y registrar rechazo",
                 "LanePersistencia", 1120, 505, 175, 60),
            node("FinRechazoBD", "endEvent", "Fin: rechazada", "LanePersistencia", 1350, 517),
        ],
        "flows": [
            flow("V01", "Inicio", "RecibirTramos"),
            flow("V02", "RecibirTramos", "NormalizarDatos"),
            flow("V03", "NormalizarDatos", "EstructuraCompleta"),
            flow("V04", "EstructuraCompleta", "ValidarCampos", "Sí",
                 [(525, 93), (525, 185), (772, 185), (772, 215)]),
            flow("V05", "EstructuraCompleta", "RecuperarTexto", "No"),
            flow("V06", "RecuperarTexto", "PlantillaValida"),
            flow("V07", "PlantillaValida", "ValidarCampos", "Sí",
                 [(925, 93), (925, 180), (772, 180), (772, 215)]),
            flow("V08", "PlantillaValida", "RechazoEstructura", "No"),
            flow("V09", "ValidarCampos", "HayAlertas"),
            flow("V10", "HayAlertas", "Insertar", "No",
                 [(940, 272), (940, 397), (1080, 397), (1080, 430)]),
            flow("V11", "HayAlertas", "GuardarAlertas", "Sí"),
            flow("V12", "GuardarAlertas", "Insertar", None,
                 [(1162, 339), (1162, 395), (1080, 395), (1080, 430)]),
            flow("V13", "Insertar", "InsercionCorrecta"),
            flow("V14", "InsercionCorrecta", "FinCarga", "Sí"),
            flow("V15", "InsercionCorrecta", "Revertir", "No",
                 [(1250, 462), (1250, 485), (1207, 485), (1207, 505)]),
            flow("V16", "Revertir", "FinRechazoBD"),
        ],
    },
]


def validate(model):
    node_ids = {item["id"] for item in model["nodes"]}
    lane_ids = {item["id"] for item in model["lanes"]}
    if len(node_ids) != len(model["nodes"]):
        raise ValueError(f"{model['id']}: identificadores de nodos duplicados")
    if any(item["lane"] not in lane_ids for item in model["nodes"]):
        raise ValueError(f"{model['id']}: nodo asignado a carril inexistente")
    if any(item["source"] not in node_ids or item["target"] not in node_ids
           for item in model["flows"]):
        raise ValueError(f"{model['id']}: flujo con referencia a nodo inexistente")


def main():
    ROOT.mkdir(exist_ok=True)
    for model, filename in zip(MODELS, (
        "01-extraccion-facturas.bpmn",
        "02-ajuste-evaluacion-bert.bpmn",
        "03-validacion-persistencia.bpmn",
    )):
        validate(model)
        tree = build_diagram(model)
        ET.indent(tree, space="  ")
        tree.write(ROOT / filename, encoding="utf-8", xml_declaration=True)
        print(f"Generado: diagramas\\{filename}")


if __name__ == "__main__":
    main()
