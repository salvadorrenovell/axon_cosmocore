# AXON Pro 2.7.0.dev1 · 23 December 2026

[English setup](README.md) · [Instalación](README.es.md) · [Scientific checks](VALIDATION.md)

### Source preview for Windows x64

- Lite connects CAMB and CLASS to the same selection of observations. The preview indicates which data enter the fit.
- Precision checks stored blocks and requests a checkpoint pause after 15 minutes by default. Allow time for the current block to finish.
- Experiments compares compatible runs. Short chains report missing diagnostics where appropriate.
- The package separates source from catalogues, prebuilt executables and experimental chains. Keep the 2.0 environment separate. Back up work before switching versions.

### Edición de desarrollo para Windows x64

- Lite permite contrastar CAMB y CLASS y distingue la vista previa de la selección real de datos.
- Precision comprueba los bloques guardados. La pausa se solicita a los 15 minutos por defecto y espera al final del bloque.
- Experimentos compara ejecuciones compatibles. Las cadenas cortas señalan las limitaciones del diagnóstico.
- Se distribuyen las fuentes sin catálogos, ejecutables precompilados ni cadenas experimentales. Conserva el entorno 2.0 por separado y guarda una copia de los trabajos antes de cambiar de versión.

### Evidence / Evidencia

The internal Windows candidate passed 159 distinct tests across multiple runs. A source rebuild reproduced the six coverage checks and passed 13 catalogue-free desktop tests after correcting two empty-state issues. No claim of full Planck convergence or multi-node scaling is made.

La candidata interna superó 159 pruebas distintas en varias tandas. Tras recompilar desde las fuentes se reprodujeron los seis controles de cobertura y se superaron 13 pruebas de escritorio sin catálogos después de corregir dos incidencias. La convergencia de Planck y el escalado multinodo permanecen abiertos.
