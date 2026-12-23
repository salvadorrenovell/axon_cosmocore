# AXON CosmoCore 2.7 dev · Guía de la candidata privada 28
Windows x64 · 23 de diciembre de 2026 · Salvador Renovell

## 1. Instalación

Mantén AXON-Setup.exe junto a la carpeta AXON18. Elige idioma, consulta Licencias e instala para el usuario actual. Conserva el mismo instalador para retirar esta compilación. AXON se instala en %LOCALAPPDATA%\Programs\AXON-2.7-dev. El programa tiene su propio Python. Los cálculos y las copias de seguridad requieren espacio adicional al que muestra el asistente.

Abre AXON desde Inicio. PRO y RETRO cambian la apariencia. Lite, Precision y Experimentos seleccionan el trabajo. Si la ventana es pequeña, el menú superior de Lite sustituye a la barra lateral. Ctrl+1, Ctrl+2 y Ctrl+3 cambian de espacio. Alt+1 a Alt+8 abren los apartados disponibles de Lite.

## 2. Primer cálculo reproducible

1. Elige Lite, abre la sección 02 y conserva la cosmología inicial.
2. En 08 P(k) · CAMB pulsa Restablecer y después Calcular CMB. Espera al estado Listo.
3. Alterna la referencia y el modelo con rasgo. Exporta a una carpeta nueva. Comprueba que se han escrito run.json y cmb.csv.
4. Si necesitas repetirlo, conserva la carpeta completa. La comparación es una predicción teórica. No estima el ajuste a las observaciones de Planck.

## 3. Ajuste con observaciones

Esta compilación separa las observaciones del instalador. Puedes calcular espectros y abrir resultados anteriores sin instalarlas. Para ajustar datos se necesita al menos un bloque seleccionado. Las casillas sin datos quedan desactivadas.

En **Lite → 01 Datos → Importar observaciones…**, consulta los enlaces a los archivos originales. Descarga los datos que estés autorizado a utilizar y reúne cada pareja completa en una carpeta. Conserva los nombres exactos y los bytes originales. No guardes las páginas HTML de GitHub en lugar de los ficheros. La importación funciona sin conexión si ya dispones de los archivos.

| Muestra | Archivos de la misma versión |
|---|---|
| [Pantheon agrupado](https://github.com/dscolnic/Pantheon/tree/master/Binned_data) | lcparam_DS17f.txt y sys_DS17f.txt |
| [DESI DR1](https://github.com/CobayaSampler/bao_data) | desi_2024_gaussian_bao_ALL_GCcomb_mean.txt y desi_2024_gaussian_bao_ALL_GCcomb_cov.txt |
| [Pantheon+](https://github.com/PantheonPlusSH0ES/DataRelease/tree/main/Pantheon%2B_Data/4_DISTANCES_AND_COVAR) | Pantheon+SH0ES.dat y Pantheon+SH0ES_STAT+SYS.cov |

Pulsa Aceptar y selecciona la carpeta. AXON comprueba los seis nombres conocidos que encuentre y sus huellas, y rechaza las parejas incompletas. Las copias verificadas quedan en %USERPROFILE%\AXON\observations. Para usar Pantheon+ selecciona explícitamente su variante en la lista de supernovas. El botón de restablecimiento vuelve a los bloques agrupados disponibles. Un CSV propio se carga desde el botón de su tipo.

En 01 Datos, elige una muestra de supernovas. Pantheon agrupado, Pantheon+ y Pantheon+ con calibradores son alternativas. No combines las dos selecciones de Pantheon+ como si fueran independientes. El bloque DESI DR1 usa su propia covarianza. El CSV genérico con errores diagonales no sustituye a la matriz completa.

En 02 Cosmología revisa el modelo, los parámetros libres y los límites. En 03 Análisis, si el equipo tiene poca memoria, selecciona Ahorro. Comprueba el coste estimado antes de iniciar. Los valores iniciales de pasos y descarte son una configuración de partida. En 04 Resultados revisa los avisos antes de interpretar intervalos.

Las ejecuciones Lite se guardan bajo %USERPROFILE%\AXON\runs. Para comparar, abre Experimentos, elige la carpeta de trabajos y selecciona hasta seis filas con un parámetro común. Si cambian datos o métodos, una diferencia de mediana no puede atribuirse directamente al modelo. Para diagnosticar réplicas usa diseños iguales y semillas distintas.

## 4. Precision

Para los diseños de Precision incluidos, importa primero Pantheon+ y DESI DR1 desde Lite. Después selecciona Carpeta de datos y elige el directorio que contiene science.json, controls y los productos externos referenciados. Si faltan archivos, conserva el aviso y revisa las rutas. No renombres carpetas o archivos para simular una validación correcta.

El control rápido de H₀ comprueba el funcionamiento. Para inferencia, elige Ajuste conjunto, revisa los límites, la semilla, los pasos y el espacio disponible. Al pausar, espera a la confirmación de guardado del bloque. Conserva la cadena junto a run.json. Los trabajos se ubican en %USERPROFILE%\AXON\precision. Una interrupción anterior al primer bloque confirmado puede no ser recuperable.

**Pausa tras** limita cada sesión de Precision. El valor inicial es 15 minutos. Elige 0 para desactivarlo. Al vencer el plazo, el escritorio solicita la pausa y espera a que se guarde el bloque en curso. El tiempo real puede superar el indicado. Mantén abierto AXON hasta recibir la confirmación. La opción no se aplica a Lite ni a las colas externas.

Para continuar, selecciona el trabajo guardado y pulsa **Reanudar**. Se vuelven a verificar la cadena y el estado de cálculo. La continuación se escribe en otra carpeta. La previsión del tiempo restante usa los intervalos entre guardados y aparece tras tres bloques observados. No incluye el resumen final. Un 100 % de progreso indica que se han completado los pasos programados. Revisa los diagnósticos antes de interpretar el ajuste.

## 5. Diagnóstico de incidencias

| Síntoma | Acción |
|---|---|
| El asistente no encuentra AXON18 | Restaura la estructura del paquete de la misma compilación. |
| Destino existente | Conserva los resultados y usa el instalador de la versión anterior para retirarla. |
| Archivo de datos inválido | Revisa la procedencia y la versión exacta. La aplicación comprueba el contenido antes de utilizarlo. |
| Precision solicita datos | Instala por separado los productos de Planck. La carpeta de Lite no los contiene. |
| Experimentos vacío | Abre la carpeta que contiene los trabajos y actualiza la lista. |
| Sin tiempo calibrado | La máquina carece de una medición local aplicable. La estimación no representa una duración garantizada. |

## 6. Uso y límites

El código propio usa GPL-3.0-only. Las licencias de motores y observaciones se revisan por separado. Antes de publicar resultados de CAMB consulta LICENCE.txt de la versión 1.6.5 y sus condiciones sobre arXiv, comunicación de errores y conservación de avisos. Revisa las [atribuciones de DESI](https://data.desi.lbl.gov/doc/acknowledgments/). Esta compilación privada no acredita la redistribución pública de todos los archivos ni la convergencia de cadenas largas de Planck.