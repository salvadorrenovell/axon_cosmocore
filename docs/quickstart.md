# AXON 2.0 · From a clean checkout to a prediction

[English home](../README.md) · [Español](#es) · [Scientific scope](validation.md)

For the Windows development edition, use the [AXON Pro setup guide](../pro/README.md#install).

<a id="install"></a>
## Install

Use Git and Python 3.10 or later with a working desktop for Qt. Start in a new directory. The [requirements](../requirements.txt) set lower bounds, so record the versions that actually install.

```sh
git clone https://github.com/salvadorrenovell/axon_cosmocore.git
cd axon_cosmocore
```

**Windows PowerShell** — run the two commands in turn. Wait for setup to succeed before launching.

```powershell
.\setup_windows.bat
.\start_axon.bat
```

The installer first tries local packages in `dependencies` and falls back to the internet if that fails. For strictly offline work, use the [local-only command](#offline). In a new PowerShell window use `.\venv\Scripts\python.exe` in place of `python` below.

**Manual setup for a POSIX shell** — these are source instructions. The Windows checks do not certify other operating systems.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python -m pip check
python run_gui.py
```

Choose the language and NORMAL or RETRO. Close the window before returning to the same terminal.

<a id="experiment"></a>
## Experiment

Run from the repository root in the installed environment. The command writes 121 predictions at intervals of 0.025 in redshift to standard output. Redirect to a new filename to save them.

```sh
python -m examples.expansion > expansion.csv
```

The [example](../examples/expansion.py) uses the AXON adapter to set CAMB parameters and requests only the background. The last column is 100 × (H(w = −0.8) / H(ΛCDM) − 1). Both H columns use km/s/Mpc. Reference values with CAMB 1.6.5 are rounded below.

| z | H(ΛCDM) | H(w = −0.8) | ΔH (%) |
| ---: | ---: | ---: | ---: |
| 0 | 67.40 | 67.40 | 0.00 |
| 0.5 | 89.12 | 93.80 | 5.26 |
| 1 | 120.67 | 127.15 | 5.37 |
| 2 | 204.36 | 211.35 | 3.42 |
| 3 | 307.82 | 314.31 | 2.11 |

Plot `delta_percent` against `z` to recreate the front-page curve. The script checks positive finite values, today's rate and a broad range for the contrast at z = 1. If you change the model, revisit that last check. The range is a regression guard for this example.

<a id="offline"></a>
## Offline installation and troubleshooting

With a virtual environment active and a complete directory of compatible wheels, use the following command to prevent an online fallback.

```sh
python -m pip install --no-index --find-links=dependencies -r requirements.txt
```

If a wheel is missing, match the Python version, OS and CPU architecture on a connected machine first. If you see an import error, check the interpreter and module location before reinstalling.

```sh
python -c "import sys, axon, camb; print(sys.executable, axon.__file__, camb.__version__)"
git rev-parse HEAD
python -m pip freeze
```

<a id="es"></a>
## Guía en español

Estas instrucciones corresponden al prototipo 2.0. Para la edición de desarrollo de Windows, consulta la [instalación de Pro](../pro/README.es.md#instalar).

[Portada](../README.es.md) · [Alcance científico](validation.md#es)

1. Instala Git y Python 3.10 o posterior. Clona el repositorio y entra en su carpeta con el [primer bloque de comandos](#install).
2. En Windows ejecuta `.\setup_windows.bat` y, cuando termine correctamente, `.\start_axon.bat`. El primer script intenta instalar paquetes locales y recurre a internet si faltan. Para evitarlo, crea un entorno virtual y utiliza el [comando sin conexión](#offline) con todos los paquetes compatibles disponibles.
3. En Linux o macOS sigue el bloque de instalación manual con una terminal POSIX. La comprobación de escritorio se realizó en Windows.
4. Escoge idioma y aspecto. Cierra la ventana para recuperar la terminal.

<a id="experimento"></a>
### Primer experimento

En PowerShell, desde la raíz del proyecto y tras instalar con el script de Windows, ejecuta lo siguiente con un nombre de salida nuevo.

```powershell
.\venv\Scripts\python.exe -m examples.expansion > expansion.csv
```

En un entorno POSIX activado usa `python -m examples.expansion > expansion.csv`. El [programa](../examples/expansion.py) obtiene el fondo cosmológico con CAMB a través del adaptador de AXON. Genera 121 filas separadas por Δz = 0,025. Las dos columnas de H se expresan en km/s/Mpc.

Compara los resultados con la [tabla de referencia](#experiment). Representa `delta_percent` frente a `z` para reconstruir la gráfica. El programa comprueba que las tasas sean positivas y finitas, que coincidan hoy y que la diferencia en z = 1 esté en el intervalo previsto para este ejemplo. Si cambias el modelo, revisa ese control.

Si falla una importación, comprueba el intérprete activo, la ubicación de AXON y la versión de CAMB con el bloque de diagnóstico anterior. Guarda el commit y las dependencias del entorno junto al CSV.
