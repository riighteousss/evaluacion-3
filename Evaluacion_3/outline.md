# Evaluación Parcial 3 · Propuesta de presentación

Caso ClienteCorp S.A. · Deep Learning (AVY1103)

1. **Portada — Extracción de datos de facturas con Transformers.** Caso, asignatura y equipo.
2. **Problema y datos.** Automatizar la captura de 15 tipos de entidad. Se verificó que las 30 facturas simuladas tienen texto seleccionable, 31 ítems en total y ninguna imagen de página.
3. **Fundamentos.** Autoatención y contexto bidireccional de BERT. Diferencias con el procesamiento secuencial de una RNN. Etiquetado BIO para entidades de varias palabras.
4. **Arquitectura.** Lectura de PDF, tokenización, NER de las 15 entidades, agrupación de ítems, validación y carga en SQLite. OCR como extensión para documentos escaneados.
5. **Gold standard y ajuste.** CSV anotado y revisado contra los PDF. Partición por factura, con una prueba reservada. Ajuste del modelo preentrenado y criterios de selección.
6. **Normalización.** Fechas ISO, montos CLP enteros, direcciones y formato de RUT. Alertas por dígito verificador o inconsistencias aritméticas en el material simulado.
7. **Base de datos y demostración.** Relación factura–ítems, claves e integridad. Evidencia del flujo y consulta de una factura con dos productos.
8. **Evaluación.** Precisión, recall y F1 sobre entidades por coincidencia exacta. Resultados reales por entidad, tamaño de prueba y ejemplos de errores.
9. **Conclusiones y mejoras.** Alcance observado, impacto para ClienteCorp y cómo comprobar generalización a otros formatos y escaneos.
10. **Referencias APA.** Bibliografía y procedencia de los datos y de cualquier material visual utilizado.

Evidencias por generar para las diapositivas 7 y 8: captura de la consulta en SQLite, salida de una ejecución y tabla de métricas del modelo. No hay imágenes preexistentes asignadas a la presentación.
