![AXON CosmoCore](docs/brand/cosmocore.svg)

**Explore cosmic expansion and fit cosmological models on your own computer.**

[Español](README.es.md) · [Installation](docs/quickstart.md) · [Scientific scope](docs/validation.md) · [Contribute](CONTRIBUTING.md) · [Prototype · MIT](LICENSE) · [Pro · GPL-3.0-only](pro/LICENSE)

> **[AXON Pro 2.7 · Windows source preview](pro/README.md)**  
> Compare CAMB and CLASS, plan short sessions and [reproduce the 2,000-fit coverage study](pro/VALIDATION.md). [Release notes](pro/CHANGELOG.md)

[Scientific manual](docs/science.md) · [15-minute seminar](docs/seminar.ipynb) · [Exercise inputs](docs/cmb-demo/run.json)

AXON connects a Python desktop interface to CAMB, emcee and dynesty. Start with a prediction, inspect the assumptions behind it, then decide which observations can test it. Once dependencies are installed, the example below runs locally without a network connection or an observational catalogue.

## What changes if dark energy evolves differently?

Keep today's expansion rate and the physical matter densities fixed. Change the constant dark energy equation of state from **w = −1** to **w = −0.8**. Both models agree today. At redshift **z = 1**, they predict **120.67** and **127.15 km/s/Mpc**, respectively.

![Fractional change in the expansion rate from z = 0 to 3, peaking near z = 0.75 and reaching 5.37% at z = 1](docs/expansion.svg)

[Reproduce the curve](docs/quickstart.md#experiment) · [Read the calculation](examples/expansion.py)

The **5.37%** difference is a prediction from two chosen models. Determining which one the data favour requires measurements, their covariance and a likelihood.

## Choose a starting point

| Goal | Start here |
| --- | --- |
| Open the desktop | [Windows and Python setup](docs/quickstart.md#install). Choose NORMAL or RETRO and one of seven interface languages. |
| Teach or explore | Run `python -m examples.expansion` from the repository root. Change one parameter and compare the CSV rows. |
| Work with observations | Review [supernova and BAO assumptions](docs/validation.md#public) before fitting. The public BAO implementation can substitute unit errors. |
| Inspect the implementation | [CAMB adapter](axon/core/boltzmann.py) · [parameter configuration](axon/config.py) · [sampling](axon/pipeline/runner.py) |
| Reproduce or question a result | [Reporting checklist](CONTRIBUTING.md) · [Open an issue](https://github.com/salvadorrenovell/axon_cosmocore/issues/new/choose) |

## Inside AXON Pro

**AXON Pro 2.7 development build.** Where would a 12% increase in primordial power show up in the sky? In this CAMB run, the largest absolute TT difference occurs at ℓ = 523. Power at that multipole rises by **6.97%**.

![AXON Pro showing CMB temperature power and the difference from the baseline](docs/screens/tt-EN.png)

[Launcher](docs/screens/launch-EN.png) · [Primordial spectrum](docs/screens/pk-EN.png) · [TE cross-correlation](docs/screens/te-EN.png)

The screenshot compares two theoretical predictions. [Recompute the spectra](examples/check_cmb.py) without installing Pro or work through the [seminar](docs/seminar.ipynb) with the exported tables. The Planck fit is a separate investigation.

## Which AXON am I using?

**The repository root** contains the public research prototype under the [MIT licence](LICENSE). The [Python package](axon/__init__.py) reports `2.0.0`. Cite the exact Git commit because older materials use different version labels.

**[AXON Pro](pro/README.md)** lives under `pro/` with its own environment and [GPL-3.0-only licence](pro/LICENSE). Follow the [build instructions](pro/README.md) for Windows x64. The [validation record](docs/validation.md#pro) explains the scope of the tests and open questions.

## Authorship and citation

Salvador Renovell Jimenez designed AXON and directed its AI-assisted implementation. Scientific claims should be checked against the code, inputs and numerical controls. Use GitHub’s **Cite this repository** menu or [CITATION.cff](CITATION.cff), include your commit and cite the engines and data releases used in your analysis separately.
