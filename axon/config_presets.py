# =============================================================================
# axon/config_presets.py
#
# Configuraciones predefinidas (presets) para casos de uso comunes.
#
# USO:
#   from axon.config_presets import get_preset, PRESET_CATALOG
#   cfg = get_preset("LCDM_quick")
#   cfg = get_preset("CPL_full", output_dir="mis_outputs")
# =============================================================================

from __future__ import annotations
from dataclasses import replace
from typing import Dict, Optional

from axon.config import AxonConfig, SamplerConfig, PhysicsConfig


# ── Catálogo de presets ───────────────────────────────────────────────────────

PRESET_CATALOG = {

    # ── Exploratorios (rápidos, para verificar setup) ────────────────────────
    "LCDM_quick": {
        "description": "ΛCDM rápido — SNIa+BAO, emcee, 500 pasos. Para verificar el setup.",
        "model":        "LCDM",
        "sampler_type": "emcee",
        "datasets":     ["snia", "bao"],
        "sampler": {
            "n_walkers": 32,
            "n_steps":   500,
            "n_burn":    100,
            "n_thin":    1,
            "moves":     "stretch",
            "n_threads": 2,
        },
    },

    "LCDM_full": {
        "description": "ΛCDM completo — SNIa+BAO+H0, emcee, 5000 pasos. Producción.",
        "model":        "LCDM",
        "sampler_type": "emcee",
        "datasets":     ["snia", "bao"],
        "sampler": {
            "n_walkers": 64,
            "n_steps":   5000,
            "n_burn":    1000,
            "n_thin":    3,
            "moves":     "de",
            "n_threads": 4,
        },
    },

    # ── Modelos de energía oscura ────────────────────────────────────────────
    "wCDM_production": {
        "description": "wCDM con w constante — SNIa+BAO, 6000 pasos.",
        "model":        "wCDM",
        "sampler_type": "emcee",
        "datasets":     ["snia", "bao"],
        "sampler": {
            "n_walkers": 48,
            "n_steps":   6000,
            "n_burn":    1500,
            "n_thin":    3,
            "moves":     "de",
            "n_threads": 4,
        },
    },

    "CPL_production": {
        "description": "CPL (w0+wa) — SNIa+BAO, DE-MCMC, 8000 pasos. Modelo con 5 params.",
        "model":        "CPL",
        "sampler_type": "emcee",
        "datasets":     ["snia", "bao"],
        "sampler": {
            "n_walkers": 64,
            "n_steps":   8000,
            "n_burn":    2000,
            "n_thin":    5,
            "moves":     "de",
            "n_threads": 4,
        },
    },

    "CPL_nested": {
        "description": "CPL con nested sampling — para evidencia bayesiana.",
        "model":        "CPL",
        "sampler_type": "dynesty",
        "datasets":     ["snia", "bao"],
        "sampler": {
            "n_live":       500,
            "dlogz_target": 0.01,
            "n_threads":    4,
        },
    },

    "EDE_exploration": {
        "description": "Early Dark Energy — modelo con 6 params. n_walkers grande.",
        "model":        "EDE",
        "sampler_type": "emcee",
        "datasets":     ["snia", "bao"],
        "sampler": {
            "n_walkers": 80,
            "n_steps":   10000,
            "n_burn":    3000,
            "n_thin":    5,
            "moves":     "de",
            "n_threads": 4,
        },
    },

    # ── Comparación de modelos ───────────────────────────────────────────────
    "model_comparison": {
        "description": "Nested sampling para comparar ΛCDM, wCDM, CPL.",
        "model":        "LCDM",
        "sampler_type": "dynesty",
        "datasets":     ["snia", "bao"],
        "sampler": {
            "n_live":       400,
            "dlogz_target": 0.01,
            "n_threads":    4,
        },
    },

    # ── Solo con datos del usuario (CSV) ─────────────────────────────────────
    "user_snia_only": {
        "description": "ΛCDM con solo datos SNIa del usuario (cargados desde CSV).",
        "model":        "LCDM",
        "sampler_type": "emcee",
        "datasets":     ["snia"],
        "sampler": {
            "n_walkers": 32,
            "n_steps":   3000,
            "n_burn":    600,
            "n_thin":    2,
            "moves":     "de",
            "n_threads": 2,
        },
    },

    "user_bao_only": {
        "description": "ΛCDM con solo datos BAO del usuario (cargados desde CSV).",
        "model":        "LCDM",
        "sampler_type": "emcee",
        "datasets":     ["bao"],
        "sampler": {
            "n_walkers": 32,
            "n_steps":   3000,
            "n_burn":    600,
            "n_thin":    2,
            "moves":     "de",
            "n_threads": 2,
        },
    },

    "user_combined": {
        "description": "ΛCDM con datos SNIa + BAO del usuario desde CSV.",
        "model":        "LCDM",
        "sampler_type": "emcee",
        "datasets":     ["snia", "bao"],
        "sampler": {
            "n_walkers": 48,
            "n_steps":   4000,
            "n_burn":    800,
            "n_thin":    3,
            "moves":     "de",
            "n_threads": 4,
        },
    },
}


# ── Función de acceso ─────────────────────────────────────────────────────────

def get_preset(
    name:       str,
    output_dir: Optional[str] = None,
    data_dir:   Optional[str] = None,
    seed:       Optional[int] = 42,
    n_threads:  Optional[int] = None,
) -> AxonConfig:
    """
    Devuelve un AxonConfig construido desde un preset predefinido.

    Parameters
    ----------
    name       : nombre del preset (ver PRESET_CATALOG)
    output_dir : sobreescribe el directorio de salida del preset
    data_dir   : sobreescribe el directorio de datos
    seed       : semilla aleatoria (sobreescribe la del preset)
    n_threads  : número de hilos (sobreescribe el del preset)

    Returns
    -------
    AxonConfig listo para pasarle a AxonRunner

    Examples
    --------
    >>> cfg = get_preset("LCDM_quick", output_dir="outputs/mi_run")
    >>> runner = AxonRunner(cfg)
    >>> results = runner.run_all()
    """
    if name not in PRESET_CATALOG:
        available = list(PRESET_CATALOG.keys())
        raise KeyError(
            f"Preset '{name}' no encontrado.\n"
            f"Disponibles: {available}"
        )

    p = PRESET_CATALOG[name]
    sampler_d = p.get("sampler", {})

    if n_threads is not None:
        sampler_d = {**sampler_d, "n_threads": n_threads}

    sampler_cfg = SamplerConfig(**{
        k: v for k, v in sampler_d.items()
        if k in SamplerConfig.__dataclass_fields__
    })

    cfg = AxonConfig(
        model        = p["model"],
        sampler_type = p["sampler_type"],
        datasets     = p["datasets"],
        sampler      = sampler_cfg,
        output_dir   = output_dir or f"outputs/{p['model']}_{name}",
        data_dir     = data_dir or "data",
        random_seed  = seed,
    )

    return cfg


def list_presets(verbose: bool = False) -> None:
    """Imprime el catálogo de presets disponibles."""
    print("\n" + "=" * 65)
    print(f"{'AXON COSMOCORE — Presets disponibles':^65}")
    print("=" * 65)
    for name, p in PRESET_CATALOG.items():
        sampler = p.get("sampler", {})
        n_steps = sampler.get("n_steps", sampler.get("n_live", "?"))
        datasets = "+".join(p.get("datasets", []))
        print(
            f"  {name:<28} | {p['model']:<8} | {p['sampler_type']:<8} | "
            f"{datasets:<12} | n={n_steps}"
        )
        if verbose:
            print(f"    → {p['description']}")
    print("=" * 65 + "\n")
