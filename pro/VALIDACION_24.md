# AXON COSMOCORE 2.4 dev1 · Diagnóstico del CMB comprimido

## Uso

Activa CMB desde Datos y la comparación CAMB / CLASS en Cosmología. Al terminar el ajuste, consulta el panel de revisión de Resultados o el PDF. En run.json, dentro de cross, cada punto de control incorpora cmb_control. El programa calcula tres variantes adicionales de CLASS en el punto de referencia y otras tres en la mediana. Se mantiene la configuración habitual durante el muestreo. El laboratorio tabulado continúa limitado a CAMB.

El campo chi2.delta del contraste original conserva el valor absoluto y activa la alerta cuando supera 0,5. Las tablas nuevas usan el signo CLASS menos CAMB. El bloque de datos es una compresión de Planck y no incluye la verosimilitud de espectros completos.

## Ensayo factorial en LCDM

Con H₀ = 67,4, Ωm = 0,315, ωb = 0,0224, masa de neutrinos 0,06 eV y Neff = 3,046, CAMB obtiene χ² = 10,78576. Se modificó una entrada cada vez en CLASS y después ambas, conservando el vector observado y la matriz de covarianza. El valor de YHe compartido procede de CAMB en ese punto y vale 0,24589526.

| Recombinación de CLASS | Helio | χ² de CLASS | Δχ² con signo |
| --- | --- | ---: | ---: |
| HyRec | Propio | 10,04244 | −0,74332 |
| HyRec | Compartido | 10,40718 | −0,37858 |
| RECFAST | Propio | 10,39820 | −0,38756 |
| RECFAST | Compartido | 10,75350 | −0,03226 |

El cambio de helio explica una variación de +0,36474 con HyRec. El cambio a RECFAST con helio propio produce +0,35576. Los efectos interactúan, por lo que su suma no reproduce exactamente el control conjunto. Utilizar entradas compartidas reduce la independencia del control y sirve para localizar diferencias.

En la ejecución nativa el horizonte sonoro en desacoplamiento pasa de 144,39414 a 144,39839 Mpc y la distancia comóvil transversal de 13867,99590 a 13867,98137 Mpc. La escala acústica ℓA = π DM / rs pasa de 301,72689 a 301,71769. La diferencia procede principalmente del horizonte sonoro. No se debe confundir este rs con el horizonte al arrastre usado para BAO.

## Qué mide la alerta

Sean A y B las predicciones de CAMB y CLASS, μ el vector observado y W la inversa de la covarianza. La resta de las dos formas cuadráticas da

Δχ² = (B − A)ᵀ W (B + A − 2μ).

En signed_terms se conserva el producto de cada componente de B − A por la correspondiente de W (B + A − 2μ). En la referencia se obtienen +0,00109 para R, −0,74441 para ℓA y 0 para ωb. Es una descomposición algebraica con correlaciones, sin asumir observaciones independientes.

shift_norm mide la distancia entre predicciones mediante la raíz de (B − A)ᵀ W (B − A). En referencia vale 0,11567. Una distancia pequeña puede originar un Δχ² grande si el residuo frente a los datos es grande y está alineado con el desplazamiento. Un Δχ² pequeño tampoco garantiza un buen ajuste.

## Comprobaciones fuera de la referencia

El script validate_cmb.py recalcula control_24.json al ejecutarlo desde la raíz con el entorno instalado. Contiene cuatro puntos fijos por modelo y una minimización condicional de χ² de CAMB sobre H₀ entre 50 y 90 por modelo. Todos los demás parámetros se mantienen fijos en cada minimización. Los puntos fijos buscan sensibilidad y no representan muestras posteriores.

En los 16 puntos fijos el contraste nativo supera 0,5 en 16 casos. El control compartido lo supera en 8, con un máximo de 11,3265 en geometría abierta. La distancia máxima entre predicciones en esos 16 puntos pasa de 0,18453 a 0,03499.

| Modelo | H₀ condicional | χ² CAMB | Δχ² nativo | Δχ² compartido |
| --- | ---: | ---: | ---: | ---: |
| LCDM | 67,5209 | 0,0935 | +0,01211 | −0,00004 |
| wCDM | 65,8882 | 37,0441 | +0,04353 | +0,00264 |
| oLCDM | 74,3008 | 681,5378 | +0,06400 | −0,01365 |
| CPL | 67,2238 | 1,0668 | +0,01667 | +0,00045 |

En oLCDM el χ² absoluto continúa siendo elevado pese al acuerdo local. Para CPL se usa la compresión aproximada de LCDM. Las cuatro búsquedas están condicionadas al motor CAMB y no determinan el óptimo global, la convergencia de cadenas ni la equivalencia de posteriores.

## Reproducibilidad

Los resultados fijan las versiones incluidas en el paquete. Las pruebas test_24.py verifican la identidad de la forma cuadrática, la norma con covarianza, la conservación de la alerta original y la ausencia del cálculo adicional al excluir el CMB. Se comprobó también la salida en el panel PRO y la generación del informe PDF con ambos puntos de control.

Se superaron las 21 pruebas en 124,050 s con AXON_SLOW=1 en Windows x64, reutilizando el entorno de Python 3.13 de 2.3 con las mismas dependencias.
