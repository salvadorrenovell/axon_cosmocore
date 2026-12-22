# Contributing to AXON CosmoCore

[Home](README.md) · [Español](#es) · [Report a problem](https://github.com/salvadorrenovell/axon_cosmocore/issues/new/choose)

Reports in English or Spanish are welcome. A reproducible discrepancy is a useful contribution even without a proposed fix.

## A useful report

1. Record the Git commit, OS, Python and relevant library versions. Specify NORMAL, RETRO or Python.
2. Share a minimal command or sequence of clicks, the expected result and the observed result. Remove personal paths and credentials.
3. For scientific results, include units, model, input release, priors, covariance choice, seed and comparison tolerance. Link to the data provider when redistribution is restricted.

## A focused change

Start from an up-to-date main branch. Keep changes to physics separate from interface edits. Add a regression test that fails before the fix. For numerical changes, record the old and new results on the same inputs and explain the precision target. For interface work, include language and window dimensions.

Run `python -m examples.expansion` as a basic background check and test the affected path independently. State which checks you ran and what remains untested. Keep environments, private data and generated chains out of the diff.

<a id="es"></a>
## Colaborar en español

[Portada](README.es.md) · [Comunicar un problema](https://github.com/salvadorrenovell/axon_cosmocore/issues/new/choose)

Aceptamos informes en español e inglés. Una discrepancia reproducible ya es una contribución útil.

1. Indica commit, sistema, versiones de Python y bibliotecas, e interfaz empleada.
2. Incluye el comando mínimo o la secuencia de clics, el resultado esperado y el observado. Elimina rutas personales y credenciales.
3. Para discrepancias científicas añade unidades, modelo, versión de los datos, distribuciones a priori, covarianza, semilla y tolerancia. Si existen restricciones de distribución, enlaza al proveedor.

Parte de main actualizado. Separa los cambios físicos de los visuales. Añade una prueba que reproduzca el fallo y compara antes y después con las mismas entradas. Justifica la precisión elegida. Para cambios gráficos indica idioma y dimensiones de ventana.

Ejecuta `python -m examples.expansion` como comprobación del fondo cosmológico y verifica por separado la parte modificada. Describe los controles realizados y los pendientes. Excluye entornos, datos privados y cadenas generadas.
