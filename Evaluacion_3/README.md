# Evaluación Parcial 3 · ClienteCorp S.A.

Prototipo académico de extracción de entidades de 30 facturas PDF para Deep Learning (AVY1103).

## Requisitos

- Python 3.12 de 64 bits con pip y venv. Se comprobó el programa en Windows x64 con Python 3.12.14. En Ubuntu o Debian, instala el paquete de venv correspondiente a tu versión si el comando de creación del entorno falla.
- Conexión a Internet para instalar dependencias y descargar el modelo BERT en la primera ejecución (aprox. 700 MB). Deja varios GB libres para Python, las bibliotecas y la caché.
- El modelo se ejecuta en CPU. SQLite viene con Python y los PDF de esta evaluación ya tienen texto extraíble.

Descarga o clona el repositorio, o descomprime el ZIP de entrega. Abre la terminal en la carpeta que contiene `facturas.py` y `requirements.txt` (la carpeta `Evaluacion_3` en GitHub).

## Windows x64 · PowerShell

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install torch==2.6.0 --index-url https://download.pytorch.org/whl/cpu
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe facturas.py
```

Si `py` no existe, instala Python 3.12 y usa `python -m venv .venv` tras verificar la versión con `python --version`. Invocar directamente el Python del entorno evita tener que ejecutar el script de activación de PowerShell.

## Linux x86-64

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install torch==2.6.0 --index-url https://download.pytorch.org/whl/cpu
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python facturas.py
```

## macOS con Apple Silicon

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python facturas.py
```

Las instrucciones de Linux y macOS se basan en las distribuciones oficiales de PyTorch 2.6. Para otras arquitecturas, consulta la disponibilidad de paquetes de esa versión. [Instalación oficial de PyTorch 2.6](https://docs.pytorch.org/get-started/previous-versions/#v260)

## Qué genera el programa

| Archivo | Contenido |
| --- | --- |
| `gold_standard.csv` | Referencia incluida, con valores y desplazamientos de caracteres [inicio, fin) sobre el texto de pdfplumber |
| `predicciones.csv` | Entidades predichas por BERT antes de la recuperación |
| `extraccion_final.csv` | Extracción operativa con recuperación por plantilla cuando falla la validación |
| `resultados.json` | Métricas por entidad, datos de la partición, historial, recuperaciones y alertas |
| `facturas.sqlite` | Tablas de facturas, ítems y alertas |

## Informe técnico y diagramas BPMN

`Informe_EP3.md` es la fuente editable del informe distribuible `Informe_EP3.pdf`. Incluye tres diagramas BPMN 2.0: el flujo de extracción PDF a SQLite, el ajuste y evaluación de BERT, y la validación/persistencia de cada factura. Para regenerar solo el informe, desde esta carpeta instala ReportLab y ejecuta:

```powershell
python -m pip install "reportlab>=4.0,<5.0"
python generar_informe.py
```

El generador lee las métricas ya existentes en `resultados.json`; no entrena el modelo ni modifica `facturas.sqlite`, `gold_standard.csv`, `predicciones.csv` o `extraccion_final.csv`.

Los modelos BPMN 2.0 editables están en `diagramas/` y se pueden abrir directamente en Bizagi Modeler, Camunda Modeler u otra aplicación compatible:

- `01-extraccion-facturas.bpmn` — flujo principal desde PDF hasta SQLite.
- `02-ajuste-evaluacion-bert.bpmn` — partición, ajuste y evaluación del modelo.
- `03-validacion-persistencia.bpmn` — validación, alertas, recuperación y almacenamiento.

Para regenerar esos archivos desde esta carpeta, ejecuta `python exportar_bpmn.py`. El primer diagrama es una reconstrucción interpretativa de la fotografía de referencia; sus rótulos no son suficientemente legibles para identificar cada detalle.

Para abrirlos en Bizagi, descarga el archivo `.bpmn` completo al equipo y ábrelo desde Bizagi Modeler. No copies el XML desde la vista previa del navegador ni cambies la extensión a `.txt` o `.xml`.

Cada ejecución ajusta BERT, selecciona la primera época de mayor F1 de validación y mide el rendimiento en seis facturas reservadas. La descarga se reutiliza desde la caché de Hugging Face. Para usar archivos del modelo que ya descargaste, añade `--modelo "ruta/al/modelo"`. Para regenerar el CSV de referencia desde los PDF originales, ejecuta `facturas.py --anotar` con el mismo Python del entorno.

La referencia se reconstruyó con la plantilla de los PDF. Las métricas corresponden a BERT antes de aplicar la recuperación. Para páginas escaneadas el lector indica que se requiere OCR.
