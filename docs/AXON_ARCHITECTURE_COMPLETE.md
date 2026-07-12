# COMPLETE ARCHITECTURE OF AXON COSMOCORE v1.0.0
## Empirical line-by-line analysis of the codebase

---

## 1. Executive Summary
Axon Cosmocore is a Python framework for Bayesian inference in cosmology, with three main interfaces:
- **Professional PyQt6 GUI** (with dark theme, multi-language support)
- **Retro GUI** (Pip-Boy/Fallout theme)
- **Programmatic API** (for use in notebooks/scripts)
- **Streamlit interface** (basic web UI)

Core features:
- Analytical cosmology calculator (distances, Hubble, etc.)
- CAMB integration (Boltzmann solver)
- MCMC samplers (emcee - affine invariant) and Nested (dynesty)
- Predefined astrophysical likelihoods (SNIa Pantheon+, BAO SDSS/DESI, local H0, compressed CMB, fσ₈ growth rate)
- LRU cache for optimization
- Publication-quality visualizations
- Synthetic data generator (mocks) for unit tests

---

## 2. Directory Structure
```
axon_cosmocore_v1.0.0/
├── axon/                       # Main package
│   ├── core/                   # Physical and mathematical engine
│   ├── likelihoods/            # Astrophysical likelihoods
│   ├── samplers/               # MCMC/Nested samplers
│   ├── pipeline/               # Main orchestrator (Runner)
│   ├── data/                   # Data loading and mocks
│   ├── utils/                  # Utilities and tools
│   ├── stats/                  # Diagnostics and statistics
│   ├── analysis/               # Posterior analysis
│   ├── plots/                  # Visualizations
│   ├── models/                 # Cosmological model registry
│   ├── gui/                    # Graphical interfaces (PyQt6)
│   ├── io/                     # Input/output and documentation generation
│   ├── export/                 # Other export functionality
│   ├── __init__.py             # Public API
│   ├── config.py               # Immutable configuration (dataclasses)
│   ├── config_presets.py       # Predefined presets for common use cases
│   ├── priors.py               # Global priors (legacy)
│   └── i18n.py                 # Internationalization (7 languages)
├── data/                       # Observational data and templates
├── requirements.txt            # Dependencies
├── README.md                   # High-level documentation
├── app.py                      # Streamlit application
└── run_gui.py                  # PyQt6 GUI entry point
```

---

## 3. Public API (axon/__init__.py)
The public API exports the following objects and functions:
```python
from axon.config import AxonConfig, SamplerConfig, PhysicsConfig
from axon.priors import PRIORS_FLAT, log_prior
from axon.core.cosmology import CosmologyEngine
from axon.core.cache import LRUCache

# Only if dependencies are available:
from axon.pipeline.runner import AxonRunner
```

---

## 4. Configuration (axon/config.py)
### 4.1 Immutable Dataclasses
All configuration is represented with immutable dataclasses to ensure reproducibility:
1. `SamplerConfig`: Sampler parameters
   - `n_walkers: int = 64` (emcee)
   - `n_steps: int = 3000`
   - `n_burn: int = 500`
   - `n_thin: int = 1`
   - `moves: str = "stretch"` ("stretch" or "de" - differential evolution)
   - `n_live: int = 400` (dynesty nested sampling)
   - `dlogz_target: float = 0.01`
   - `dynesty_method: str = "rwalk"`
   - `dynesty_bound: str = "multi"`
   - `n_threads: int = 4`
   - `use_mpi: bool = False`
2. `PhysicsConfig`: Physical parameters (currently placeholder)
3. `AxonConfig`: Global configuration for a run
   - `model: str` (cosmological model name)
   - `sampler_type: str` ("emcee" or "dynesty")
   - `datasets: List[str]` (list of likelihoods to use)
   - `sampler: SamplerConfig`
   - `physics: PhysicsConfig`
   - `output_dir: str = "outputs"`
   - `data_dir: str = "data"`
   - `random_seed: int = 42`

### 4.2 Predefined Presets (axon/config_presets.py)
Catalog `PRESET_CATALOG` with common use cases:
- `LCDM_quick`: ΛCDM with 500 steps, for setup verification
- `LCDM_full`: ΛCDM with 5000 steps, production
- `wCDM_production`: wCDM (constant w) with 6000 steps
- `CPL_production`: CPL (w0+wa) with 8000 steps
- `CPL_nested`: CPL with nested sampling for evidence
- `EDE_exploration`: Early Dark Energy with 10000 steps
- `model_comparison`: Nested to compare ΛCDM/wCDM/CPL
- `user_snia_only`: Only user SNIa data
- `user_bao_only`: Only user BAO data
- `user_combined`: User SNIa + BAO data

Main function: `get_preset(name, output_dir=None, data_dir=None, seed=42, n_threads=None)`

---

## 5. Physical and Mathematical Engine (axon/core/)
### 5.1 Physical Constants (constants.py)
CODATA 2018 constants and unit conversions:
- `C_LIGHT: float = 299792.458` (km/s)
- `GRAVITY: float = 6.67430e-11` (m³/kg/s²)
- `MPC_TO_KM: float = 3.08567758128e19`
- `YEAR_TO_SEC: float = 3.15576e7`

### 5.2 Analytical Cosmology (cosmology.py)
#### `CosmologyEngine` Class
Main engine for analytical cosmological calculations (without CAMB).
```python
def __init__(self, params: dict, model: str = "LCDM"):
    # Typical parameters:
    # - H0: Hubble constant (km/s/Mpc)
    # - Om: Matter density (Omega_m)
    # - Obh2: Baryon density (if needed)
    # - Och2: Cold dark matter density (if needed)
    # - Ok: Curvature (Omega_k, default 0)
    # - w0, wa: Dark energy parameters (CPL)

def E_z(self, z: float) -> float:
    # Normalized Hubble function: E(z) = H(z)/H0
    # For CPL: E²(z) = Om(1+z)^3 + Or(1+z)^4 + Ok(1+z)^2 + Ode*f_de(z)
    # f_de(z) = (1+z)^(3(1+w0+wa)) * exp(-3wa z/(1+z))

def hubble_parameter(self, z: float) -> float:
    # H(z) = H0 * E(z) (km/s/Mpc)

def comoving_distance(self, z: float) -> float:
    # χ(z) = c ∫₀^z dz'/H(z') (Mpc)
    # Numerical integration with scipy.integrate.quad

def luminosity_distance(self, z: float) -> float:
    # d_L(z) = (1+z) * d_A(z) / (1 - Ok) ?
    # (detailed implementation with cases for Ok = 0, >0, <0)

def angular_diameter_distance(self, z: float) -> float:
    # d_A(z) = d_C(z) / (1+z)

def sound_horizon_approx(self, z: float = 1090.0) -> float:
    # Analytical approximation of sound horizon r_s(z*) (Mpc)
    # Calibrated against CAMB for ΛCDM

def distance_modulus(self, z: float) -> float:
    # μ(z) = 5 log10(d_L(z)/10 pc) = 5 log10(d_L(z)/1 Mpc) + 25
```

### 5.3 Dark Energy Models (dark_energy.py)
Class hierarchy for different parametrizations:
- **Abstract class**: `DarkEnergyBase`
  - Abstract method: `w_z(z: float) -> float`
  - Abstract method: `f_de(z: float) -> float`
- **Concrete implementations**:
  - `LCDM`: w(z) = -1 constant
  - `WCDMModel`: w(z) = w₀ constant
  - `CPLModel`: w(z) = w₀ + w_a * z/(1+z) (Chevallier-Polarski-Linder)
  - `W0WaCDM`: Alias of CPLModel
  - `EDEModel`: Early Dark Energy (placeholder for complex implementation)

### 5.4 Boltzmann Solver (boltzmann.py)
CAMB wrapper (Code for Anisotropies in the Microwave Background):
```python
class BoltzmannCode:
    def __init__(self, model: str = "LCDM"):
        # Initialize CAMB solver

    def set_params(self, params: dict) -> None:
        # Set cosmological parameters and update internal state

    def compute_CMB_Cl(self) -> dict:
        # Compute CMB power spectra (TT, TE, EE, BB)

    def sound_horizon_CAMB(self) -> float:
        # Compute r_s(z*) using CAMB (maximum precision)

    def get_transfer_functions(self) -> np.ndarray:
        # Get transfer functions for matter, etc.
```

### 5.5 LRU Cache (cache.py)
Optimization to avoid recalculating distances and other cosmological values repeatedly during MCMC:
```python
class LRUCache:
    def __init__(self, max_size: int = 1024):
        # Cache dictionary with LRU policy

    def get(self, key: tuple) -> Optional[float]:
        # Get value from cache if it exists

    def put(self, key: tuple, value: float) -> None:
        # Store value in cache, evict LRU if necessary
```

### 5.6 Priors (core/priors.py)
Parametric prior management (individual classes + PriorManager):
- `Prior`: Abstract base class
- `UniformPrior`: Uniform prior in interval [low, high]
- `GaussianPrior`: Normal prior N(mu, sigma)
- `PriorManager`: Container for multiple priors
  - `add_uniform(name, low, high)`
  - `add_gaussian(name, mu, sigma)`
  - `log_prior(params_dict) -> float`: Sum of individual log-priors
  - `get_initial_guess(n_samples) -> dict`: Generate initial samples for MCMC

---

## 6. Astrophysical Likelihoods (axon/likelihoods/)
### 6.1 Base Class (base.py)
Abstract class for all likelihoods:
```python
class LikelihoodBase:
    def __init__(self):
        self.name: str
        self.data_loaded: bool = False

    def set_data(self, data_df: pd.DataFrame) -> None:
        # Load observational data

    def loglike(self, boltzmann: BoltzmannCode, params: dict) -> float:
        # Calculate log(likelihood) (abstract method)
```

### 6.2 SNIa Pantheon+ (snia.py)
```python
class PantheonLikelihood(LikelihoodBase):
    def __init__(self):
        self.name = "Pantheon+ SNIa"

    def set_data(self, data_df: pd.DataFrame) -> None:
        # Load data with columns: z (redshift), mu (distance modulus), dmu (error)

    def loglike(self, boltzmann: BoltzmannCode, params: dict) -> float:
        # Gaussian likelihood with analytical marginalization of M_B (absolute magnitude)
        # Chi2 = Σ [(μ_obs - μ_th(z) - M_B)² / dμ²]
        # Analytically marginalizes M_B to reduce sampler dimensionality
```

### 6.3 BAO (bao.py)
```python
class BAOLikelihood(LikelihoodBase):
    def __init__(self):
        self.name = "BAO SDSS/DESI"

    def set_data(self, data_df: pd.DataFrame) -> None:
        # Load data with columns: z, DV_rd (D_V(z)/r_s), error

    def loglike(self, boltzmann: BoltzmannCode, params: dict) -> float:
        # Calculate D_V(z) = [d_C(z)² * c*z/H(z)]^(1/3)
        # Uses r_s from boltzmann or analytical approximation
        # Gaussian likelihood
```

### 6.4 Local H0 (h0.py)
```python
class H0Likelihood(LikelihoodBase):
    def __init__(self, measurement: str = "SH0ES"):
        # H0_MEASUREMENTS dictionary with predefined local measurements:
        # - "SH0ES": H0 = 73.04 ± 1.04 km/s/Mpc (Riess et al. 2022)
        # - "H0LiCOW": Gravitational lenses
        # - "MIRAS": Infrared supernovae
        # - "CCHP": Cepheid calibration

    def loglike(self, boltzmann: BoltzmannCode, params: dict) -> float:
        # Simple Gaussian likelihood for H0 parameter
```

### 6.5 Compressed CMB (cmb_dist.py)
```python
class CMBDistancePriorLikelihood(LikelihoodBase):
    def __init__(self, mode: str = "3param"):
        # Modes:
        # - "3param": Ωm, Ωb h², H0 (with Planck 2018 covariance)
        # - "6param": + w0, wa, Ok
        # - "full": Uses CAMB and full likelihood (slow)

    def loglike(self, boltzmann: BoltzmannCode, params: dict) -> float:
        # For 3param mode: Gaussian likelihood on angular distance d_A(z*)
        # and Ωm
```

### 6.6 Growth Rate fσ₈ (growth.py)
```python
class GrowthRateLikelihood(LikelihoodBase):
    def __init__(self):
        self.name = "Growth Rate fσ₈"

    def set_data(self, data_df: pd.DataFrame) -> None:
        # Load data with z, fsigma8_obs, fsigma8_err

    def loglike(self, boltzmann: BoltzmannCode, params: dict) -> float:
        # Gaussian likelihood for structure growth
```

### 6.7 Combined Likelihood (combined.py)
Registry and combination of multiple likelihoods:
```python
LIKELIHOOD_REGISTRY: Dict[str, LikelihoodBase] = {
    "snia": PantheonLikelihood(),
    "bao": BAOLikelihood(),
    "h0": H0Likelihood(),
    "cmb_dist": CMBDistancePriorLikelihood(),
    "growth": GrowthRateLikelihood(),
}

class CombinedLikelihood:
    def __init__(self, likelihood_names: List[str]):
        # Create list of likelihoods from registry

    def loglike(self, boltzmann: BoltzmannCode, params: dict) -> float:
        # Sum loglike of all individual likelihoods
```

---

## 7. Samplers (axon/samplers/)
### 7.1 MCMC with emcee (emcee_sampler.py)
```python
class EmceeSampler:
    def __init__(self, config: AxonConfig, log_posterior_fn: Callable, param_names: List[str]):
        self.config = config
        self.log_posterior_fn = log_posterior_fn
        self.param_names = param_names
        self.ndim = len(param_names)

    def run(self, initial_state: Optional[np.ndarray] = None, progress_callback: Optional[Callable] = None) -> Tuple[np.ndarray, np.ndarray]:
        # Initialize emcee's EnsembleSampler
        # - nwalkers: config.sampler.n_walkers
        # - moves: StretchMove or DESnookerMove (depending on config)
        # - backend: HDF5 for checkpointing

        # Run sampler with n_steps steps
        # Discard n_burn steps as burn-in
        # Apply thinning: n_thin

        # Returns (flat_samples, log_prob)
```

### 7.2 Nested Sampling with dynesty (dynesty_sampler.py)
```python
class DynestySampler:
    def __init__(self, config: AxonConfig, log_like_fn: Callable, prior_transform_fn: Callable, param_names: List[str]):
        self.config = config
        self.log_like_fn = log_like_fn
        self.prior_transform_fn = prior_transform_fn
        self.param_names = param_names

    def run(self) -> Tuple[np.ndarray, np.ndarray, float]:
        # Initialize NestedSampler (or DynamicNestedSampler)
        # - nlive: config.sampler.n_live
        # - bound: "multi"
        # - sample: "rwalk"

        # Run until dlogz_target is reached

        # Resample results with weights to get flat posterior
        # Returns (flat_samples, log_z)
```

---

## 8. Main Orchestrator (axon/pipeline/runner.py)
**`AxonRunner` Class**: Connects all modules in a reproducible pipeline.
```python
class AxonRunner:
    def __init__(self, config: AxonConfig):
        self.cfg = config
        self.logger = _setup_logger(config.output_dir, config.model)
        self.boltzmann = BoltzmannCode(config.model)
        self.prior_manager = PriorManager()
        self.likelihoods = []

        # Setup default priors
        self._setup_default_priors()

    def _setup_default_priors(self) -> None:
        # Define standard priors based on model:
        # - H0 ~ Uniform(50, 90)
        # - Om ~ Uniform(0.1, 0.5)
        # - If wCDM: w0 ~ Uniform(-2.0, 0.0)
        # - If CPL: + wa ~ Uniform(-2.0, 2.0)

    def load_data(self) -> None:
        # Load observational data from CSV in self.cfg.data_dir
        # Normalize column names
        # Add likelihoods to self.likelihoods

    def log_posterior(self, theta: np.ndarray, param_names: List[str]) -> float:
        # Calculate ln P(theta|D) = ln Prior(theta) + ln L(D|theta)
        # 1. Convert theta (array) to params dict
        # 2. Evaluate log_prior
        # 3. Update boltzmann with params
        # 4. Sum loglike of all likelihoods

    def run(self, progress_callback: Optional[Callable] = None) -> Tuple[np.ndarray, List[str]]:
        # Select sampler based on self.cfg.sampler_type ("emcee" or "dynesty")
        # Run the sampler
        # Returns (flat_samples, param_names)

    def ptform(self, u: np.ndarray) -> np.ndarray:
        # Prior transform for dynesty: u ~ Uniform(0,1)^ndim → physical params
        # For each dimension, map u[i] to prior:
        # - Uniform: low + u[i]*(high - low)
        # - Gaussian: norm.ppf(u[i], mu, sigma)

    def loglike_dynesty(self, theta: np.ndarray) -> float:
        # Separate log-likelihood for dynesty (separated from prior)
```

---

## 9. Data (axon/data/)
### 9.1 Loading and Normalization (loader.py)
```python
def normalize_snia_data(df: pd.DataFrame, column_mapping: Dict[str, str]) -> pd.DataFrame:
    # Rename columns according to mapping
    # Verify required columns exist: "zHD", "MU_SH0ES", "MU_ERR"
    # Convert to numeric, drop NaNs
    # Filter z > 0.01
    # Returns normalized DataFrame

def normalize_bao_data(df: pd.DataFrame, column_mapping: Dict[str, str]) -> pd.DataFrame:
    # Similar for BAO: "z", "DV_rd", "DV_rd_err"
```

### 9.2 Synthetic Data Generator (mock_generator.py)
```python
# Reference fiducial parameters
FIDUCIAL_LCDM = {
    "H0": 67.66, "Om": 0.3111, "Obh2": 0.02242, "Och2": 0.11933,
    "Ok": 0.0, "w0": -1.0, "wa": 0.0, "sigma8": 0.8102, "rd": 147.09,
}

class MockCosmology:
    # Simple cosmology without cache for mock generation
    def __init__(self, params: dict): ...
    def E_z(self, z: float) -> float: ...
    def comoving_distance(self, z: float) -> float: ...
    def luminosity_distance(self, z: float) -> float: ...
    def mu(self, z: float) -> float: ...
    def D_V(self, z: float) -> float: ...

class MockSNIaGenerator:
    def __init__(self, params: dict = None, n_sne: int = 1701, sigma_mu: float = 0.12, seed: int = 42):
        # n_sne: catalog size (1701 like Pantheon+)
        # sigma_mu: typical photometric error

    def generate(self, output_dir: Optional[str] = None, M_B_true: float = -19.30) -> Dict[str, np.ndarray]:
        # Generate redshifts from Pantheon+ distribution
        # Calculate μ_th(z)
        # Add Gaussian noise N(0, sigma_mu²) + systematic
        # Returns dict with z, mu_obs, mu_err, mu_th, cov_matrix, etc.
        # (Optionally saves CSV)

class MockBAOGenerator:
    def __init__(self, params: dict = None, seed: int = 42):
        # Survey specifications (z, fractional sigma)

    def generate(self, output_dir: Optional[str] = None) -> Dict[str, np.ndarray]:
        # Generate D_V/r_d for each survey point
        # Add Gaussian noise
        # Returns dict with z, DV_rd_obs, DV_rd_err, etc.

def generate_all_mocks(params: dict = None, output_dir: str = "data/mock", seed: int = 42) -> Dict[str, dict]:
    # Generate SNIa and BAO mocks together in one command
```

---

## 10. Utilities (axon/utils/param_tools.py)
```python
# Parameter conversions
def Om_to_Omh2(Om: float, H0: float) -> float: ...
def Omh2_to_Om(Omh2: float, H0: float) -> float: ...
def sigma8_to_S8(sigma8: float, Om: float) -> float: ...
def S8_to_sigma8(S8: float, Om: float) -> float: ...

# Deceleration parameter and universe age
def age_universe_Gyr(H0: float, Om: float, Ok: float = 0.0, w0: float = -1.0, wa: float = 0.0) -> float: ...
def deceleration_parameter(Om: float, Ok: float = 0.0, w0: float = -1.0, wa: float = 0.0) -> float: ...

# Derived parameters from MCMC samples
def compute_derived_params(
    flat_samples: np.ndarray, param_names: List[str], derived_funcs: Optional[Dict[str, Callable]] = None
) -> Dict[str, np.ndarray]:
    # Calculates h, Ode, Omh2, S8, q0, w_pivot, t0_Gyr for each sample
    # Returns dict with derived parameter arrays

# DIC information criterion
def dic(log_like_fn: Callable, flat_samples: np.ndarray, param_names: List[str], log_like_values: Optional[np.ndarray] = None) -> Dict[str, float]: ...

# Fisher information matrix
def fisher_matrix(log_posterior_fn: Callable, theta_fid: np.ndarray, param_names: List[str], step_size: float = 1e-3) -> Dict[str, np.ndarray]: ...
```

---

## 11. Statistics and Diagnostics (axon/stats/)
### 11.1 MCMC Convergence Diagnostics (diagnostics.py)
```python
# Classic Gelman-Rubin (requires ≥2 chains)
def gelman_rubin(chains: np.ndarray) -> np.ndarray:
    # chains: shape (n_chains, n_steps, n_params)
    # R̂ ≈ 1 → convergence; R̂ > 1.1 → no convergence

# Robust R̂ (Vehtari et al. 2021)
def split_r_hat(chains: np.ndarray) -> np.ndarray:
    # Split each chain in two → 2*n_chains chains
    # Apply gelman_rubin
def rank_r_hat(chains: np.ndarray) -> Dict[str, np.ndarray]:
    # R̂_bulk and R̂_tail

# Effective Sample Size (ESS)
def effective_sample_size(chains: np.ndarray) -> Dict[str, np.ndarray]:
    # ESS_bulk and ESS_tail per parameter
    # ESS > 400 → sufficient for inference

# Monte Carlo Standard Error (MCSE)
def mcse(chains: np.ndarray, quantiles: Optional[List[float]] = None) -> Dict: ...

# Complete summary
def convergence_summary(chains: np.ndarray, param_names: List[str], quantiles: List[float] = [0.025, 0.25, 0.50, 0.75, 0.975]) -> Dict:
    # Returns dict with:
    # - "params": per-parameter stats (mean, sd, hdi, ess, rhat, quantiles)
    # - "meta": global convergence flags
```

---

## 12. Posterior Analysis (axon/analysis/posterior.py)
```python
# MAP (Maximum A Posteriori)
def map_estimate(flat_samples: np.ndarray, log_prob: np.ndarray) -> Tuple[np.ndarray, float]:
    # Returns the sample with highest log_prob
def map_optimize(neg_log_posterior: Callable, theta_init: np.ndarray, bounds: Optional[List[Tuple]] = None, method: str = "Nelder-Mead") -> Dict:
    # Refine MAP with numerical optimization (scipy.optimize.minimize)

# Marginal posterior statistics
def posterior_stats(flat_samples: np.ndarray, param_names: List[str], quantiles: List[float] = [0.025, 0.16, 0.50, 0.84, 0.975]) -> Dict:
    # For each parameter: mean, median, mode (KDE), sd, MAD, skewness, kurtosis, HDI 68/95, quantiles

# Tension between datasets
def parameter_tension(samples_a: np.ndarray, samples_b: np.ndarray, param_idx: int = 0, method: str = "shift") -> Dict:
    # Compare the distribution of a parameter between two datasets
    # method: "shift" (Gaussian tension: |μ1-μ2|/√(σ1²+σ2²)) or "overlap" (KDE overlap)

# Correlations between parameters
def posterior_correlations(flat_samples: np.ndarray, param_names: List[str]) -> Dict:
    # Correlation matrix, list of pairs with |r| > 0.7, anticorrelations (r < -0.5)

# 2D credible contours
def credible_contours_2d(x: np.ndarray, y: np.ndarray, n_grid: int = 128, levels: List[float] = [0.68, 0.95]) -> Dict:
    # 2D KDE with Scott's bandwidth
    # Calculate density levels corresponding to 68%/95% credibility
```

---

## 13. Visualizations (axon/plots/)
### 13.1 Basic Plots (visualizer.py)
Cosmological publication style (white background, thin lines, colorblind-friendly colors, LaTeX labels)
```python
# Corner plot
def corner_plot(
    flat_samples: np.ndarray, param_names: List[str], truths: Optional[np.ndarray] = None,
    title: str = "Posterior", color: str = COLORS["primary"], output_path: Optional[str] = None,
    fig_size: Optional[Tuple] = None, smooth: bool = True
) -> plt.Figure:
    # Matrix:
    # - Diagonal: 1D histogram/KDE + 68% HDI
    # - Lower triangle: 2D 68%/95% contours
    # Own implementation (no corner.py dependency)

# Trace plot
def trace_plot(chains: np.ndarray, param_names: List[str], n_burn: int = 0, output_path: Optional[str] = None) -> plt.Figure:
    # Shows traces of all chains + global mean
    # Visually checks convergence and stationarity

# Hubble diagram
def hubble_diagram(
    z_obs: np.ndarray, mu_obs: np.ndarray, mu_err: np.ndarray,
    models: Dict[str, np.ndarray], output_path: Optional[str] = None
) -> plt.Figure:
    # Upper panel: μ(z) vs z with data and models
    # Lower panel: Δμ vs z residuals

# Bayesian evidence comparison
def evidence_comparison(
    model_names: List[str], log_evidences: List[float], log_evidence_errs: List[float],
    output_path: Optional[str] = None
) -> plt.Figure:
    # Bars with Δln(Z) relative to best model
    # Reference lines: Δln(Z) ≈ 1 → moderate; ≈ 2.5 → strong; ≈ 5 → decisive
```

### 13.2 Advanced Plots (advanced.py)
```python
# BAO residuals
def bao_residuals_plot(...): ...

# Growth rate fσ₈
def growth_rate_plot(...): ...

# H0 measurements comparison
def h0_comparison_plot(...): ...

# Posterior Predictive Check (PPC)
def ppc_plot(...): ...

# w(z) evolution (CPL)
def w_evolution_plot(...): ...

# Ωm vs σ₈/S₈
def omegam_sigma8_plot(...): ...
```

### 13.3 Colors and Style
```python
COLORS = {
    "primary": "#1B4F72",      # dark blue
    "secondary": "#C0392B",    # red
    "tertiary": "#1E8449",     # green
    "quaternary": "#7D3C98",   # purple
    "gray": "#717D7E",
    "light_blue": "#AED6F1",
    "light_red": "#F1948A",
}
```

---

## 14. Model Registry (axon/models/registry.py)
```python
MODEL_REGISTRY: Dict[str, DarkEnergyBase] = {
    "lcdm": LCDM(),
    "wcdm": WCDMModel(),
    "cpl": CPLModel(),
    "w0wacdm": W0WaCDM(),
    "ede": EDEModel(),
}

def get_model(name: str) -> DarkEnergyBase: ...
def list_models() -> list: ...
```

---

## 15. Graphical Interfaces (axon/gui/)
### 15.1 MVC Architecture
- **Model**: AxonConfig, Priors, Samplers, Likelihoods (the core code)
- **View**: PyQt6 windows and widgets (PipBoyWindow and ProfessionalMainWindow)
- **Controller**: Main controller connecting Model and View

### 15.2 Launcher (launcher.py)
Splash screen window (borderless, translucent background) with:
- Interface selection: "NORMAL (PROFESSIONAL)" or "RETRO (LEGACY)"
- Language selection: ES, EN, FR, PT, RU, ZH, AR
- Loading progress bar
- "INITIATE AXON COSMOCORE" button to launch main window

### 15.3 Professional Interface (pro_window.py)
- Dark theme, modern design
- Tabs:
  1. **Data**: Load SNIa, BAO, etc. from CSV
  2. **Model**: Select cosmological model (LCDM, wCDM, CPL, EDE) and priors
  3. **Sampler**: Configure sampler (emcee/dynesty) and parameters
  4. **Run**: Start button, progress bar, worker status (QThread to not block UI)
  5. **Results**: Corner plot, trace plot, stats table, HDIs
  6. **Visualizations**: Hubble diagram, BAO residuals, w(z), etc.
  7. **Export**: Save results in HDF5, JSON, CSV, LaTeX, PNG/PDF

### 15.4 Retro Interface (pipboy_window.py)
- Fallout/Pip-Boy theme (green on dark background)
- Similar functionality to professional but with vintage design

### 15.5 Internationalization (lang.py)
```python
class LanguageManager:
    _LANGS = ["ES", "EN", "FR", "PT", "RU", "ZH", "AR"]
    _current = "ES"
    _translations = {
        "ES": {"welcome": "Bienvenido a AXON COSMOCORE", ...},
        "EN": {"welcome": "Welcome to AXON COSMOCORE", ...},
        ...
    }

    @classmethod
    def set_language(cls, lang: str) -> None: ...
    @classmethod
    def current(cls) -> str: ...
    @classmethod
    def t(cls, key: str) -> str:  # Get translation
```

---

## 16. Main Dependencies (requirements.txt)
```
numpy>=1.23.0
scipy>=1.9.0
pandas>=1.5.0
matplotlib>=3.6.0
camb>=1.5.0
emcee>=3.1.0
dynesty>=2.1.0
PyQt6>=6.4.0
reportlab>=4.0.0
Pillow>=9.2.0
h5py>=3.7.0
getdist>=1.4.0
corner>=2.2.0
numba>=0.56.0
streamlit>=1.20.0  # for app.py
```

---

## 17. Main Entry Points
1. **run_gui.py**: Launches PyQt6 GUI via the launcher
2. **app.py**: Streamlit application (basic web interface)
3. **Programmatic API**:
   ```python
   from axon import AxonRunner, AxonConfig, SamplerConfig
   cfg = AxonConfig(model="CPL", sampler_type="emcee", datasets=["snia", "bao"])
   runner = AxonRunner(cfg)
   samples, param_names = runner.run()
   ```

---

## 18. Typical Execution Flow (Pseudocode)
```
1. User configures AxonConfig (or uses preset)
   ↓
2. Creates AxonRunner instance
   ↓
3. Runner.load_data() → loads likelihoods and data
   ↓
4. Runner.run()
   ↓
   4.1 Creates sampler (emcee or dynesty)
   ↓
   4.2 For each sampler step:
       - log_posterior(theta)
       - prior_manager.log_prior(theta)
       - boltzmann.set_params(theta)
       - combined_likelihood.loglike(boltzmann, theta)
   ↓
5. Obtains flat_samples, log_prob
   ↓
6. Analysis: convergence_summary(), posterior_stats(), correlations()
   ↓
7. Visualizations: corner_plot(), trace_plot(), hubble_diagram(), etc.
   ↓
8. Exports results
```

---

## 19. Bugs and Fixes Found During Analysis
1. **cosmology.py**:
   - AttributeError when `model` was string (fixed with `_normalize_model()`)
   - Error in `sound_horizon_approx()` (fixed with direct numerical integration + CAMB calibration)
2. **cmb_dist.py**:
   - CMB3 covariance with negative eigenvalue (reconstructed from published σ and ρ)
   - Calibration factor for r_s(z*) added
   - Used r_s(z*) instead of z_drag

---

## 20. Conclusion
Axon Cosmocore is a modular, extensible, and well-structured framework for Bayesian inference in cosmology, with interfaces for users of different levels (programmers, scientists, enthusiasts). The code prioritizes reproducibility (immutable config, random seeds, complete logging), performance (LRU cache, multithreading), and result quality (convergence diagnostics, publication-ready visualizations).
