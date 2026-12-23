# AXON COSMOCORE 2.6 dev1 · Campañas y validación directa

## Cómo reproducir el control en la interfaz

1. En Datos deja Pantheon agrupado y DESI DR1, sin CMB ni crecimiento. Mantén LCDM con CAMB y los parámetros originales en Cosmología.
2. En Campañas usa 12.000 pasos máximos, 2.000 de descarte, bloques de 500 y semilla 42. Elige la malla para el ensayo acelerado. Sin marcar la casilla se evalúa el motor en cada propuesta dentro del prior.
3. Pulsa Estimar coste. Se cronometran ocho evaluaciones y se extrapola el coste de las propuestas en serie o de preparar la malla. La cifra excluye escritura, diagnóstico, muestreo sobre malla y comparación final. Para modelos caros puede variar mucho con los parámetros y la carga del equipo.
4. Pulsa Iniciar. Al finalizar, Carpeta permite consultar campaign.json con el historial, los avisos y los parámetros. samples.csv contiene los valores retenidos, concatenados por cadena. checkpoint.npz conserva la matriz tridimensional de cadenas, incluidos los pasos descartados, y los estados de continuación.
5. Para interrumpir, pulsa Detener. Espera al mensaje y abre Carpeta. En Reanudar elige el checkpoint.npz de una campaña incompleta. AXON retoma el último bloque guardado o la última fila de malla guardada y crea otra carpeta. La parte de trabajo posterior a ese guardado se repite. Conserva los archivos CSV originales y las versiones usadas para el cálculo.

La pantalla Campañas utiliza seis cadenas Metropolis con propuesta gaussiana fija y semillas consecutivas. Su duración se adapta al diagnóstico. Los controles de emcee y dynesty de Análisis siguen siendo independientes. La reanudación aplica a los puntos de control de Campañas de esta edición. Los lotes anteriores conservan su sistema de reintento desde el inicio. La campaña guarda matrices en memoria y reescribe el punto de control en cada bloque. Vigila memoria y espacio disponible en ejecuciones extensas.

## Condición de parada

Cada bloque con al menos 20 pasos útiles calcula R̂ dividido, normalizado por rangos y plegado, ESS central y de colas, según la metodología de VALIDACION_25.md. Para detenerse se exigen al menos 1.000 pasos útiles por cadena y dos controles consecutivos con R̂ inferior a 1,01 y ambos ESS de al menos 400 para cada parámetro. La aceptación y el contraste de motores generan avisos adicionales. El contraste externo de Campañas se hace en la mediana al finalizar, si está activado.

- **criteria_met** indica cumplimiento de las condiciones de muestreo. Revisa también los avisos y la sensibilidad a las semillas.
- **limit** indica que se ha agotado el presupuesto antes de cumplirlas.
- **invalid_grid** indica que el contraste posterior ha fallado. Descarta los resultados de esa malla y ejecuta el cálculo directo.

La parada automática depende de muestras sucesivas que se solapan. Puede pasar por alto regiones de probabilidad que ninguna cadena explore. El control prolongado con longitud prefijada permite contrastar la parada en el caso ensayado.

## Control prolongado directo

El script validate_direct.py ejecutó seis procesos independientes con CAMB, Pantheon agrupado y DESI DR1, geometría plana LCDM, H₀ y Ωm libres, los demás parámetros predeterminados y semillas de 42 a 47. Los puntos iniciales se distribuyeron uniformemente en H₀ de 64 a 74 y Ωm de 0,24 a 0,38. Cada paso añade (u, −0,012u + 0,014v) con u y v normales estándar independientes. Los pasos fuera del prior se rechazan. Se usó el cociente de verosimilitudes en el interior de los priors uniformes.

La ejecución directa completó 12.000 pasos por cadena en 94,62 s locales, con 2.000 descartados por cadena. La aceptación individual varió entre 40,08 y 40,99 %. Hay 60.000 muestras retenidas con autocorrelación.

| Parámetro | P16 | Mediana | P84 | R̂ | ESS central | ESS colas |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| H₀ | 68,20287 | 68,86856 | 69,54159 | 1,00146 | 4436 | 6885 |
| Ωm | 0,283239 | 0,295063 | 0,307234 | 1,00101 | 4178 | 6713 |

El control acredita el comportamiento de estas cadenas Metropolis en este caso. La validación no se extiende automáticamente a emcee, dynesty, otros modelos o combinaciones de observaciones. Las cadenas directas completas están en direct_26.npz y su resumen en direct_26.json.

## Control acelerado y criterio de rechazo

La malla interpola el logaritmo de la verosimilitud con splines bicúbicos sobre 41 × 41 puntos del prior. Solo se habilita para LCDM con CAMB, Pantheon agrupado y DESI sin CSV. La campaña evalúa 100 puntos adicionales del prior y 100 en la zona de H₀ entre 66 y 73 y Ωm entre 0,26 y 0,35. Rechaza la malla si el error absoluto máximo observado supera 0,5 o 0,01 respectivamente. Al terminar mide 64 muestras retenidas con CAMB directo y exige un error máximo de 0,01 en log L.

Los máximos observados fueron 0,06558, 0,001531 y 0,0003814. Son controles puntuales. Los diagnósticos cumplieron los criterios a los 3.000 pasos, dejaron de cumplirlos a los 3.500 y volvieron a cumplirlos a los 4.000 y 4.500. Exigir dos controles seguidos evitó detenerse en el primero. Al terminar, el peor R̂ fue 1,00537.

La ejecución acelerada tardó 16,52 s locales, incluida la construcción de la malla. Estimación inicial para la construcción y sus controles iniciales de 18,72 s. Los 15.000 vectores retenidos coincidieron elemento a elemento con el tramo equivalente de las cadenas directas usando las mismas semillas. Las medianas de la campaña fueron 68,86619 y 0,295288. Los tiempos se obtuvieron con distintas longitudes y distintos grados de paralelismo, por lo que su cociente no constituye un factor de aceleración controlado. fast_26.json conserva los controles y los percentiles.

## Comparación automática de modelos

En Experimentos añade configuraciones de modelos distintos y pulsa Ejecutar plan. En Fiabilidad se agrupan modelos que comparten motor, observaciones, huellas de archivos y covarianzas, versión y convención de verosimilitud. Para cada modelo se conserva el mejor punto muestreado entre las ejecuciones compatibles. Se ignoran las filas sin terminar. Solo aparece una tabla si existen al menos dos modelos distintos en el grupo.

Se calcula un AIC aproximado como el menor χ² muestreado más dos veces el número de parámetros libres. Se cuenta un intercepto perfilado adicional cuando se usan supernovas. Se informa la diferencia respecto al menor valor de la tabla. El cálculo usa los pasos posteriores al descarte de emcee o las evaluaciones guardadas por dynesty. El máximo muestreado depende del presupuesto de búsqueda. El criterio es exploratorio y puede alterar el orden respecto a una optimización completa. Compara presupuestos semejantes, contrasta los diagnósticos y evita interpretar el resultado como evidencia bayesiana.

## Reproducción desde PowerShell

Con el entorno instalado, desde la raíz de la aplicación, estos comandos recalculan los registros numéricos y ejecutan las pruebas. Los dos scripts sobrescriben sus propios archivos de validación.

~~~powershell
.\.venv\Scripts\python.exe validate_direct.py
.\.venv\Scripts\python.exe validate_campaign.py
$env:AXON_SLOW = '1'
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
~~~

El entorno usado para la validación fue Windows x64 con Python 3.13 y las dependencias locales del entorno de 2.3. Se probó la interrupción después del segundo bloque corto, la igualdad exacta del reinicio con una ejecución continua, la conservación del original, el rechazo de un entorno alterado y de campañas terminadas, los criterios de parada, la estimación de costes, el flujo de la interfaz PRO en modo sin pantalla y la exclusión de datos incompatibles al comparar modelos.

En el control acelerado se interrumpió otra ejecución al guardar el paso 3.000. Al reanudar, AXON conservó el historial, terminó de nuevo en el paso 4.500 y reprodujo exactamente los 15.000 vectores retenidos del tramo de referencia. El ensayo fue una cancelación controlada. No se simuló un corte físico de alimentación.

La batería completa superó 30 de 30 pruebas en 124,819 s. También se instaló un entorno nuevo sin conexión desde las 30 dependencias incluidas y se repitieron correctamente las cuatro pruebas de 2.6.
