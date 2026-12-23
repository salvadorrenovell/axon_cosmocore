![AXON CosmoCore](docs/brand/cosmocore.svg)

**Explore cosmic expansion, compute microwave background spectra and fit cosmological models on your desktop.**

[Español](README.es.md) · [Install Pro](pro/README.md#install) · [Scientific manual](docs/science.md) · [Validation](docs/validation.md) · [Contribute](CONTRIBUTING.md)

## Choose your edition

| | AXON Pro 2.7 | AXON 2.0 |
|---|---|---|
| Best for | Comparing CAMB and CLASS, fitting observations and reviewing chains | Learning the original model and reproducing the expansion example |
| Status | Development source · Windows x64 · Python 3.13 | Research prototype · Python 3.10+ |
| Start here | [Build Pro](pro/README.md#install) · [User guide](pro/docs/guide.md) | [Set up the prototype](docs/quickstart.md#install) |
| Code and licence | [`pro/`](pro/) · [GPL-3.0-only](pro/LICENSE) | [`axon/`](axon/) · [MIT](LICENSE) |

Use a separate Python environment for each edition. Both import a package named `axon`. Pro is distributed here as source. Observational catalogues and a Windows installer are not part of this release.

## What would a feature in the primordial spectrum look like?

In this CAMB example, a **12% increase** in primordial power produces its largest absolute temperature-spectrum change at **ℓ = 523**. Power at that multipole rises by **6.97%**. The curves compare two theoretical predictions.

![AXON Pro showing CMB temperature power and the change from the reference model](docs/screens/tt-EN.png)

[Launch screen](docs/screens/launch-EN.png) · [Primordial spectrum](docs/screens/pk-EN.png) · [TE cross-correlation](docs/screens/te-EN.png)

## Reproduce a result

| Experiment | What to check | Resources |
|---|---|---|
| Expansion history | At z = 1, changing constant w from −1 to −0.8 raises H(z) by 5.37% with the other inputs fixed. | [Run the example](docs/quickstart.md#experiment) · [View the curve](docs/expansion.svg) |
| CMB spectra | Recompute TT, EE and TE and compare them with the saved tables. | [15-minute notebook](docs/seminar.ipynb) · [Verification script](examples/check_cmb.py) |
| Statistical coverage | The nominal 95% joint region contained the injected parameters in 1,899 of 2,000 synthetic fits. | [Protocol and negative control](pro/VALIDATION.md) · [Reference counts](pro/coverage-reference.json) |

**Scientific scope.** The coverage test uses synthetic distances with known covariance. Convergence of the joint Planck campaign and scaling across physical cluster nodes remain open. Review [the evidence for each edition](docs/validation.md) before interpreting a fit.

## Cite or contribute

Salvador Renovell Jimenez designed AXON and directed its AI-assisted implementation. Cite [AXON](CITATION.cff) with the edition, Git commit, solver versions and data releases. Credit the engines and observational teams separately.

[Release notes](pro/CHANGELOG.md) · [Report a discrepancy](https://github.com/salvadorrenovell/axon_cosmocore/issues/new/choose) · [Contribution guide](CONTRIBUTING.md)
