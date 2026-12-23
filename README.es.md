![AXON CosmoCore](docs/brand/cosmocore.svg)

**Explora la expansión del universo, calcula espectros del fondo cósmico de microondas y ajusta modelos cosmológicos desde tu ordenador.**

[English](README.md) · [Instalar Pro](pro/README.es.md#instalar) · [Manual científico](docs/science.es.md) · [Validación](docs/validation.md#es) · [Colaborar](CONTRIBUTING.md#es)

## Elige tu edición

| | AXON Pro 2.7 | AXON 2.0 |
|---|---|---|
| Para qué sirve | Contrastar CAMB y CLASS, ajustar observaciones y revisar cadenas | Estudiar el modelo original y reproducir el ejemplo de expansión |
| Estado | Código en desarrollo · Windows x64 · Python 3.13 | Prototipo de investigación · Python 3.10 o posterior |
| Primeros pasos | [Compilar Pro](pro/README.es.md#instalar) · [Guía de uso](pro/docs/guide.es.md) | [Instalar el prototipo](docs/quickstart.md#es) |
| Código y licencia | [`pro/`](pro/) · [GPL-3.0-only](pro/LICENSE) | [`axon/`](axon/) · [MIT](LICENSE) |

Usa un entorno de Python distinto para cada edición. Ambas importan un paquete llamado `axon`. Pro se distribuye aquí como código fuente. Los catálogos se importan aparte y el instalador de Windows sigue siendo privado.

## ¿Cómo se vería un cambio en el espectro primordial?

En este ejemplo de CAMB aumentamos un **12 %** la potencia primordial. El mayor cambio absoluto del espectro de temperatura aparece en **ℓ = 523**. En ese multipolo, la potencia sube un **6,97 %**. Las curvas comparan dos predicciones teóricas.

![AXON Pro muestra el espectro de temperatura del fondo cósmico y la diferencia respecto al modelo de referencia](docs/screens/tt-ES.png)

[Inicio](docs/screens/launch-ES.png) · [Espectro primordial](docs/screens/pk-ES.png) · [Correlación TE](docs/screens/te-ES.png)

## Reproduce un resultado

| Experimento | Qué puedes comprobar | Recursos |
|---|---|---|
| Historia de la expansión | En z = 1, cambiar w de −1 a −0,8 aumenta H(z) un 5,37 % con las demás entradas fijas. | [Ejecutar el ejemplo](docs/quickstart.md#experimento) · [Ver la curva](docs/expansion.svg) |
| Fondo cósmico | Recalcula TT, EE y TE y compara los resultados con las tablas guardadas. | [Seminario de 15 minutos](docs/seminar.es.ipynb) · [Verificar los espectros](examples/check_cmb.py) |
| Cobertura estadística | La región conjunta nominal del 95 % incluyó los parámetros inyectados en 1.899 de 2.000 ajustes sintéticos. | [Protocolo y control negativo](pro/VALIDATION.md#es) · [Resultados](pro/coverage-reference.json) |

**Alcance científico.** El ensayo de cobertura utiliza distancias simuladas con covarianza conocida. Siguen pendientes la convergencia de la campaña conjunta de Planck y las pruebas de rendimiento en varios nodos físicos. Consulta [las comprobaciones de cada edición](docs/validation.md#es) antes de interpretar un ajuste.

## Citar y colaborar

Salvador Renovell Jimenez diseñó AXON y dirigió su implementación asistida por IA. Al [citar AXON](CITATION.cff), indica la edición, el commit y las versiones de los motores y los datos. Cita también a los equipos que desarrollaron los motores y publicaron las observaciones.

[Novedades](pro/CHANGELOG.md) · [Comunicar una discrepancia](https://github.com/salvadorrenovell/axon_cosmocore/issues/new/choose) · [Guía de colaboración](CONTRIBUTING.md#es)
