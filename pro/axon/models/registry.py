# =============================================================================
# axon/models/registry.py
# Registro centralizado de modelos cosmológicos.
# Permite instanciar cualquier modelo por nombre (string).
# =============================================================================

from __future__ import annotations
from typing import Dict

from axon.core.dark_energy import (
    LCDM, WCDMModel, CPLModel, W0WaCDM, EDEModel, DarkEnergyBase
)

# Registro principal — añadir nuevos modelos aquí
MODEL_REGISTRY: Dict[str, DarkEnergyBase] = {
    "lcdm":     LCDM(),
    "wcdm":     WCDMModel(),
    "cpl":      CPLModel(),
    "w0wacdm":  W0WaCDM(),
    "ede":      EDEModel(),
}


def get_model(name: str) -> DarkEnergyBase:
    """
    Devuelve la instancia del modelo por nombre.
    Lanza KeyError descriptivo si el nombre no existe.
    """
    if name not in MODEL_REGISTRY:
        available = list(MODEL_REGISTRY.keys())
        raise KeyError(
            f"Modelo '{name}' no encontrado. "
            f"Modelos disponibles: {available}"
        )
    return MODEL_REGISTRY[name]


def list_models() -> list:
    return list(MODEL_REGISTRY.keys())
