# =============================================================================
# axon/core/dark_energy.py
# Jerarquía de modelos de energía oscura.
#
# DISEÑO:
#   Cada clase implementa w_params() que devuelve los kwargs necesarios
#   para las funciones E_z de cosmology.py.
#   Esto permite que el dispatcher en cosmology.py sea limpio y sin
#   condicionales en tiempo de integración.
# =============================================================================

from __future__ import annotations
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import List


class DarkEnergyBase(ABC):
    """Interfaz base para todos los modelos de energía oscura."""

    name: str = "base"
    parameters: List[str] = []        # parámetros libres del modelo

    @abstractmethod
    def w_params(self, params: dict) -> dict:
        """
        Devuelve un dict con los kwargs necesarios para _E_z_*.
        Ejemplo para wCDM: {'w': -0.95}
        Ejemplo para CPL:  {'w0': -0.9, 'wa': 0.2}
        """
        ...

    def w(self, z: float, params: dict) -> float:
        """Valor escalar de w(z). Usado en diagnósticos y plots."""
        return -1.0

    def __repr__(self) -> str:
        return f"{self.__class__.__name__}(name='{self.name}')"


# ---------------------------------------------------------------------------
# ΛCDM — Constante cosmológica (w = −1 exacto)
# ---------------------------------------------------------------------------
class LCDM(DarkEnergyBase):
    """
    Modelo estándar. w = −1 exacto.
    Parámetros libres mínimos: H0, Om.
    """
    name = "lcdm"
    parameters = ["H0", "Om"]

    def w_params(self, params: dict) -> dict:
        return {}   # _E_z_lcdm no necesita parámetros de w

    def w(self, z: float, params: dict) -> float:
        return -1.0


# ---------------------------------------------------------------------------
# wCDM — Fluido oscuro con w constante
# ---------------------------------------------------------------------------
class WCDMModel(DarkEnergyBase):
    """
    w constante, diferente de −1.
    Parámetros libres: H0, Om, w.
    Rango físico razonable: w ∈ (−2, −1/3).
    """
    name = "wcdm"
    parameters = ["H0", "Om", "w"]

    def w_params(self, params: dict) -> dict:
        return {"w": float(params["w"])}

    def w(self, z: float, params: dict) -> float:
        return float(params["w"])


# ---------------------------------------------------------------------------
# CPL — Chevallier-Polarski-Linder
# ---------------------------------------------------------------------------
class CPLModel(DarkEnergyBase):
    """
    w(z) = w0 + wa * z/(1+z)
    Parámetros libres: H0, Om, w0, wa.

    Comportamiento:
      z→0:   w → w0
      z→∞:   w → w0 + wa

    Referencia: Chevallier & Polarski (2001), Linder (2003).
    """
    name = "cpl"
    parameters = ["H0", "Om", "w0", "wa"]

    def w_params(self, params: dict) -> dict:
        return {"w0": float(params["w0"]), "wa": float(params["wa"])}

    def w(self, z: float, params: dict) -> float:
        w0 = float(params["w0"])
        wa = float(params["wa"])
        return w0 + wa * z / (1.0 + z)


# ---------------------------------------------------------------------------
# w0waCDM — Alias explícito de CPL (usado en Planck y DES)
# ---------------------------------------------------------------------------
class W0WaCDM(CPLModel):
    name = "w0wacdm"
    parameters = ["H0", "Om", "w0", "wa"]


# ---------------------------------------------------------------------------
# EDE (Early Dark Energy) — modelo fenomenológico simple
# ---------------------------------------------------------------------------
class EDEModel(DarkEnergyBase):
    """
    Energía oscura temprana: fracción f_ede activa antes de z_c.
    Modelo fenomenológico simplificado; para EDE completo usar CLASS con hi-CLASS.

    Parámetros libres: H0, Om, w, f_ede, z_c.
    """
    name = "ede"
    parameters = ["H0", "Om", "w", "f_ede", "z_c"]

    def w_params(self, params: dict) -> dict:
        return {
            "w":     float(params.get("w",     -1.0)),
            "f_ede": float(params.get("f_ede",  0.0)),
            "z_c":   float(params.get("z_c",  3000.0)),
        }

    def w(self, z: float, params: dict) -> float:
        return float(params.get("w", -1.0))
