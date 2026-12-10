# Evaluación Parcial 3

## Extracción de datos de facturas con Transformers

**Informe técnico | Caso ClienteCorp S.A. | Deep Learning (AVY1103)**

### Resumen

El prototipo procesa 30 facturas PDF de una página, extrae 15 tipos de entidad y carga los resultados en SQLite. En seis facturas reservadas, BERT obtuvo 82,5 % de precisión, 90,4 % de recall y 86,3 % de F1 micro por coincidencia exacta. La etapa de recuperación basada en la plantilla conocida completó siete documentos cuya predicción no superó la validación estructural. La base entregada contiene 30 facturas, 31 ítems y 63 alertas; no hubo rechazos de carga.

### Problema y datos

ClienteCorp necesita reducir la transcripción manual de datos de facturas. El corpus académico contiene 30 documentos simulados con texto seleccionable; no incluye páginas escaneadas. Se identifican 15 entidades: folio y fecha; empresa, RUT y dirección del emisor; cliente, RUT y dirección del cliente; producto, cantidad, precio unitario, subtotal, neto, IVA y total final.

El lector usa `pdfplumber` y conserva los saltos de línea, que también ayudan a mantener separados los ítems. Si una página no tiene texto extraíble, el programa detiene la ejecución e indica que se requiere OCR; OCR no forma parte del alcance implementado.

### Referencia y preparación de datos

El archivo `gold_standard.csv` contiene 454 anotaciones reconstruidas desde la plantilla visible de las facturas. Cada fila conserva el documento, la clase, el valor literal y los desplazamientos de caracteres [inicio, fin) en el texto extraído. El programa comprueba que cada fragmento coincida con su valor y que el CSV cubra los PDF disponibles.

La etiqueta BIO marca el comienzo (`B`) y la continuación (`I`) de cada entidad; `O` identifica palabras fuera de entidades. Se etiqueta la primera subpalabra de cada palabra. La partición se hace por documento completo: 20 facturas para entrenamiento, cuatro para validación y seis para prueba.

### Fundamento y arquitectura

Un Transformer calcula relaciones entre posiciones mediante autoatención. BERT contextualiza cada token en ambas direcciones, lo que permite interpretar una entidad según el bloque en que aparece, por ejemplo, distinguir el RUT del emisor del RUT del cliente (Vaswani et al., 2017; Devlin et al., 2019).

En cada ejecución normal, el programa lee los PDF y la referencia, ajusta las últimas dos capas de BERT y la cabeza de clasificación, predice entidades, valida y normaliza los registros, y finalmente los guarda en SQLite. Si la estructura o los valores predichos no pasan las validaciones, intenta recuperar los campos desde la plantilla conocida. La recuperación no reemplaza la medición del modelo: las métricas se calculan sobre sus predicciones antes de esa etapa.

El proceso es local y por lote. No se observan en el código una cola de trabajos, un ordenamiento cronológico ni la integración con un segundo sistema. La fotografía parece mostrar un diagrama manual de flujo o proceso entre sistemas, pero los rótulos son demasiado pequeños o borrosos para identificar con certeza la notación o las acciones exactas. Por ello, el diagrama principal es una reconstrucción interpretativa de su estructura general, adaptada al sistema implementado y no una transcripción literal de la pizarra.

:::bpmn flujo
:::

### Ajuste y evaluación

Se usó `google-bert/bert-base-multilingual-cased`, semilla 42, AdamW y lotes de cuatro facturas durante un máximo de 22 épocas. Los embeddings y las diez primeras capas se congelaron; se ajustaron las dos últimas capas del encoder con tasa 5e-5 y el clasificador con tasa 1e-3. La primera época con el mejor F1 de validación fue la 16 (91,1 %). Se restaura ese mejor checkpoint antes de medir sobre las seis facturas reservadas.

:::bpmn entrenamiento
:::

### Validación, recuperación y persistencia

Las fechas se convierten a ISO 8601, los montos a enteros CLP y se normalizan los espacios y el formato de RUT. Se verifican los campos requeridos, los dígitos verificadores, los subtotales por ítem, la suma del neto, el neto más IVA y el IVA al 19 % redondeado. Las inconsistencias aritméticas o del RUT producen alertas y conservan el valor leído; no se corrigen silenciosamente.

Cada factura y sus ítems se guardan bajo una transacción con claves foráneas. Si BERT no produce una estructura válida, se prueba una recuperación acotada a la plantilla. Si ambas vías fallan o la inserción no es válida, se revierte esa factura y se registra el rechazo.

:::bpmn persistencia
:::

### Resultados en la prueba

Se considera correcta una entidad cuando coinciden el archivo, la clase y los desplazamientos de inicio y fin. La precisión es VP/(VP+FP), el recall es VP/(VP+FN) y F1 es su media armónica. La prueba reservada contiene 94 entidades esperadas. Las métricas se presentan antes de la recuperación por plantilla.

:::metricas
:::

Dirección del cliente tuvo el F1 más bajo (40,0 %), seguida del nombre del cliente (66,7 %). Los errores de delimitación y las etiquetas duplicadas motivaron la recuperación estructural en siete facturas. Como la referencia se reconstruyó desde la misma plantilla, estos resultados no demuestran generalización a otros diseños; se requiere una referencia anotada independientemente para esa evaluación.

### Evidencia de carga

La consulta siguiente recupera los dos ítems de la factura `F-2023-001` y muestra su total final:

```sql
SELECT f.FACTURA_NUM, i.PRODUCTO, i.SUBTOTAL_ITEM, f.TOTAL_FINAL
FROM facturas f JOIN items i USING (archivo)
WHERE f.archivo = 'doc_001.pdf' ORDER BY i.linea;
```

| Factura | Producto | Subtotal (CLP) | Total final (CLP) |
| --- | --- | ---: | ---: |
| F-2023-001 | Laptop Modelo AX | 750000 | 910350 |
| F-2023-001 | Mouse inalámbrico | 15000 | 910350 |

La tabla `facturas` usa el archivo como clave primaria y una restricción única para RUT del emisor y folio. `items` tiene una clave compuesta por archivo y número de línea. La base de datos entregada contiene 30 facturas y 31 ítems; 23 documentos se cargaron desde la predicción de BERT y siete desde la recuperación por plantilla. Se registraron 63 alertas (56 por dígito verificador y siete por diferencias frente al IVA redondeado al 19 %). No hubo rechazos.

### Conclusiones y límites

El prototipo muestra un flujo trazable desde el PDF hasta los registros relacionados en SQLite y combina extracción NER con validaciones deterministas. El resultado observado se limita a una muestra pequeña y a un único diseño de factura. Antes de extrapolarlo a operación, se necesitan plantillas diversas, documentos escaneados con OCR y una evaluación con anotaciones independientes. Las direcciones y los nombres son las prioridades para ampliar el corpus.

### Referencias

Devlin, J., Chang, M.-W., Lee, K., & Toutanova, K. (2019). BERT: Pre-training of deep bidirectional transformers for language understanding. *Proceedings of NAACL-HLT 2019*, 4171-4186. https://doi.org/10.18653/v1/N19-1423

Vaswani, A., Shazeer, N., Parmar, N., Uszkoreit, J., Jones, L., Gomez, A. N., Kaiser, L., & Polosukhin, I. (2017). Attention is all you need. *Advances in Neural Information Processing Systems, 30*. https://arxiv.org/abs/1706.03762

Evaluación Parcial N.º 3: Encargo del estudiante. (2025). *Deep Learning (AVY1103)* [Pauta y corpus académico].

OpenAI. (2026). *ImageGen* [Modelo de generación de imágenes]. Visuales de la presentación.

### Reproducibilidad del informe

`Informe_EP3.md` es la fuente de contenido y `generar_informe.py` dibuja los BPMN y genera `Informe_EP3.pdf`. Ejecuta `python generar_informe.py` desde esta carpeta. El generador lee las métricas existentes en `resultados.json`; no ejecuta el entrenamiento ni modifica los CSV o `facturas.sqlite`.
