# AXON CosmoCore · Scientific manual

[Home](../README.md) · [Español](science.es.md) · [Seminar notebook](seminar.ipynb) · [Validation record](validation.md)

**What can we infer from two curves?** This guide follows a model change from its input parameters to a measurable prediction. The first exercise uses the public prototype. The second uses exported calculations from AXON Pro 2.7 dev. Both calculations can be checked without installing Pro.

## 1. Change the expansion history

After [installation](quickstart.md), run `python -m examples.expansion` at the repository root. The [script](../examples/expansion.py) compares two flat models with constant dark energy equation of state. Both have H₀ = 67.4 km s⁻¹ Mpc⁻¹, physical baryon density 0.0224 and physical cold dark matter density 0.120. Here physical density means Ωᵢh², with h = H₀ / (100 km s⁻¹ Mpc⁻¹).

Changing w from −1 to −0.8 changes the dark energy density evolution through the factor (1 + z)³⁽¹⁺ʷ⁾. At z = 0 this factor is one in either model. By z = 1, H rises from 120.670333 to 127.146425 km s⁻¹ Mpc⁻¹. Dividing the difference by the baseline yields 5.366764%.

![Relative expansion difference](expansion.svg)

**Classroom check.** Find the largest relative change among the 121 rows. It occurs at z = 0.75 on this grid. Halve the step size to investigate how well the grid locates the maximum. Keep the physical densities fixed.

## 2. Modify the primordial spectrum

The second experiment keeps the background fixed and changes the primordial curvature power. It has its own [parameter record](cmb-demo/run.json). Avoid transferring the first experiment’s matter-density convention into this one. Here Ωₘ = 0.315 includes massive neutrinos, and CAMB supplies their physical density when computing the cold dark matter contribution.

$$
\mathcal P_\mathcal R(k)=A_s\left(\frac{k}{k_*}\right)^{n_s-1}
\left[1+A\exp\left(-\frac{\ln^2(k/k_0)}{2\sigma^2}\right)\right].
$$

The pivot k★ defines the reference amplitude Aₛ. The feature centre k₀ = 0.04 Mpc⁻¹ is a separate scale. A = 0.12 is the fractional enhancement at that centre. The width σ = 0.16 is measured in natural log wavenumber. Setting A = 0 removes the feature and makes its centre and width unidentifiable.

![The reference and modified primordial power spectra in AXON Pro](screens/pk-EN.png)

The [primordial table](cmb-demo/primordial.csv) contains 1,601 samples. Its nearest peak is at k ≈ 0.040101 Mpc⁻¹ with an enhancement of 11.9985%. Sampling explains why the table falls just short of 12%. The maximum absolute discrepancy between the exported fractional change and the analytic feature evaluated at the same points is 1.83 × 10⁻¹⁰.

## 3. Read the microwave background spectra

CAMB projects a range of wavenumbers onto each angular multipole ℓ. TT describes temperature power, EE describes E-mode polarization power and TE describes their cross-correlation. The exported scalar spectra include gravitational lensing and use µK².

$$
D_\ell^{XY}=\frac{\ell(\ell+1)}{2\pi} C_\ell^{XY},\qquad
\Delta D_\ell=D_{\ell,\mathrm{feature}}-D_{\ell,\mathrm{base}}.
$$

![TT prediction and difference from the baseline](screens/tt-EN.png)

Read the lower panel first. For each channel, locate the maximum of |ΔDℓ| over 2 ≤ ℓ ≤ 2000, then recover its sign. The [CMB table](cmb-demo/cmb.csv) has one row per multipole and six spectrum columns.

| Channel | ℓ at largest absolute change | Signed change (µK²) |
| --- | ---: | ---: |
| TT | 523 | +179.45292 |
| EE | 644 | +1.61311 |
| TE | 477 | −5.67688 |

TT changes by 6.970% at ℓ = 523. This is a relative change in angular power at that multipole. It gives no estimate of the mean CMB temperature or the statistical significance of the feature.

![TE cross-spectrum with positive and negative lobes](screens/te-EN.png)

TE crosses zero between ℓ = 52 and 53, and again between 211 and 212. Ratios near zero can be arbitrarily large. Use signed differences in µK² there.

## 4. Audit the result

- **Without CAMB**, open the [seminar](seminar.ipynb). The saved output is readable directly. Running its four code cells in order uses the Python standard library to verify the three file hashes, evaluate the feature and recover the peaks. Keep [plot.png](cmb-demo/plot.png) beside the CSV files. Line-ending conversions can change their hashes.
- **With CAMB 1.6.5 and NumPy**, run `python examples/check_cmb.py` from the repository root. The [standalone script](../examples/check_cmb.py) recomputes both spectra using 16,385 primordial grid points for the feature, compared with 8,193 in the desktop run. The two grids span 10⁻⁹ to 10³ Mpc⁻¹. The display table samples a narrower range.
- **With [AXON Pro](../pro/README.md)**, choose Lite, restore the default cosmology in section 02 and open 08 P(k) · CAMB. Set 12%, 0.04 Mpc⁻¹ and 0.16. Compute the CMB, select TE, export into a new directory and compare the manifest before comparing numbers.

The standalone check uses an absolute tolerance of 10⁻⁶ µK² plus 10⁻⁶ times each absolute reference value. In the Windows check the baseline matched exactly. The largest feature discrepancy was 6.90 × 10⁻⁸ µK² in TT. Both calculations use CAMB. This checks grid sensitivity and the export path. An independent solver comparison would be a different test.

## 5. Decide when a fit is meaningful

For a Gaussian data vector d with fixed covariance C and model prediction m, a useful starting point is

$$
\chi^2(\theta)=[d-m(\theta)]^\mathsf{T}C^{-1}[d-m(\theta)].
$$

Match the measurement definition, units, row order and selection cuts before evaluating residuals. Use a linear solve with C. Model-dependent covariance needs its normalization term. For Planck, use the product-specific likelihoods. The two theoretical spectra above supply neither measured residuals nor a detection probability.

The [public implementation notes](validation.md#public) describe the supernova offset and BAO error fallback. Check both before using survey data. In Pro, choose one supernova sample, keep its covariance paired with it and avoid counting the same objects twice. Verify the DESI release separately.

### The separate Planck run

The joint flat ΛCDM exercise fits H₀, Ωₘ, Ωᵦh², nₛ, Aₛ, τ and the calibration parameter A_planck. The latter has a Gaussian prior centred at 1 with standard deviation 0.0025, restricted to [0.98, 1.02]. The run combines Plik Lite TTTEEE, Commander TT, SimAll EE, Pantheon+ without calibrators and DESI DR1. **The primordial feature is absent from this fit.**

Four ensembles of 16 walkers target 5,000 steps each. Discarding 1,000 steps per ensemble would leave 256,000 correlated walker positions. Compare traces and representative intervals across ensembles, check autocorrelation times and effective sample sizes, and test sensitivity to the common initial centre. Walkers within one ensemble interact. Treating them as independent chains can mislead convergence checks.

## 6. Report a result others can audit

Record the Git commit, solver versions, model, units, fixed and sampled parameters, priors, input hashes, selection cuts, covariance, seeds, discarded steps and unresolved diagnostics. State whether the result is a prediction, a numerical cross-check or an observational fit. Cite [AXON](../CITATION.cff), each solver and the precise survey releases used.

## Further reading

- [Seljak & Zaldarriaga (1996) · A Line of Sight Approach to Cosmic Microwave Background Anisotropies](https://arxiv.org/abs/astro-ph/9603033)
- [CAMB · Calculation results](https://camb.readthedocs.io/en/latest/results.html)
- [Planck Collaboration · Planck 2018 results VI](https://arxiv.org/abs/1807.06209)
- [emcee · Autocorrelation analysis and convergence](https://emcee.readthedocs.io/en/stable/tutorials/autocorr/)
