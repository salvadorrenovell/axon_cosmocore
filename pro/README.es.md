# AXON CosmoCore Pro · 2.7.0.dev1

[Portada](../README.es.md) · [Guía de uso](docs/guide.es.md) · [English](README.md) · [Validación](VALIDATION.md#es) · [Novedades](CHANGELOG.md) · [GPL-3.0-only](LICENSE)

AXON permite explorar modelos cosmológicos, ajustar observaciones y revisar la calidad de las cadenas. Empieza por una predicción teórica sin catálogo. Después puedes incorporar mediciones con sus covarianzas.

| Espacio | Uso |
|---|---|
| Lite | Explorar H(z), calcular espectros, ajustar datos y exportar informes |
| Precision | Combinar las observaciones configuradas, guardar por bloques y reanudar |
| Experimentos | Comparar ejecuciones compatibles y diagnosticar réplicas |

<a id="instalar"></a>
## Instalación desde el código fuente

Usa Windows x64, Python 3.13 de 64 bits y la consola de herramientas nativas x64 de Visual Studio con C++ y Windows SDK. Desde la raíz del repositorio, ejecuta `cd pro` y luego cada línea por separado. Si falla alguna, resuelve el error antes de continuar.

~~~bat
py -3.13 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.lock
.venv\Scripts\python.exe -m pip check
.venv\Scripts\python.exe prepare_class.py
call engines\class\build.bat
.venv\Scripts\python.exe run_gui.py
~~~

El preparador verifica el SHA-256 del [archivo fuente de classy 3.3.4.0](https://pypi.org/project/classy/3.3.4.0/#files) y recupera 98 archivos originales. También admite la ruta a una copia local como argumento. Las [adaptaciones de CLASS](engines/class/AXON.md) ya están aquí.

**Primera prueba.** Abre Lite → 08 P(k) · CAMB. Pulsa Restablecer, calcula los espectros y exporta a una carpeta vacía. Comprueba los archivos `run.json` y `cmb.csv`.

Para ajustar datos, usa [la guía de observaciones](docs/guide.es.md#datos). Los catálogos se importan aparte. Para Precision instala primero las dependencias opcionales con `.venv\Scripts\python.exe -m pip install -r requirements-precision-windows.txt`. Se necesitan los productos de Planck y sus controles. La pausa se solicita a los 15 minutos por defecto y espera al guardado del bloque. El valor cero elimina el límite.

## Alcance

La publicación incluye código fuente. El instalador privado, los catálogos, las cadenas y el ejecutable de CLASS quedan fuera. Consulta [qué se ha comprobado](VALIDATION.md#es) antes de interpretar una cadena.

Código de AXON Pro © 2026 Salvador Renovell con [GPL-3.0-only](LICENSE). Se conserva el [aviso MIT del prototipo](../LICENSE). [CLASS](engines/class/COPYING.LESSER) y cada componente externo mantienen sus condiciones. Consulta las condiciones de publicación, notificación de errores y conservación de avisos de CAMB en LICENCE.txt. Al citar resultados, incluye el commit, los motores, los datos y la configuración.
