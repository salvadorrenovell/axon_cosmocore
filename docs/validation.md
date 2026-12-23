# What the numbers establish

[Home](../README.md) · [Español](#es) · [Run the example](quickstart.md#experiment)

<a id="public"></a>
## Public prototype

| Question | What the code does | Consequence |
| --- | --- | --- |
| What sets the expansion curve? | The [example](../examples/expansion.py) holds H₀, physical baryon and cold dark matter densities, curvature, neutrino mass and effective species count fixed. Only constant w changes. | The curve compares theoretical backgrounds. It contains no observations. |
| Which supernovae enter the fit? | The [SN likelihood](../axon/likelihoods/snia.py) keeps z > 0.01, uses individual magnitude errors and fits a common offset at each point. | A free offset absorbs the absolute scale. Full survey covariance and independent absolute calibration require separate treatment. |
| How are BAO errors handled? | The [BAO reader](../axon/likelihoods/bao.py) can select a single observable per row and assign a unit error when the supplied uncertainty is nonpositive. | Check observable, units, sound-horizon convention and covariance before interpretation. Avoid reporting survey constraints from that fallback. |
| Did the fit use the intended data? | The [runner](../axon/pipeline/runner.py) checks for local files during default loading. | Inspect the loaded likelihoods and row counts. A completed chain alone cannot establish data provenance or convergence. |

For a reproducible fit, record the model, free and fixed parameters, priors, input hashes, selection cuts, covariance, seeds and sampler settings. Inspect traces and effective sample sizes. For evidence comparisons also report prior volumes and uncertainty in log evidence.

<a id="pro"></a>
## AXON Pro · development record

**23 December 2026.** [Pro source](../pro/README.md) is available separately from the prototype. The internal Windows candidate passed 159 distinct tests across multiple runs. A source rebuild reproduced [the coverage study](../pro/VALIDATION.md). The joint Planck campaign is paused at 1,516 / 4 / 4 / 4 steps. No convergence claim follows from these partial runs.

Earlier checks, 22 December 2026

- **Desktop.** A repeat run passed 128 tests. The Windows check covered two interface styles, seven languages and three window sizes in a temporary profile. A first-run discrepancy in a zero-amplitude spectrum comparison reached 8.88 × 10⁻¹⁶ in absolute value. Exact repeats passed. The cause remains open.
- **Planck.** Plik Lite TTTEEE, Commander TT and SimAll EE passed initial likelihood checks with clipy-like. The planned joint ΛCDM run includes Pantheon+ without calibrators and DESI DR1. Four ensembles of 16 walkers target 5,000 steps each with 1,000 discarded. They start near the same centre. Mixing, sensitivity to initialization and convergence still require review. Native clik equivalence remains unverified.
- **Computing.** A local restart test matched a serial control using a test interface. A real two-node Slurm run remains pending.

<a id="es"></a>
## Qué permiten concluir los resultados

[Portada](../README.es.md) · [Primer experimento](quickstart.md#experimento)

En la versión pública conviene comprobar cuatro puntos antes de comunicar resultados.

1. **Expansión.** El ejemplo mantiene fijos H₀, las densidades físicas de bariones y materia oscura fría, la curvatura, la masa de neutrinos y el número efectivo de especies. Solo cambia el valor constante de w. Ambas curvas son predicciones teóricas.
2. **Supernovas.** La [verosimilitud](../axon/likelihoods/snia.py) selecciona z > 0,01, usa errores individuales y ajusta un desplazamiento común. Ese parámetro absorbe la escala absoluta. La calibración independiente y la covarianza completa requieren tratamiento específico.
3. **BAO.** El [lector](../axon/likelihoods/bao.py) puede elegir una única medida por fila y asignar incertidumbre unitaria a errores no positivos. Revisa magnitud, unidades, convención del horizonte acústico y covarianza. Evita presentar ese cálculo de respaldo como una restricción del sondeo.
4. **Datos y muestreo.** El [motor](../axon/pipeline/runner.py) busca archivos locales. Verifica qué bloques y cuántas filas entraron en el ajuste. Conserva parámetros libres y fijos, distribuciones a priori, huellas de los datos, cortes, covarianza, semillas y configuración. Revisa trazas y tamaños efectivos de muestra. Para comparar evidencias, informa también de los volúmenes a priori y la incertidumbre de la logevidencia.

<a id="pro-es"></a>
## AXON Pro · registro de desarrollo

**23 de diciembre de 2026.** Las [fuentes de Pro](../pro/README.es.md) se publican por separado del prototipo. La candidata interna de Windows superó 159 pruebas distintas en varias tandas. La recompilación reprodujo [el ensayo de cobertura](../pro/VALIDATION.md#es). La campaña conjunta de Planck sigue en pausa con 1.516 / 4 / 4 / 4 pasos. Estos datos parciales no acreditan convergencia.

Controles anteriores del 22 de diciembre de 2026

- **Escritorio.** La segunda ejecución superó 128 pruebas. El ensayo de Windows combinó dos interfaces, siete idiomas y tres tamaños de ventana en un perfil temporal. La primera comparación de espectros con amplitud cero mostró una diferencia absoluta máxima de 8,88 × 10⁻¹⁶. Las repeticiones exactas pasaron. La causa sigue abierta.
- **Planck.** Plik Lite TTTEEE, Commander TT y SimAll EE superaron los controles iniciales con clipy-like. El ajuste conjunto ΛCDM incorpora Pantheon+ sin calibradores y DESI DR1. Se han previsto cuatro conjuntos de 16 caminantes, 5.000 pasos por conjunto y 1.000 de descarte. Parten cerca del mismo centro. Queda estudiar mezcla, sensibilidad al inicio y convergencia, además de contrastar con clik nativo.
- **Cómputo.** Una reanudación local con una interfaz de prueba coincidió con el control secuencial. Sigue pendiente la ejecución real en dos nodos Slurm.
