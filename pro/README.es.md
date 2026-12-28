# AXON CosmoCore Pro · 2.7.0.dev1

[Portada](../README.es.md) · [Guía de uso](docs/guide.es.md) · [English](README.md) · [Validación](VALIDATION.md#es) · [Novedades](CHANGELOG.md) · [GPL-3.0-only](LICENSE)

AXON permite explorar modelos cosmológicos, ajustar observaciones y revisar la calidad de las cadenas. Empieza por una predicción teórica sin catálogo. Después puedes incorporar mediciones con sus covarianzas.

| Espacio | Uso |
|---|---|
| Lite | Explorar H(z), calcular espectros, ajustar datos y exportar informes |
| Precision | Combinar las observaciones configuradas, guardar por bloques y reanudar |
| Experimentos | Comparar ejecuciones compatibles y diagnosticar réplicas |

## Instalador en línea para Windows x64 (candidato)

[Descargar el instalador en línea](installers/AXON_Pro_2.7.0.dev1_Windows_x64_Online_candidate.zip) (8,3 MiB). Extrae todos los archivos en una ruta corta y nueva y ejecuta `Install-AXON.cmd`. Descarga las 36 dependencias fijadas desde PyPI, verifica SHA-256, genera el instalador gráfico local con los scripts originales y ejecuta la autoprueba antes de abrirlo. No redistribuye los binarios del entorno Python/Qt ya empaquetados. Requiere internet durante la primera instalación (unos 256 MiB de ruedas, más Python 3.13 x64 si falta). Incluye el ejecutable de CLASS junto a sus fuentes y licencias correspondientes. **Prueba independiente en Windows Server 2022 (28 de diciembre de 2026): superada.** Se verificó la huella del ZIP, se instalaron las dependencias fijadas, se compiló el instalador local y se superaron las pruebas de interfaz e instalación/desinstalación aisladas en [GitHub Actions 52362713201](https://github.com/salvadorrenovell/axon_cosmocore/actions/runs/52362713201). No equivale a certificar toda la ruta de `Install-AXON.cmd` desde un PC sin Python, la firma digital ni la convergencia de Planck. [Notas e integridad](installers/README.md).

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

La publicación incluye código fuente y un instalador en línea candidato. El instalador autónomo original permanece privado. Los catálogos y las cadenas quedan fuera; el candidato en línea incorpora el ejecutable de CLASS con sus fuentes correspondientes. Consulta [qué se ha comprobado](VALIDATION.md#es) antes de interpretar una cadena.

Código de AXON Pro © 2026 Salvador Renovell con [GPL-3.0-only](LICENSE). Se conserva el [aviso MIT del prototipo](../LICENSE). [CLASS](engines/class/COPYING.LESSER) y cada componente externo mantienen sus condiciones. Consulta las condiciones de publicación, notificación de errores y conservación de avisos de CAMB en LICENCE.txt. Al citar resultados, incluye el commit, los motores, los datos y la configuración.
