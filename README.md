![AXON CosmoCore](docs/brand/cosmocore.svg)

**Explore cosmic expansion and fit cosmological models on your own computer.**

[Español](README.es.md) · [Installation](docs/quickstart.md) · [Scientific scope](docs/validation.md) · [Contribute](CONTRIBUTING.md) · [MIT](LICENSE)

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

**Private 2.7 dev preview.** Where would a 12% increase in primordial power show up in the sky? In this CAMB run, the largest absolute TT difference occurs at ℓ = 523. Power at that multipole rises by **6.97%**.

![AXON Pro showing CMB temperature power and the difference from the baseline](docs/screens/tt-EN.png)

[Launcher](docs/screens/launch-EN.png) · [Primordial spectrum](docs/screens/pk-EN.png) · [TE cross-correlation](docs/screens/te-EN.png)

The screenshot compares two theoretical predictions. [Recompute the spectra](examples/check_cmb.py) without installing Pro or work through the [seminar](docs/seminar.ipynb) with the exported tables. The Planck fit is a separate investigation.

## Which AXON am I using?

**This repository** contains the public research prototype under the [MIT licence](LICENSE). The [Python package](axon/__init__.py) reports `2.0.0`. Cite the exact Git commit because older materials use different version labels.

**AXON Pro** is the next development line, 2.7 dev, targeting Windows x64 under GPL-3.0-only. Its private beta, scientific checks and pending multi-node work are described in the [validation record](docs/validation.md#pro). This documentation update ships no Pro installer or Planck chains.

## Authorship and citation

Salvador Renovell Jimenez designed AXON and directed its AI-assisted implementation. Scientific claims should be checked against the code, inputs and numerical controls. Use GitHub’s **Cite this repository** menu or [CITATION.cff](CITATION.cff), include your commit and cite the engines and data releases used in your analysis separately.
