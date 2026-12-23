# Reproducing the numerical checks

[Source setup](README.md) · [Español](#es) · [Reference counts](coverage-reference.json)

**Question.** When both the model and measurement covariance are known, how often does a nominal 95% joint confidence region contain the injected parameters?

CLASS generates seven volume distances with H₀ = 67.4 km/s/Mpc and Ωₘ = 0.315. The synthetic errors are 1% with correlation 0.3 raised to the index separation. CAMB supplies the fit. Only these two parameters vary. The confirmatory run uses ten batches of 200 draws. It repeats the same seeds as the internal test, so the total remains 2,000.

| Quantity | Nominal 68.27% | Nominal 95% |
|---|---:|---:|
| H₀ | 1,384 | 1,896 |
| Ωₘ | 1,360 | 1,906 |
| Joint | 1,360 | 1,899 |

The joint fraction was **94.95%**. The simultaneous interval for this fraction was 93.52–96.15% using exact binomial intervals and a Bonferroni adjustment for six checks. In the negative control the reported covariance was divided by four. Joint coverage fell to **53.15%** (1,063/2,000). The test detects this deliberate error.

Run from the pro directory after building CLASS. Use a fresh output name.

~~~bat
.venv\Scripts\python.exe confirm24.py check.json
.venv\Scripts\python.exe benchmark27.py
.venv\Scripts\python.exe -m unittest -v tests.test_shell15 tests.test_resources12 tests.test_precision_desktop
~~~

The first command tests frequentist coverage of geometric fits. The second isolates HDF5 postprocessing costs. The last runs 13 desktop checks without observational catalogues. The full development suite uses additional inputs. Some tests read measurement files directly under axon/data and require the exact fixtures in [sources.json](axon/data/sources.json). Historical archive tests need AXON_ARCHIVE. AXON_SLOW enables longer tests.

**Limits.** This does not measure MCMC credible interval coverage or convergence of the cosmological fit to Planck. The paused joint run and independent multi-node verification remain open. No chain files are published.

<a id="es"></a>
## Qué se ha comprobado

Se inyectaron H₀ = 67,4 km/s/Mpc y Ωₘ = 0,315 en siete distancias sintéticas calculadas con CLASS. Se ajustaron con CAMB utilizando la covarianza conocida. Solo variaron esos dos parámetros.

La región conjunta nominal del 95 % incluyó los parámetros verdaderos en **1.899 de 2.000 ajustes**. Al dividir deliberadamente la covarianza por cuatro, la cobertura bajó al **53,15 %**. El control detectó el error. Al repetir las mismas semillas se comprueba la reproducibilidad sin aumentar la muestra.

Tras [compilar CLASS](README.es.md), ejecuta los tres comandos anteriores para repetir la prueba de cobertura con un archivo de salida nuevo, medir el posprocesado HDF5 y probar el escritorio sin catálogos. La batería completa de desarrollo requiere datos adicionales. El resultado mide intervalos de confianza en el escenario simulado. Siguen pendientes la convergencia de la campaña conjunta de Planck y la verificación física en varios nodos.
