![AXON CosmoCore](docs/brand/cosmocore.svg)

**Explora la expansión del universo y ajusta modelos cosmológicos desde tu ordenador.**

[English](README.md) · [Instalación](docs/quickstart.md#es) · [Alcance científico](docs/validation.md#es) · [Colaborar](CONTRIBUTING.md#es) · [Prototipo · MIT](LICENSE) · [Pro · GPL-3.0-only](pro/LICENSE)

> **[AXON Pro 2.7 · Código fuente para Windows](pro/README.es.md)**  
> Contrasta CAMB y CLASS, programa sesiones breves y [reproduce el ensayo de 2.000 ajustes](pro/VALIDATION.md#es). [Novedades](pro/CHANGELOG.md)

[Manual científico](docs/science.es.md) · [Seminario de 15 minutos](docs/seminar.es.ipynb) · [Datos del ejercicio](docs/cmb-demo/run.json)

AXON conecta una interfaz de escritorio en Python con CAMB, emcee y dynesty. Puedes empezar por una predicción, revisar sus supuestos y decidir después qué observaciones permitirían contrastarla. Una vez instaladas las dependencias, el ejemplo funciona sin conexión y sin descargar catálogos.

## ¿Cuánto cambia la expansión al variar la energía oscura?

Fijamos el ritmo de expansión actual y las densidades físicas de materia. Cambiamos el valor constante de la ecuación de estado de la energía oscura de **w = −1** a **w = −0,8**. Ambos modelos coinciden hoy. A un desplazamiento al rojo **z = 1**, predicen **120,67** y **127,15 km/s/Mpc**, respectivamente.

![Cambio relativo de la tasa de expansión entre z = 0 y 3. Alcanza su máximo cerca de z = 0,75 y vale un 5,37 % en z = 1](docs/expansion.svg)

[Reproducir la curva](docs/quickstart.md#experimento) · [Examinar el cálculo](examples/expansion.py)

La diferencia del **5,37 %** procede de los dos modelos elegidos. Para decidir cuál describe mejor el universo hacen falta mediciones, su covarianza y una función de verosimilitud.

## Por dónde empezar

| Objetivo | Primer paso |
| --- | --- |
| Abrir el escritorio | [Instalar AXON](docs/quickstart.md#es). Elige NORMAL o RETRO y uno de los siete idiomas. |
| Preparar una clase | Ejecuta `python -m examples.expansion` en la raíz del proyecto. Modifica un parámetro y compara las filas del CSV. |
| Ajustar observaciones | Revisa [los supuestos de supernovas y BAO](docs/validation.md#es). La implementación pública de BAO puede sustituir incertidumbres por la unidad. |
| Revisar el código | [Conexión con CAMB](axon/core/boltzmann.py) · [Configuración](axon/config.py) · [Muestreo](axon/pipeline/runner.py) |
| Reproducir o cuestionar un resultado | [Qué registrar](CONTRIBUTING.md#es) · [Abrir una incidencia](https://github.com/salvadorrenovell/axon_cosmocore/issues/new/choose) |

## AXON Pro en imágenes

**Versión de desarrollo de AXON Pro 2.7.** ¿Dónde aparece en el cielo un aumento del 12 % en la potencia primordial? En esta ejecución de CAMB, el mayor cambio absoluto de TT se produce en ℓ = 523. Allí la potencia aumenta un **6,97 %**.

![AXON Pro en español. Espectro de temperatura del fondo cósmico y diferencia respecto al modelo de referencia](docs/screens/tt-ES.png)

[Inicio](docs/screens/launch-ES.png) · [Espectro primordial](docs/screens/pk-ES.png) · [Correlación TE](docs/screens/te-ES.png)

La captura muestra dos predicciones teóricas. Puedes [recalcular los espectros](examples/check_cmb.py) sin instalar Pro o seguir el [seminario en español](docs/seminar.es.ipynb) con las tablas ya calculadas. El ajuste de Planck se estudia por separado.

## ¿Qué versión estoy usando?

**La raíz del repositorio** contiene el prototipo público de investigación bajo [licencia MIT](LICENSE). El [paquete Python](axon/__init__.py) indica `2.0.0`. Cita el commit exacto porque los materiales anteriores emplean distintas numeraciones.

**[AXON Pro](pro/README.es.md)** se encuentra en `pro/` con un entorno independiente y [licencia GPL-3.0-only](pro/LICENSE). Consulta la [instalación para Windows x64](pro/README.es.md) y el [registro de validación](docs/validation.md#pro-es).

## Autoría y cita

Salvador Renovell Jimenez diseñó AXON y dirigió su implementación asistida por IA. Las conclusiones científicas deben contrastarse con el código, los datos de entrada y los controles numéricos. Usa [CITATION.cff](CITATION.cff), añade el commit y cita por separado los motores y las versiones de los catálogos que hayas empleado.
