# AXON COSMOCORE 2.5 dev1 · Fiabilidad estadística

## Usar el informe

1. Elige datos, modelo y motor. Selecciona emcee y configura la semilla inicial, caminantes, pasos y descarte.
2. En Experimentos selecciona cuatro o más semillas consecutivas y pulsa Añadir ajuste. Para comparar motores, cambia solamente el motor y añade las mismas semillas. El modelo Lab continúa limitado a CAMB.
3. Ejecuta el plan. Al finalizar, pulsa Fiabilidad. La carpeta del lote conserva reliability.txt y reliability.json. Los archivos individuales siguen conteniendo las cadenas y el diagnóstico de cada ajuste.
4. Si aparece Revisar, examina primero qué parámetro y posición de caminante fallan, la evolución de las cadenas, los límites del prior y la estabilidad entre mitades. Aumenta la longitud si las cadenas son cortas. Una cadena estancada o una posterior con modos aislados requiere examinar el modelo, la inicialización y el muestreo.

Se agrupan configuraciones idénticas salvo semilla, carpeta de resultados e identificador. Se comprueban además las huellas de las entradas, parámetros, límites y versión. Las rutas o etiquetas distintas pueden separar grupos aunque los números coincidan. Las semillas repetidas o ausentes impiden el diagnóstico conjunto. Para dynesty se mantiene el ESS de los pesos de cada ejecución.

## Qué se calcula

Los caminantes de un ensemble emcee interactúan. Para cada posición se comparan las trayectorias de esa posición entre ejecuciones independientes. Se emplean los pasos almacenados tras el descarte antes de aplicar thinning. Cada trayectoria se divide en mitades y se elimina el punto central si la longitud es impar. El mínimo técnico de 20 pasos útiles permite hacer el cálculo, pero resulta insuficiente para las exigencias de precisión.

Se asignan rangos medios a los empates y se transforman con la inversa de la normal estándar en (r − 3/8)/(N + 1/4). Se toma el mayor R̂ entre los rangos normalizados y los rangos de las desviaciones absolutas respecto a la mediana. Con varianza interna nula se informa indeterminado. El ESS central usa las series de rangos normalizados. Para las colas se toma el menor ESS de los indicadores en los cuantiles 5 y 95 %. La autocovarianza se calcula mediante FFT, truncando las sumas por pares al primer valor no positivo e imponiendo monotonía. El ESS se limita al número de observaciones de las series comparadas.

Por parámetro se conservan el peor R̂ y los ESS mínimos entre posiciones. No se suman los ESS de los caminantes. Estos extremos son conservadores y pueden cambiar al aumentar el número de caminantes. El criterio operativo requiere R̂ < 1,01, ambos ESS ≥ 400, ausencia de alertas individuales y lote completo. Un resultado favorable no descarta modos que todas las réplicas hayan omitido.

Si hay una sola ejecución de cada motor para una misma configuración y semilla, se comparan las muestras marginales guardadas en samples.csv. W1 es la distancia de Wasserstein de orden uno en las unidades del parámetro. La diferencia de medianas se calcula como CLASS menos CAMB. El informe muestra estas comparaciones descriptivas incluso con cadenas cortas. Pueden incluir ruido de muestreo. No evalúan las correlaciones conjuntas.

## Ensayo directo con Pantheon agrupado y DESI DR1

En LCDM con CAMB se ejecutaron cuatro ensembles, semillas 42 a 45, ocho caminantes, 400 pasos y 100 descartados. Son 9.600 posiciones retenidas en conjunto. Se observaron deriva entre mitades y longitud insuficiente para estimar la autocorrelación según el control individual.

| Parámetro | R̂ máximo | ESS central mínimo | ESS colas mínimo |
| --- | ---: | ---: | ---: |
| H₀ | 1,17858 | 18,8 | 47,3 |
| Ωm | 1,18331 | 17,6 | 38,3 |

**El ajuste directo queda en revisión.** replicas_25.json y replicas_25.txt recogen el diagnóstico calculado a partir de las cadenas HDF5. replicas.py permite regenerar las cadenas y el informe en una carpeta nueva.

## Control largo sobre una aproximación del mismo ajuste

Se interpoló el logaritmo de la verosimilitud de CAMB sobre 41 × 41 puntos del prior de LCDM. Se comprobó contra CAMB directo en 100 puntos adicionales del prior y otros 100 en H₀ de 66 a 73 y Ωm de 0,26 a 0,35. El máximo error absoluto observado en log L fue 0,06558 y 0,001531 respectivamente. Son máximos empíricos en esos puntos.

Se ejecutaron cuatro ensembles de ocho caminantes y 12.000 pasos, con descarte de 2.000. La comparación numérica de referencia integra la misma interpolación en 801 × 801 puntos.

| Parámetro | R̂ máximo | ESS central mín. | ESS colas mín. | Mediana emcee | Mediana por integración |
| --- | ---: | ---: | ---: | ---: | ---: |
| H₀ | 1,00339 | 876 | 2767 | 68,86215 | 68,86518 |
| Ωm | 1,00770 | 976 | 2614 | 0,295092 | 0,295088 |

Los controles de R̂ y ESS se cumplen para la superficie interpolada. El resultado respalda el muestreo en este ejemplo. La convergencia de cadenas largas que consulten CAMB directamente queda sin verificar. La interpolación se usa exclusivamente en validate_long.py.

## Recuperación con datos sintéticos BAO

Se genera el vector esperado de DESI DR1 con CAMB en H₀ = 67,4 y Ωm = 0,315. El ruido gaussiano se genera con la Cholesky de la covarianza completa y semilla 2026. Ambos motores ajustan los mismos vectores. Solo varían H₀ y Ωm, con priors uniformes de 50 a 90 y de 0,1 a 0,5. El resto de parámetros conserva los valores de AxonConfig. Esta prueba evalúa la inferencia condicional en un punto de LCDM y el modelo de ruido elegido. No valida toda la cadena experimental de DESI.

Se interpolan las predicciones de cada motor desde 21 × 21 puntos. La distancia máxima frente al cálculo directo en 12 puntos de control, medida con la covarianza, fue 0,000227 para CAMB y 0,000142 para CLASS. Se integra la posterior con regla trapezoidal. En 200 realizaciones se contrastaron mallas de 201 y 401 puntos por eje. Al refinar, la mediana de los datos observados cambió hasta 0,000506 en H₀ y 0,00000288 en Ωm. La cobertura central de Ωm pasó del 68 al 67,5 %. H₀ permaneció en el 64,5 %.

En los BAO observados, las medianas de la malla fina fueron 68,86463 y 0,294775 con CAMB, frente a 68,86103 y 0,294776 con CLASS. W1 fue 0,003524 para H₀ y 0,00000170 para Ωm. En Ωm la diferencia de medianas es menor que el cambio observado al refinar la malla. No procede atribuir precisión física a esas últimas cifras.

### Ampliación a 1.000 realizaciones

Las primeras 200 realizaciones se incluyen en las 1.000. El sesgo es el promedio de la mediana posterior menos el valor inyectado. El error Monte Carlo corresponde a ese promedio. RMSE mide la raíz del promedio de errores cuadráticos de las medianas.

| Motor | Parámetro | Sesgo | Error Monte Carlo | RMSE | Cobertura 68 % | Cobertura 95 % |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| CAMB | H₀ | +0,05533 | 0,02136 | 0,67729 | 67,9 % | 94,5 % |
| CLASS | H₀ | +0,05319 | 0,02140 | 0,67841 | 67,8 % | 94,5 % |
| CAMB | Ωm | +0,001761 | 0,000495 | 0,015750 | 68,9 % | 95,3 % |
| CLASS | Ωm | +0,001764 | 0,000495 | 0,015751 | 68,9 % | 95,3 % |

La incertidumbre binomial típica de estas coberturas es de unos 1,5 y 0,7 puntos porcentuales respectivamente. Hay un desplazamiento medio positivo de las medianas, pequeño frente al RMSE pero superior al error Monte Carlo estimado. Los motores comparten simulaciones, parámetros fijos, priors y método de integración. Harían falta más puntos de inyección y otros estimadores para atribuir el desplazamiento a una causa. No se aplica una corrección empírica a los datos observados.

## Reproducción en PowerShell

Tras instalar AXON, ejecuta desde la carpeta que contiene start_axon.bat. Los scripts de validación regeneran sus JSON en esa carpeta. Las réplicas directas se guardan en una carpeta nueva de AXON/runs.

~~~powershell
$env:AXON_SLOW = '1'
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe replicas.py
.\.venv\Scripts\python.exe validate_long.py
.\.venv\Scripts\python.exe validate_recovery.py
.\.venv\Scripts\python.exe validate_recovery.py 1000
~~~

El fichero recovery_201.json conserva la comprobación inicial de malla gruesa. recovery_25.json y recovery_25_1000.json corresponden a la malla fina. Las pruebas se realizaron en Windows x64 reutilizando el entorno de Python 3.13 de 2.3 con las mismas dependencias. Se superaron 25 pruebas en la batería completa y, tras añadir el emparejamiento entre motores, 11 en la batería específica, incluida una nueva prueba de pares. En total se comprobaron 26 casos distintos.
