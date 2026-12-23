# AXON CosmoCore · Manual científico

[Portada](../README.es.md) · [English](science.md) · [Seminario](seminar.es.ipynb) · [Registro de validación](validation.md#es)

**¿Qué podemos deducir de dos curvas?** Este manual sigue una modificación del modelo desde los parámetros de entrada hasta su efecto en una predicción. El primer ejercicio utiliza el prototipo público. El segundo trabaja con resultados exportados desde AXON Pro 2.7 dev. Puedes comprobar ambos cálculos sin instalar Pro.

## 1. Cambiar la historia de la expansión

Después de la [instalación](quickstart.md#es), ejecuta `python -m examples.expansion` desde la raíz del proyecto con el entorno activo. El [programa](../examples/expansion.py) compara dos modelos planos con ecuación de estado constante para la energía oscura. Ambos tienen H₀ = 67,4 km s⁻¹ Mpc⁻¹, densidad física de bariones 0,0224 y densidad física de materia oscura fría 0,120. Aquí la densidad física se expresa como Ωᵢh², donde h = H₀ / (100 km s⁻¹ Mpc⁻¹).

Al cambiar w de −1 a −0,8, la densidad de energía oscura evoluciona con el factor (1 + z)³⁽¹⁺ʷ⁾. En z = 0 ese factor vale uno en ambos casos. En z = 1, H pasa de 120,670333 a 127,146425 km s⁻¹ Mpc⁻¹. Al dividir la diferencia por la referencia obtenemos un 5,366764 %.

![Cambio relativo de la tasa de expansión](expansion.svg)

**Ejercicio.** Busca la mayor diferencia relativa entre las 121 filas. En esta cuadrícula aparece en z = 0,75. Reduce el paso a la mitad para comprobar con qué precisión puedes localizar el máximo. Mantén fijas las densidades físicas.

## 2. Modificar el espectro primordial

El segundo ejercicio mantiene fija la expansión de fondo y modifica la potencia primordial de curvatura. Tiene su propio [registro de parámetros](cmb-demo/run.json). Aquí Ωₘ = 0,315 incluye neutrinos masivos. Al calcular la contribución de materia oscura fría se utiliza la densidad física de neutrinos que proporciona CAMB. Conviene distinguir esta elección de la del ejercicio anterior.

$$
\mathcal P_\mathcal R(k)=A_s\left(\frac{k}{k_*}\right)^{n_s-1}
\left[1+A\exp\left(-\frac{\ln^2(k/k_0)}{2\sigma^2}\right)\right].
$$

La escala pivote k★ define la amplitud de referencia Aₛ. El centro del rasgo k₀ = 0,04 Mpc⁻¹ es una escala distinta. A = 0,12 define el incremento fraccional en ese centro. La anchura σ = 0,16 se mide en el logaritmo natural del número de onda. Si A = 0, el rasgo desaparece y sus valores de centro y anchura dejan de poder identificarse.

![Potencia primordial con y sin rasgo en AXON Pro](screens/pk-ES.png)

La [tabla primordial](cmb-demo/primordial.csv) contiene 1.601 muestras. El máximo muestreado aparece en k ≈ 0,040101 Mpc⁻¹, con un incremento del 11,9985 %. El centro exacto cae entre dos puntos. La mayor discrepancia absoluta entre el cambio fraccional exportado y la función analítica evaluada en esos mismos puntos es 1,83 × 10⁻¹⁰.

## 3. Leer los espectros del fondo cósmico de microondas

CAMB combina contribuciones de distintos números de onda en cada multipolo angular ℓ. TT representa la potencia de temperatura, EE la potencia de polarización de tipo E y TE su correlación cruzada. Los espectros escalares exportados incorporan el efecto de lente gravitatoria y se expresan en µK².

$$
D_\ell^{XY}=\frac{\ell(\ell+1)}{2\pi} C_\ell^{XY},\qquad
\Delta D_\ell=D_{\ell,\mathrm{feature}}-D_{\ell,\mathrm{base}}.
$$

![Predicción de TT y diferencia respecto a la referencia](screens/tt-ES.png)

Empieza por el panel inferior. En cada canal, localiza el máximo de |ΔDℓ| entre 2 y 2000 y recupera su signo. La [tabla del fondo cósmico](cmb-demo/cmb.csv) tiene una fila por multipolo y seis columnas de espectros.

| Canal | ℓ del mayor cambio absoluto | Cambio con signo (µK²) |
| --- | ---: | ---: |
| TT | 523 | +179,45292 |
| EE | 644 | +1,61311 |
| TE | 477 | −5,67688 |

En ℓ = 523, TT cambia un 6,970 %. Esa cifra mide el cambio relativo de potencia angular en ese multipolo. De ella no se puede deducir la temperatura media del fondo ni la significación estadística del rasgo.

![Espectro cruzado TE con regiones positivas y negativas](screens/te-ES.png)

TE cruza el cero entre ℓ = 52 y 53 y de nuevo entre 211 y 212. Cerca del cero un cociente puede crecer arbitrariamente. En esas regiones utiliza diferencias con signo en µK².

## 4. Comprobar el resultado

- **Sin CAMB**, abre el [seminario](seminar.es.ipynb). GitHub muestra los resultados guardados. Las cuatro celdas de código utilizan la biblioteca estándar de Python para verificar tres huellas digitales, evaluar el rasgo y recuperar los máximos. Mantén [plot.png](cmb-demo/plot.png) junto a los CSV. Cambiar los saltos de línea puede alterar las huellas.
- **Con CAMB 1.6.5 y NumPy**, ejecuta `python examples/check_cmb.py` desde la raíz del repositorio. El [programa independiente de la interfaz](../examples/check_cmb.py) recalcula ambos espectros utilizando 16.385 puntos para el rasgo primordial frente a los 8.193 de la aplicación. Ambas cuadrículas abarcan de 10⁻⁹ a 10³ Mpc⁻¹. La tabla destinada a la visualización cubre un intervalo menor.
- **Con [AXON Pro](../pro/README.es.md)**, entra en Lite, recupera la cosmología inicial en 02 y abre 08 P(k) · CAMB. Introduce 12 %, 0,04 Mpc⁻¹ y 0,16. Pulsa Calcular CMB, selecciona TE y exporta a una carpeta nueva. Compara los parámetros del registro antes de revisar los números.

La comprobación admite una diferencia absoluta de 10⁻⁶ µK² más 10⁻⁶ veces el valor absoluto de cada referencia. En Windows, el modelo de referencia coincidió exactamente. La mayor discrepancia del modelo con rasgo fue 6,90 × 10⁻⁸ µK² en TT. Ambas ejecuciones usan CAMB. Este ensayo comprueba la sensibilidad a la cuadrícula y la exportación. La comparación con otro motor requiere un ensayo distinto.

## 5. Decidir qué ajuste tiene sentido

Para un vector de datos gaussiano d con covarianza fija C y una predicción m, el punto de partida es

$$
\chi^2(\theta)=[d-m(\theta)]^\mathsf{T}C^{-1}[d-m(\theta)].
$$

Verifica las magnitudes medidas, las unidades, el orden de las filas y los cortes de selección antes de calcular los residuos. Resuelve el sistema lineal con C. Cuando la covarianza depende del modelo también hay que considerar la normalización. En Planck se utilizan las verosimilitudes específicas de cada producto. Las curvas teóricas de este ejercicio por sí solas no permiten calcular la probabilidad de una detección.

Las [notas del prototipo público](validation.md#es) explican el desplazamiento de magnitud en supernovas y la sustitución de errores en BAO. Revísalos antes de interpretar un ajuste. En Pro, elige una muestra de supernovas y su covarianza correspondiente. Evita contar dos veces los mismos objetos y verifica por separado la edición de DESI.

### La ejecución independiente de Planck

El ajuste conjunto ΛCDM plano estima H₀, Ωₘ, Ωᵦh², nₛ, Aₛ, τ y el parámetro de calibración A_planck. Este último tiene una distribución gaussiana a priori de media 1 y desviación típica 0,0025, restringida al intervalo de 0,98 a 1,02. Se combinan Plik Lite TTTEEE, Commander TT, SimAll EE, Pantheon+ sin calibradores y DESI DR1. **El ajuste no incluye el rasgo primordial del ejercicio.**

Hay cuatro conjuntos de 16 caminantes con 5.000 pasos previstos. Al descartar los primeros 1.000 pasos de cada conjunto quedarían 256.000 posiciones correlacionadas. Compara trazas e intervalos entre conjuntos, examina tiempos de autocorrelación y tamaños efectivos de muestra y estudia la sensibilidad al centro de partida común. Los caminantes del mismo conjunto interactúan. Tratarlos como cadenas independientes puede inducir a error al evaluar la convergencia.

## 6. Comunicar un resultado verificable

Conserva el commit, versiones de los motores, modelo, unidades, parámetros fijos y libres, distribuciones a priori, huellas de los datos, cortes de selección, covarianza, semillas, descarte y diagnósticos pendientes. Indica si presentas una predicción, un contraste numérico o un ajuste observacional. Cita [AXON](../CITATION.cff), los motores y las ediciones concretas de los catálogos.

## Lecturas recomendadas

- [Seljak & Zaldarriaga (1996) · A Line of Sight Approach to Cosmic Microwave Background Anisotropies](https://arxiv.org/abs/astro-ph/9603033)
- [CAMB · Calculation results](https://camb.readthedocs.io/en/latest/results.html)
- [Planck Collaboration · Planck 2018 results VI](https://arxiv.org/abs/1807.06209)
- [emcee · Autocorrelation analysis and convergence](https://emcee.readthedocs.io/en/stable/tutorials/autocorr/)
