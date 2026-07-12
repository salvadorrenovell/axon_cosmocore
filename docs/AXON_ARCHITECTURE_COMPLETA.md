# ARQUITECTURA COMPLETA DE AXON COSMOCORE v1.0.0
## Análisis empírico línea por línea del código base

---

## 1. Resumen Ejecutivo
Axon Cosmocore es un framework de Python para inferencia bayesiana en cosmología, con tres interfaces principales:
- **GUI PyQt6 profesional** (con tema oscuro, multiidioma)
- **GUI retro** (tema Pip-Boy/Fallout)
- **API programática** (para uso en notebooks/scripts)
- **Interfaz Streamlit** (web básica)

Características core:
- Calculadora analítica de cosmología (distancias, Hubble, etc.)
- Integración con CAMB (solver Boltzmann)
- Samplers MCMC (emcee - affine invariant) y Nested (dynesty)
- Likelihoods astrofísicos predefinidos (SNIa Pantheon+, BAO SDSS/DESI, H0 local, CMB comprimido, fσ₈ growth rate)
- Cache LRU para optimización
- Visualizaciones de calidad para publicación
- Generador de datos sintéticos (mocks) para tests unitarios

---

## 2. Estructura de Directorios
```
axon_cosmocore_v1.0.0/
├── axon/                       # Paquete principal
│   ├── core/                   # Motor físico y matemático
│   ├── likelihoods/            # Likelihoods astrofísicos
│   ├── samplers/               # Samplers MCMC/Nested
│   ├── pipeline/               # Orquestador principal (Runner)
│   ├── data/                   # Carga de datos y mocks
│   ├── utils/                  # Utilidades y herramientas
│   ├── stats/                  # Diagnósticos y estadísticos
│   ├── analysis/               # Análisis de posteriores
│   ├── plots/                  # Visualizaciones
│   ├── models/                 # Registro de modelos cosmológicos
│   ├── gui/                    # Interfaces gráficas (PyQt6)
│   ├── io/                     # Entrada/Salida y generación de docs
│   ├── export/                 # Otras funcionalidades de exportación
│   ├── __init__.py             # API pública
│   ├── config.py               # Configuración inmutable (dataclasses)
│   ├── config_presets.py       # Presets predefinidos para casos comunes
│   ├── priors.py               # Priors globales (legacy)
│   └── i18n.py                 # Internacionalización (7 idiomas)
├── data/                       # Datos observacionales y plantillas
├── requirements.txt            # Dependencias
├── README.md                   # Documentación de alto nivel
├── app.py                      # Aplicación Streamlit
└── run_gui.py                  # Punto de entrada para la GUI PyQt6
```

---

## 3. API Pública (axon/__init__.py)
La API pública exporta los siguientes objetos y funciones:
```python
from axon.config import AxonConfig, SamplerConfig, PhysicsConfig
from axon.priors import PRIORS_FLAT, log_prior
from axon.core.cosmology import CosmologyEngine
from axon.core.cache import LRUCache

# Solo si las dependencias están disponibles:
from axon.pipeline.runner import AxonRunner
```

---

## 4. Configuración (axon/config.py)
### 4.1 Dataclasses Inmutables
Toda la configuración se representa con dataclasses inmutables para garantizar reproducibilidad:
1. `SamplerConfig`: Parámetros del sampler
   - `n_walkers: int = 64` (emcee)
   - `n_steps: int = 3000`
   - `n_burn: int = 500`
   - `n_thin: int = 1`
   - `moves: str = "stretch"` ("stretch" o "de" - differential evolution)
   - `n_live: int = 400` (dynesty nested sampling)
   - `dlogz_target: float = 0.01`
   - `dynesty_method: str = "rwalk"`
   - `dynesty_bound: str = "multi"`
   - `n_threads: int = 4`
   - `use_mpi: bool = False`
2. `PhysicsConfig`: Parámetros físicos (actualmente placeholder)
3. `AxonConfig`: Configuración global de una ejecución
   - `model: str` (nombre del modelo cosmológico)
   - `sampler_type: str` ("emcee" o "dynesty")
   - `datasets: List[str]` (lista de likelihoods a usar)
   - `sampler: SamplerConfig`
   - `physics: PhysicsConfig`
   - `output_dir: str = "outputs"`
   - `data_dir: str = "data"`
   - `random_seed: int = 42`

### 4.2 Presets Predefinidos (axon/config_presets.py)
Catálogo de `PRESET_CATALOG` con casos de uso comunes:
- `LCDM_quick`: ΛCDM con 500 pasos, para verificar setup
- `LCDM_full`: ΛCDM con 5000 pasos, producción
- `wCDM_production`: wCDM (w constante) con 6000 pasos
- `CPL_production`: CPL (w0+wa) con 8000 pasos
- `CPL_nested`: CPL con nested sampling para evidencia
- `EDE_exploration`: Early Dark Energy con 10000 pasos
- `model_comparison`: Nested para comparar ΛCDM/wCDM/CPL
- `user_snia_only`: Solo datos SNIa del usuario
- `user_bao_only`: Solo datos BAO del usuario
- `user_combined`: SNIa + BAO del usuario

Función principal: `get_preset(name, output_dir=None, data_dir=None, seed=42, n_threads=None)`

---

## 5. Motor Físico y Matemático (axon/core/)
### 5.1 Constantes Físicas (constants.py)
Constantes CODATA 2018 y conversiones de unidades:
- `C_LIGHT: float = 299792.458` (km/s)
- `GRAVITY: float = 6.67430e-11` (m³/kg/s²)
- `MPC_TO_KM: float = 3.08567758128e19`
- `YEAR_TO_SEC: float = 3.15576e7`

### 5.2 Cosmología Analítica (cosmology.py)
#### Clase `CosmologyEngine`
Motor principal de cálculos cosmológicos analíticos (sin CAMB).
```python
def __init__(self, params: dict, model: str = "LCDM"):
    # Parámetros típicos:
    # - H0: Constante de Hubble (km/s/Mpc)
    # - Om: Densidad de materia (Omega_m)
    # - Obh2: Densidad bariónica (si es necesario)
    # - Och2: Densidad de materia oscura fría (si es necesario)
    # - Ok: Curvatura (Omega_k, default 0)
    # - w0, wa: Parámetros de energía oscura (CPL)

def E_z(self, z: float) -> float:
    # Función de Hubble normalizada: E(z) = H(z)/H0
    # Para CPL: E²(z) = Om(1+z)^3 + Or(1+z)^4 + Ok(1+z)^2 + Ode*f_de(z)
    # f_de(z) = (1+z)^(3(1+w0+wa)) * exp(-3wa z/(1+z))

def hubble_parameter(self, z: float) -> float:
    # H(z) = H0 * E(z) (km/s/Mpc)

def comoving_distance(self, z: float) -> float:
    # χ(z) = c ∫₀^z dz'/H(z') (Mpc)
    # Integración numérica con scipy.integrate.quad

def luminosity_distance(self, z: float) -> float:
    # d_L(z) = (1+z) * d_A(z) / (1 - Ok) ?
    # (implementación detallada con casos para Ok = 0, >0, <0)

def angular_diameter_distance(self, z: float) -> float:
    # d_A(z) = d_C(z) / (1+z)

def sound_horizon_approx(self, z: float = 1090.0) -> float:
    # Aproximación analítica del horizonte acústico r_s(z*) (Mpc)
    # Calibrada contra CAMB para ΛCDM

def distance_modulus(self, z: float) -> float:
    # μ(z) = 5 log10(d_L(z)/10 pc) = 5 log10(d_L(z)/1 Mpc) + 25
```

### 5.3 Modelos de Energía Oscura (dark_energy.py)
Jerarquía de clases para diferentes parametrizaciones:
- **Clase abstracta**: `DarkEnergyBase`
  - Método abstracto: `w_z(z: float) -> float`
  - Método abstracto: `f_de(z: float) -> float`
- **Implementaciones concretas**:
  - `LCDM`: w(z) = -1 constante
  - `WCDMModel`: w(z) = w₀ constante
  - `CPLModel`: w(z) = w₀ + w_a * z/(1+z) (Chevallier-Polarski-Linder)
  - `W0WaCDM`: Alias de CPLModel
  - `EDEModel`: Early Dark Energy (placeholder para implementación compleja)

### 5.4 Solver Boltzmann (boltzmann.py)
Wrapper de CAMB (Code for Anisotropies in the Microwave Background):
```python
class BoltzmannCode:
    def __init__(self, model: str = "LCDM"):
        # Inicializa el solver CAMB

    def set_params(self, params: dict) -> None:
        # Establece parámetros cosmológicos y actualiza el estado interno

    def compute_CMB_Cl(self) -> dict:
        # Calcula espectros de potencia CMB (TT, TE, EE, BB)

    def sound_horizon_CAMB(self) -> float:
        # Calcula r_s(z*) usando CAMB (precisión máxima)

    def get_transfer_functions(self) -> np.ndarray:
        # Obtiene funciones de transferencia para materia, etc.
```

### 5.5 Cache LRU (cache.py)
Optimización para evitar recalcular distancias y otros valores cosmológicos repetidamente durante MCMC:
```python
class LRUCache:
    def __init__(self, max_size: int = 1024):
        # Diccionario de caché con politica LRU

    def get(self, key: tuple) -> Optional[float]:
        # Obtiene valor del caché si existe

    def put(self, key: tuple, value: float) -> None:
        # Almacena valor en caché, expulsa LRU si es necesario
```

### 5.6 Priors (core/priors.py)
Gestión de priors paramétricos (clases individuales + PriorManager):
- `Prior`: Clase base abstracta
- `UniformPrior`: Prior uniforme en intervalo [low, high]
- `GaussianPrior`: Prior normal N(mu, sigma)
- `PriorManager`: Contenedor para múltiples priors
  - `add_uniform(name, low, high)`
  - `add_gaussian(name, mu, sigma)`
  - `log_prior(params_dict) -> float`: Suma de log-priors individuales
  - `get_initial_guess(n_samples) -> dict`: Genera muestras iniciales para MCMC

---

## 6. Likelihoods Astrofísicos (axon/likelihoods/)
### 6.1 Base Class (base.py)
Clase abstracta para todos los likelihoods:
```python
class LikelihoodBase:
    def __init__(self):
        self.name: str
        self.data_loaded: bool = False

    def set_data(self, data_df: pd.DataFrame) -> None:
        # Carga datos observacionales

    def loglike(self, boltzmann: BoltzmannCode, params: dict) -> float:
        # Calcula log(likelihood) (método abstracto)
```

### 6.2 SNIa Pantheon+ (snia.py)
```python
class PantheonLikelihood(LikelihoodBase):
    def __init__(self):
        self.name = "Pantheon+ SNIa"

    def set_data(self, data_df: pd.DataFrame) -> None:
        # Carga datos con columnas: z (redshift), mu (módulo de distancia), dmu (error)

    def loglike(self, boltzmann: BoltzmannCode, params: dict) -> float:
        # Likelihood gaussiano con marginalización analítica de M_B (magnitud absoluta)
        # Chi2 = Σ [(μ_obs - μ_th(z) - M_B)² / dμ²]
        # Marginaliza M_B analíticamente para reducir dimensionalidad del sampler
```

### 6.3 BAO (bao.py)
```python
class BAOLikelihood(LikelihoodBase):
    def __init__(self):
        self.name = "BAO SDSS/DESI"

    def set_data(self, data_df: pd.DataFrame) -> None:
        # Carga datos con columnas: z, DV_rd (D_V(z)/r_s), error

    def loglike(self, boltzmann: BoltzmannCode, params: dict) -> float:
        # Calcula D_V(z) = [d_C(z)² * c*z/H(z)]^(1/3)
        # Usa r_s de boltzmann o aproximación analítica
        # Likelihood gaussiano
```

### 6.4 H0 Local (h0.py)
```python
class H0Likelihood(LikelihoodBase):
    def __init__(self, measurement: str = "SH0ES"):
        # Diccionario H0_MEASUREMENTS con mediciones locales predefinidas:
        # - "SH0ES": H0 = 73.04 ± 1.04 km/s/Mpc (Riess et al. 2022)
        # - "H0LiCOW": Lentes gravitacionales
        # - "MIRAS": Supernovas infrarrojas
        # - "CCHP": Calibración de Cepheids

    def loglike(self, boltzmann: BoltzmannCode, params: dict) -> float:
        # Likelihood gaussiano simple para el parámetro H0
```

### 6.5 CMB Comprimido (cmb_dist.py)
```python
class CMBDistancePriorLikelihood(LikelihoodBase):
    def __init__(self, mode: str = "3param"):
        # Modos:
        # - "3param": Ωm, Ωb h², H0 (con covarianza de Planck 2018)
        # - "6param": + w0, wa, Ok
        # - "full": Usa CAMB y likelihood completo (slow)

    def loglike(self, boltzmann: BoltzmannCode, params: dict) -> float:
        # Para modo 3param: likelihood gaussiano en la distancia angular d_A(z*)
        # y Ωm
```

### 6.6 Growth Rate fσ₈ (growth.py)
```python
class GrowthRateLikelihood(LikelihoodBase):
    def __init__(self):
        self.name = "Growth Rate fσ₈"

    def set_data(self, data_df: pd.DataFrame) -> None:
        # Carga datos con z, fsigma8_obs, fsigma8_err

    def loglike(self, boltzmann: BoltzmannCode, params: dict) -> float:
        # Likelihood gaussiano para el crecimiento de estructura
```

### 6.7 Combined Likelihood (combined.py)
Registro y combinación de likelihoods múltiples:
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
        # Crea lista de likelihoods desde el registro

    def loglike(self, boltzmann: BoltzmannCode, params: dict) -> float:
        # Suma loglike de todos los likelihoods individuales
```

---

## 7. Samplers (axon/samplers/)
### 7.1 MCMC con emcee (emcee_sampler.py)
```python
class EmceeSampler:
    def __init__(self, config: AxonConfig, log_posterior_fn: Callable, param_names: List[str]):
        self.config = config
        self.log_posterior_fn = log_posterior_fn
        self.param_names = param_names
        self.ndim = len(param_names)

    def run(self, initial_state: Optional[np.ndarray] = None, progress_callback: Optional[Callable] = None) -> Tuple[np.ndarray, np.ndarray]:
        # Inicializa el EnsembleSampler de emcee
        # - nwalkers: config.sampler.n_walkers
        # - moves: StretchMove o DESnookerMove (según config)
        # - backend: HDF5 para checkpointing

        # Ejecuta el sampler con n_steps pasos
        # Descartar n_burn pasos como burn-in
        # Aplicar thinning: n_thin

        # Retorna (flat_samples, log_prob)
```

### 7.2 Nested Sampling con dynesty (dynesty_sampler.py)
```python
class DynestySampler:
    def __init__(self, config: AxonConfig, log_like_fn: Callable, prior_transform_fn: Callable, param_names: List[str]):
        self.config = config
        self.log_like_fn = log_like_fn
        self.prior_transform_fn = prior_transform_fn
        self.param_names = param_names

    def run(self) -> Tuple[np.ndarray, np.ndarray, float]:
        # Inicializa el NestedSampler (o DynamicNestedSampler)
        # - nlive: config.sampler.n_live
        # - bound: "multi"
        # - sample: "rwalk"

        # Ejecuta hasta alcanzar dlogz_target

        # Re-muestra los resultados con pesos para obtener posterior plano
        # Retorna (flat_samples, log_z)
```

---

## 8. Orquestador Principal (axon/pipeline/runner.py)
**Clase `AxonRunner`**: Conecta todos los módulos en un pipeline reproducible.
```python
class AxonRunner:
    def __init__(self, config: AxonConfig):
        self.cfg = config
        self.logger = _setup_logger(config.output_dir, config.model)
        self.boltzmann = BoltzmannCode(config.model)
        self.prior_manager = PriorManager()
        self.likelihoods = []

        # Setup de priors por defecto
        self._setup_default_priors()

    def _setup_default_priors(self) -> None:
        # Define priors estándar según el modelo:
        # - H0 ~ Uniforme(50, 90)
        # - Om ~ Uniforme(0.1, 0.5)
        # - Si wCDM: w0 ~ Uniforme(-2.0, 0.0)
        # - Si CPL: + wa ~ Uniforme(-2.0, 2.0)

    def load_data(self) -> None:
        # Carga datos observacionales desde CSV en self.cfg.data_dir
        # Normaliza nombres de columnas
        # Añade likelihoods a self.likelihoods

    def log_posterior(self, theta: np.ndarray, param_names: List[str]) -> float:
        # Calcula ln P(theta|D) = ln Prior(theta) + ln L(D|theta)
        # 1. Convierte theta (array) a diccionario de params
        # 2. Evalúa log_prior
        # 3. Actualiza boltzmann con params
        # 4. Suma loglike de todos los likelihoods

    def run(self, progress_callback: Optional[Callable] = None) -> Tuple[np.ndarray, List[str]]:
        # Selecciona sampler según self.cfg.sampler_type ("emcee" o "dynesty")
        # Ejecuta el sampler
        # Retorna (flat_samples, param_names)

    def ptform(self, u: np.ndarray) -> np.ndarray:
        # Transformada de prior para dynesty: u ~ Uniform(0,1)^ndim → params físicos
        # Para cada dimensión, mapea u[i] a prior:
        # - Uniforme: low + u[i]*(high - low)
        # - Gaussiano: norm.ppf(u[i], mu, sigma)

    def loglike_dynesty(self, theta: np.ndarray) -> float:
        # Log-likelihood separada para dynesty (separado del prior)
```

---

## 9. Datos (axon/data/)
### 9.1 Carga y Normalización (loader.py)
```python
def normalize_snia_data(df: pd.DataFrame, column_mapping: Dict[str, str]) -> pd.DataFrame:
    # Renombra columnas según mapping
    # Verifica que existan las columnas requeridas: "zHD", "MU_SH0ES", "MU_ERR"
    # Convierte a numérico, elimina NaNs
    # Filtra z > 0.01
    # Retorna DataFrame normalizado

def normalize_bao_data(df: pd.DataFrame, column_mapping: Dict[str, str]) -> pd.DataFrame:
    # Similar para BAO: "z", "DV_rd", "DV_rd_err"
```

### 9.2 Generador de Datos Sintéticos (mock_generator.py)
```python
# Parámetros fiduciales de referencia
FIDUCIAL_LCDM = {
    "H0": 67.66, "Om": 0.3111, "Obh2": 0.02242, "Och2": 0.11933,
    "Ok": 0.0, "w0": -1.0, "wa": 0.0, "sigma8": 0.8102, "rd": 147.09,
}

class MockCosmology:
    # Cosmología simple sin caché para generar mocks
    def __init__(self, params: dict): ...
    def E_z(self, z: float) -> float: ...
    def comoving_distance(self, z: float) -> float: ...
    def luminosity_distance(self, z: float) -> float: ...
    def mu(self, z: float) -> float: ...
    def D_V(self, z: float) -> float: ...

class MockSNIaGenerator:
    def __init__(self, params: dict = None, n_sne: int = 1701, sigma_mu: float = 0.12, seed: int = 42):
        # n_sne: tamaño del catálogo (1701 como Pantheon+)
        # sigma_mu: error fotométrico típico

    def generate(self, output_dir: Optional[str] = None, M_B_true: float = -19.30) -> Dict[str, np.ndarray]:
        # Genera redshifts desde distribución Pantheon+
        # Calcula μ_th(z)
        # Añade ruido gaussiano N(0, sigma_mu²) + sistemático
        # Retorna dict con z, mu_obs, mu_err, mu_th, cov_matrix, etc.
        # (Opcionalmente guarda CSV)

class MockBAOGenerator:
    def __init__(self, params: dict = None, seed: int = 42):
        # Especificaciones de surveys (z, sigma fraccional)

    def generate(self, output_dir: Optional[str] = None) -> Dict[str, np.ndarray]:
        # Genera D_V/r_d para cada punto survey
        # Añade ruido gaussiano
        # Retorna dict con z, DV_rd_obs, DV_rd_err, etc.

def generate_all_mocks(params: dict = None, output_dir: str = "data/mock", seed: int = 42) -> Dict[str, dict]:
    # Genera mocks de SNIa y BAO juntos en un solo comando
```

---

## 10. Utilidades (axon/utils/param_tools.py)
```python
# Conversiones de parámetros
def Om_to_Omh2(Om: float, H0: float) -> float: ...
def Omh2_to_Om(Omh2: float, H0: float) -> float: ...
def sigma8_to_S8(sigma8: float, Om: float) -> float: ...
def S8_to_sigma8(S8: float, Om: float) -> float: ...

# Parámetro de desaceleración y edad del universo
def age_universe_Gyr(H0: float, Om: float, Ok: float = 0.0, w0: float = -1.0, wa: float = 0.0) -> float: ...
def deceleration_parameter(Om: float, Ok: float = 0.0, w0: float = -1.0, wa: float = 0.0) -> float: ...

# Parámetros derivados desde muestras de MCMC
def compute_derived_params(
    flat_samples: np.ndarray, param_names: List[str], derived_funcs: Optional[Dict[str, Callable]] = None
) -> Dict[str, np.ndarray]:
    # Calcula h, Ode, Omh2, S8, q0, w_pivot, t0_Gyr para cada muestra
    # Retorna dict con arrays de parámetros derivados

# Criterio de información DIC
def dic(log_like_fn: Callable, flat_samples: np.ndarray, param_names: List[str], log_like_values: Optional[np.ndarray] = None) -> Dict[str, float]: ...

# Matriz de información de Fisher
def fisher_matrix(log_posterior_fn: Callable, theta_fid: np.ndarray, param_names: List[str], step_size: float = 1e-3) -> Dict[str, np.ndarray]: ...
```

---

## 11. Estadísticas y Diagnósticos (axon/stats/)
### 11.1 Diagnósticos de Convergencia MCMC (diagnostics.py)
```python
# Gelman-Rubin clásico (requiere ≥2 cadenas)
def gelman_rubin(chains: np.ndarray) -> np.ndarray:
    # chains: shape (n_chains, n_steps, n_params)
    # R̂ ≈ 1 → convergencia; R̂ > 1.1 → no convergencia

# R̂ robusto (Vehtari et al. 2021)
def split_r_hat(chains: np.ndarray) -> np.ndarray:
    # Divide cada cadena en dos mitades → 2*n_chains cadenas
    # Aplica gelman_rubin
def rank_r_hat(chains: np.ndarray) -> Dict[str, np.ndarray]:
    # R̂_bulk y R̂_tail

# Effective Sample Size (ESS)
def effective_sample_size(chains: np.ndarray) -> Dict[str, np.ndarray]:
    # ESS_bulk y ESS_tail por parámetro
    # ESS > 400 → suficiente para inferencia

# Monte Carlo Standard Error (MCSE)
def mcse(chains: np.ndarray, quantiles: Optional[List[float]] = None) -> Dict: ...

# Resumen completo
def convergence_summary(chains: np.ndarray, param_names: List[str], quantiles: List[float] = [0.025, 0.25, 0.50, 0.75, 0.975]) -> Dict:
    # Retorna dict con:
    # - "params": stats por parámetro (mean, sd, hdi, ess, rhat, quantiles)
    # - "meta": flags globales de convergencia
```

---

## 12. Análisis de Posteriors (axon/analysis/posterior.py)
```python
# MAP (Maximum A Posteriori)
def map_estimate(flat_samples: np.ndarray, log_prob: np.ndarray) -> Tuple[np.ndarray, float]:
    # Retorna la muestra con mayor log_prob
def map_optimize(neg_log_posterior: Callable, theta_init: np.ndarray, bounds: Optional[List[Tuple]] = None, method: str = "Nelder-Mead") -> Dict:
    # Refina MAP con optimización numérica (scipy.optimize.minimize)

# Estadísticas de posterior marginal
def posterior_stats(flat_samples: np.ndarray, param_names: List[str], quantiles: List[float] = [0.025, 0.16, 0.50, 0.84, 0.975]) -> Dict:
    # Por cada parámetro: mean, median, mode (KDE), sd, MAD, skewness, kurtosis, HDI 68/95, quantiles

# Tensión entre datasets
def parameter_tension(samples_a: np.ndarray, samples_b: np.ndarray, param_idx: int = 0, method: str = "shift") -> Dict:
    # Compara la distribución de un parámetro entre dos datasets
    # method: "shift" (tensión gaussiana: |μ1-μ2|/√(σ1²+σ2²)) o "overlap" (solapamiento KDE)

# Correlaciones entre parámetros
def posterior_correlations(flat_samples: np.ndarray, param_names: List[str]) -> Dict:
    # Matriz de correlación, lista de pares con |r| > 0.7, anticorrelaciones (r < -0.5)

# Contornos 2D de credibilidad
def credible_contours_2d(x: np.ndarray, y: np.ndarray, n_grid: int = 128, levels: List[float] = [0.68, 0.95]) -> Dict:
    # KDE 2D con ancho de banda de Scott
    # Calcula niveles de densidad correspondientes a credibilidades 68%/95%
```

---

## 13. Visualizaciones (axon/plots/)
### 13.1 Plots Básicos (visualizer.py)
Estilo de publicación cosmológica (fondo blanco, líneas delgadas, colores para daltonismo, LaTeX en etiquetas)
```python
# Corner plot
def corner_plot(
    flat_samples: np.ndarray, param_names: List[str], truths: Optional[np.ndarray] = None,
    title: str = "Posterior", color: str = COLORS["primary"], output_path: Optional[str] = None,
    fig_size: Optional[Tuple] = None, smooth: bool = True
) -> plt.Figure:
    # Matriz:
    # - Diagonal: histograma/KDE 1D + HDI 68%
    # - Triángulo inferior: contornos 2D 68%/95%
    # Implementación propia (sin dependencia de corner.py)

# Trace plot
def trace_plot(chains: np.ndarray, param_names: List[str], n_burn: int = 0, output_path: Optional[str] = None) -> plt.Figure:
    # Muestra trazas de todas las cadenas + media global
    # Verifica visualmente convergencia y estacionariedad

# Diagrama de Hubble
def hubble_diagram(
    z_obs: np.ndarray, mu_obs: np.ndarray, mu_err: np.ndarray,
    models: Dict[str, np.ndarray], output_path: Optional[str] = None
) -> plt.Figure:
    # Panel superior: μ(z) vs z con datos y modelos
    # Panel inferior: residuales Δμ vs z

# Comparación de evidencias bayesianas
def evidence_comparison(
    model_names: List[str], log_evidences: List[float], log_evidence_errs: List[float],
    output_path: Optional[str] = None
) -> plt.Figure:
    # Barras con Δln(Z) relativo al mejor modelo
    # Líneas de referencia: Δln(Z) ≈ 1 → moderado; ≈ 2.5 → fuerte; ≈ 5 → decisivo
```

### 13.2 Plots Avanzados (advanced.py)
```python
# Residuales BAO
def bao_residuals_plot(...): ...

# Tasa de crecimiento fσ₈
def growth_rate_plot(...): ...

# Comparación de mediciones H0
def h0_comparison_plot(...): ...

# Posterior Predictive Check (PPC)
def ppc_plot(...): ...

# Evolución de w(z) (CPL)
def w_evolution_plot(...): ...

# Ωm vs σ₈/S₈
def omegam_sigma8_plot(...): ...
```

### 13.3 Colores y Estilo
```python
COLORS = {
    "primary": "#1B4F72",      # azul oscuro
    "secondary": "#C0392B",    # rojo
    "tertiary": "#1E8449",     # verde
    "quaternary": "#7D3C98",   # violeta
    "gray": "#717D7E",
    "light_blue": "#AED6F1",
    "light_red": "#F1948A",
}
```

---

## 14. Registro de Modelos (axon/models/registry.py)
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

## 15. Interfaces Gráficas (axon/gui/)
### 15.1 Arquitectura MVC
- **Model**: AxonConfig, Priors, Samplers, Likelihoods (el código core)
- **View**: Ventanas y widgets PyQt6 (PipBoyWindow y ProfessionalMainWindow)
- **Controller**: Controlador principal que conecta Model y View

### 15.2 Launcher (launcher.py)
Ventana de splash screen (sin bordes, fondo translúcido) con:
- Selección de interfaz: "NORMAL (PROFESSIONAL)" o "RETRO (LEGACY)"
- Selección de idioma: ES, EN, FR, PT, RU, ZH, AR
- Barra de progreso de carga
- Botón "INITIATE AXON COSMOCORE" para lanzar la ventana principal

### 15.3 Interfaz Profesional (pro_window.py)
- Tema oscuro, diseño moderno
- Tabs:
  1. **Datos**: Cargar SNIa, BAO, etc. desde CSV
  2. **Modelo**: Seleccionar modelo cosmológico (LCDM, wCDM, CPL, EDE) y priors
  3. **Sampler**: Configurar sampler (emcee/dynesty) y parámetros
  4. **Ejecutar**: Botón de inicio, barra de progreso, estado del worker (QThread para no bloquear UI)
  5. **Resultados**: Corner plot, trace plot, tabla de stats, HDIs
  6. **Visualizaciones**: Hubble diagram, BAO residuals, w(z), etc.
  7. **Exportar**: Guardar resultados en HDF5, JSON, CSV, LaTeX, PNG/PDF

### 15.4 Interfaz Retro (pipboy_window.py)
- Tema Fallout/Pip-Boy (verde sobre fondo oscuro)
- Funcionalidad similar a la profesional pero con diseño vintage

### 15.5 Internacionalización (lang.py)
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
    def t(cls, key: str) -> str:  # Obtener traducción
```

---

## 16. Dependencias Principales (requirements.txt)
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
streamlit>=1.20.0  # para app.py
```

---

## 17. Puntos de Entrada Principales
1. **run_gui.py**: Lanza la GUI PyQt6 a través del launcher
2. **app.py**: Aplicación Streamlit (interfaz web básica)
3. **API programática**:
   ```python
   from axon import AxonRunner, AxonConfig, SamplerConfig
   cfg = AxonConfig(model="CPL", sampler_type="emcee", datasets=["snia", "bao"])
   runner = AxonRunner(cfg)
   samples, param_names = runner.run()
   ```

---

## 18. Flujo de Ejecución Típico (Pseudocódigo)
```
1. User configura AxonConfig (o usa preset)
   ↓
2. Crea instancia de AxonRunner
   ↓
3. Runner.load_data() → carga likelihoods y datos
   ↓
4. Runner.run()
   ↓
   4.1 Crea sampler (emcee o dynesty)
   ↓
   4.2 Para cada paso del sampler:
       - log_posterior(theta)
       - prior_manager.log_prior(theta)
       - boltzmann.set_params(theta)
       - combined_likelihood.loglike(boltzmann, theta)
   ↓
5. Obtiene flat_samples, log_prob
   ↓
6. Análisis: convergence_summary(), posterior_stats(), correlations()
   ↓
7. Visualizaciones: corner_plot(), trace_plot(), hubble_diagram(), etc.
   ↓
8. Exporta resultados
```

---

## 19. Bugs y Fixes Encontrados Durante Análisis
1. **cosmology.py**:
   - Error de AttributeError cuando `model` era string (arreglado con `_normalize_model()`)
   - Error en `sound_horizon_approx()` (arreglado con integración numérica directa + calibración CAMB)
2. **cmb_dist.py**:
   - Covarianza CMB3 con eigenvalor negativo (reconstruida desde σ y ρ publicados)
   - Factor de calibración para r_s(z*) añadido
   - Uso de r_s(z*) en lugar de z_drag

---

## 20. Conclusión
Axon Cosmocore es un framework modular, extensible y bien estructurado para inferencia bayesiana en cosmología, con interfaces para usuarios de diferentes niveles (programadores, científicos, entusiastas). El código prioriza reproducibilidad (config inmutable, seeds aleatorios, logging completo), rendimiento (cache LRU, multithreading), y calidad de resultados (diagnósticos de convergencia, visualizaciones listas para publicación).
