## Slide 1: Extracción de datos de facturas con Transformers

El caso de ClienteCorp parte de un proceso repetitivo: leer cada factura y traspasar sus datos. En esta evaluación implementamos un extractor de entidades con BERT y guardamos los resultados normalizados en SQLite. En la defensa vamos a revisar tanto el rendimiento del modelo como la forma en que se cargaron los datos.

## Slide 2: El desafío de ClienteCorp

Los 30 documentos contienen 31 líneas de productos o servicios. Buscamos 15 tipos de entidad, desde el número de factura y la fecha hasta los montos de cada ítem, el neto, el IVA y el total final. Todas las facturas del corpus tienen texto disponible. Si se incorporan escaneos, se necesita OCR antes del modelo.

## Slide 3: Transformer frente a una RNN

Leamos los diagramas de izquierda a derecha. En una red recurrente, el estado de cada paso depende del anterior. En un Transformer, la autoatención calcula relaciones entre las posiciones de la secuencia dentro de cada capa. BERT usa contexto de ambos lados del token. Por ejemplo, para identificar un RUT, importa si aparece en el encabezado del emisor o en el bloque del cliente.

## Slide 4: De la factura a SQLite

Primero obtenemos el texto con pdfplumber y conservamos los saltos de línea. BERT etiqueta palabras con BIO y reconstruimos los tramos para obtener entidades completas. Validamos la estructura y normalizamos los valores antes de guardar. Cuando la estructura extraída tiene un problema, probamos una recuperación acotada a la plantilla conocida y registramos que se activó.

## Slide 5: Cómo entrenamos el extractor

Se construyeron 454 anotaciones de referencia a partir de las facturas. B indica el inicio de una entidad, I una palabra dentro de ella y O una palabra fuera de ella. Separamos documentos completos para evitar que palabras de una misma factura aparecieran en entrenamiento y prueba. Ajustamos las últimas dos capas de BERT y la cabeza de clasificación. De 22 épocas, la 16 fue la primera con el mejor F1 de validación.

## Slide 6: Validación antes de guardar

Convertimos fechas a ISO y montos a enteros en pesos chilenos. Comprobamos formato y dígito verificador de RUT. También revisamos multiplicaciones y sumas de los montos, además del cálculo del IVA. Las 63 alertas quedaron en una tabla con el documento de origen para que se pueda revisar el valor sin alterarlo.

## Slide 7: Una factura, varios ítems

La consulta del informe usa una relación de uno a muchos entre facturas e ítems. Al consultar F-2023-001 aparecen el laptop por 750 mil pesos y el mouse por 15 mil. Los ítems suman 765 mil pesos netos y el total con IVA es 910 mil 350. Esta factura fue una de las siete recuperadas por plantilla después de que BERT duplicara una etiqueta de dirección.

## Slide 8: Evaluación en facturas reservadas

Las seis facturas de prueba tenían 94 entidades esperadas. En la salida de BERT encontramos 85 coincidencias exactas, 18 predicciones adicionales o con límites erróneos y nueve entidades omitidas o mal delimitadas. La precisión fue 82,5 %, el recall 90,4 % y el F1 micro 86,3 %. Dirección del cliente fue el campo más difícil, con un F1 de 40,0 %.

## Slide 9: Alcance y siguientes pruebas

La carga operativa dejó 30 facturas y 31 ítems en SQLite. Veintitrés provinieron de la salida de BERT y siete de la recuperación por plantilla. Para probar el sistema en un escenario más cercano a ClienteCorp, ampliaríamos el corpus a otros diseños y escaneos y prepararíamos referencias con anotación independiente.

## Slide 10: Referencias

El trabajo de Vaswani y colaboradores fundamenta la autoatención y el de Devlin y colaboradores describe BERT. La pauta y el corpus corresponden a Deep Learning AVY1103. El informe incluye las referencias completas y la atribución de los visuales a ImageGen.
