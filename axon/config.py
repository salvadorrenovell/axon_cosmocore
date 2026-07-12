# =============================================================================
# axon/config.py
# Configuración inmutable del motor mediante dataclasses.
#
# DISEÑO:
#   frozen=True garantiza que la configuración no mute durante un run.
#   Todos los campos tienen valores por defecto científicamente razonables.
#   Validación en __post_init__ antes de que el motor arranque.
# =============================================================================

from __future__ import annotations
from dataclasses import dataclass, field
from typing import Optional, List


@dataclass(frozen=True)
class SamplerConfig:
    """Parámetros del algoritmo de muestreo."""

    # ── MCMC (emcee) ─────────────────────────────────────────────────────────
    n_walkers:         int   = 64      # mín recomendado: 2 * n_params (mejor 4-6×)
    n_steps:           int   = 3000    # pasos totales por walker
    n_burn:            int   = 500     # pasos de burn-in a descartar
    n_thin:            int   = 1       # thinning (1 = sin thinning)
    moves:             str   = "stretch"  # "stretch" | "de" | "kde"
    # stretch_factor:  a=2.0 es el default de Goodman-Weare

    # ── Nested Sampling (dynesty) ────────────────────────────────────────────
    n_live:            int   = 400     # puntos vivos (mín 50*n_dim para convergencia)
    dlogz_target:      float = 0.01    # criterio de parada: ΔlnZ < dlogz_target
    dynesty_method:    str   = "rwalk" # "rwalk" | "unif" | "rstagger"
    dynesty_bound:     str   = "multi" # "multi" | "single" | "balls"

    # ── Paralelización ───────────────────────────────────────────────────────
    n_threads:         int   = 4       # hilos CPU (0 = sin paralelización)
    use_mpi:           bool  = False   # MPI para clusters (requiere mpi4py)

    def __post_init__(self):
        if self.n_walkers < 2:
            raise ValueError("n_walkers debe ser ≥ 2.")
        if self.n_steps <= self.n_burn:
            raise ValueError(
                f"n_steps ({self.n_steps}) debe ser > n_burn ({self.n_burn})."
            )
        if self.n_live < 50:
            raise ValueError("n_live debe ser ≥ 50 para convergencia fiable.")
        if self.moves not in ("stretch", "de", "kde"):
            raise ValueError(f"moves '{self.moves}' no reconocido.")


@dataclass(frozen=True)
class PhysicsConfig:
    """Parámetros del motor físico."""

    theory_engine:     str   = "camb"  # "camb" | "class" | "none"
    l_max:             int   = 2500    # multipolo máximo CMB
    k_max:             float = 10.0    # k máximo [h/Mpc] para espectros de materia
    nonlinear:         bool  = False   # correcciones no lineales (HaloFit)
    accurate_bb:       bool  = False   # modos B del CMB (costoso)

    def __post_init__(self):
        if self.theory_engine not in ("camb", "class", "none"):
            raise ValueError(
                f"theory_engine '{self.theory_engine}' no válido. "
                "Usar 'camb', 'class' o 'none'."
            )


@dataclass(frozen=True)
class AxonConfig:
    """
    Configuración completa del motor AXON COSMOCORE.

    Ejemplo de uso:
        cfg = AxonConfig(
            model="CPL",
            sampler_type="emcee",
            datasets=["snia", "bao"],
            sampler=SamplerConfig(n_walkers=64, n_steps=4000, n_burn=1000),
            output_dir="outputs/CPL_run",
        )
    """

    # ── Modelo cosmológico ───────────────────────────────────────────────────
    model:             str   = "LCDM"  # "LCDM" | "oLCDM" | "wCDM" | "CPL" | "EDE"

    # ── Datasets ─────────────────────────────────────────────────────────────
    datasets:          List[str] = field(default_factory=lambda: ["snia", "bao"])

    # ── Selección de sampler ─────────────────────────────────────────────────
    sampler_type:      str          = "emcee"   # "emcee" | "dynesty"
    
    # Parámetros físicos extendidos
    mnu: float = 0.06      # Suma de masas de neutrinos [eV]
    Neff: float = 3.046    # Número efectivo de especies relativistas

    # ── Sub-configuraciones ──────────────────────────────────────────────────
    sampler:           SamplerConfig = field(default_factory=SamplerConfig)
    physics:           PhysicsConfig = field(default_factory=PhysicsConfig)

    # ── Rutas ────────────────────────────────────────────────────────────────
    data_dir:          str  = "data"
    output_dir:        str  = "outputs"
    
    # Flags
    use_cache: bool = True
    cache_max_size: int = 10000
    random_seed: int = 42
    use_gaussian_priors: bool = True
    
    # ── Parámetros Fijos (Fiducial / Initial Guess) ──────────────────────────
    # NOTA: Estos valores NO son los priors (esos van en priors.py).
    # Son los valores fiduciales usados para plots o puntos de inicio.
    H0:                float = 67.4
    Om:                float = 0.315
    Obh2:              float = 0.0224
    Och2:              float = 0.120
    w0:                float = -1.0
    wa:                float = 0.0
    ns:                float = 0.965
    As:                float = 2.1e-9
    mnu:               float = 0.06      # Suma de masas de neutrinos [eV]
    Neff:              float = 3.046     # Número efectivo de especies relativistas

    # ── Identificador de run ─────────────────────────────────────────────────
    run_id:            Optional[str] = None   # sufijo en el nombre de archivos

    # ── Reproducibilidad ─────────────────────────────────────────────────────
    random_seed:       Optional[int] = 42     # None = no fijar semilla

    # ── Priors ───────────────────────────────────────────────────────────────
    use_gaussian_priors: bool = False   # activar priors gaussianos (BBN, Planck τ)
    free_rd:             bool = False   # r_d libre en BAO (para análisis sin CMB)

    # ── Caché ────────────────────────────────────────────────────────────────
    use_cache:         bool = True
    cache_max_size:    int  = 50_000

    def __post_init__(self):
        if self.sampler_type not in ("emcee", "dynesty", "nested"):
            raise ValueError(
                f"sampler_type '{self.sampler_type}' no válido. "
                "Usar 'emcee', 'dynesty' o 'nested'."
            )
        valid_models = {"LCDM", "oLCDM", "wCDM", "CPL", "w0waCDM", "EDE"}
        if self.model not in valid_models:
            import warnings
            warnings.warn(
                f"Modelo '{self.model}' no está en la lista de modelos "
                f"conocidos {valid_models}. Procediendo con parámetros base.",
                UserWarning,
            )

    def n_walkers_check(self, n_params: int) -> None:
        """
        Advierte si n_walkers es insuficiente para n_params.
        Requisito de emcee: n_walkers ≥ 2*n_params.
        Recomendación práctica: n_walkers ≥ 4*n_params.
        """
        nw = self.sampler.n_walkers
        if nw < 2 * n_params:
            raise ValueError(
                f"n_walkers={nw} < 2*n_params={2*n_params}. "
                "emcee requiere al menos 2× parámetros."
            )
        if nw < 4 * n_params:
            import warnings
            warnings.warn(
                f"n_walkers={nw} < 4*n_params={4*n_params}. "
                "Se recomienda ≥4× para buena exploración.",
                UserWarning, stacklevel=3
            )
