# =============================================================================
# axon/likelihoods/combined.py
# Orquestador: suma ln(L) de todos los datasets activos.
# =============================================================================

from __future__ import annotations
import numpy as np
from typing import List, Dict, Union

from .base import LikelihoodBase
from .snia import PantheonLikelihood
from .bao import BAOLikelihood


# Registro de likelihoods disponibles
LIKELIHOOD_REGISTRY = {
    "pantheon_plus":  PantheonLikelihood,
    "snia":           PantheonLikelihood,   # alias
    "bao_boss":       lambda model=None: BAOLikelihood(model=model, survey="boss_dr12"),
    "bao_desi":       lambda model=None: BAOLikelihood(model=model, survey="desi_dr1"),
    "bao_combined":   lambda model=None: BAOLikelihood(model=model, survey="combined"),
    "bao":            lambda model=None: BAOLikelihood(model=model, survey="boss_dr12"),
}


class CombinedLikelihood:
    """
    Suma las log-verosimilitudes de todos los experimentos activos.
    ln L_total = Σᵢ ln L_i(params)

    Esto es correcto siempre que los datasets sean estadísticamente
    independientes (correlaciones cruzadas entre SNIa y BAO son despreciables).
    """

    def __init__(self, likelihoods: Union[List[str], Dict[str, LikelihoodBase], List[LikelihoodBase]], model=None, data_dir: str = "data"):
        """
        Parameters
        ----------
        likelihoods : 
            - Lista de nombres (str) del LIKELIHOOD_REGISTRY
            - Diccionario {nombre: instancia} (usado por Runner)
            - Lista de instancias [LikelihoodBase]
        model : instancia de DarkEnergyBase (opcional si se pasan instancias ya creadas)
        data_dir : directorio de datos (opcional si se pasan instancias ya creadas)
        """
        self._likelihoods: List[LikelihoodBase] = []

        # Caso 1: Diccionario de instancias (formato del Runner)
        if isinstance(likelihoods, dict):
            self._likelihoods = list(likelihoods.values())
            return

        # Caso 2: Lista de instancias
        if isinstance(likelihoods, list) and len(likelihoods) > 0 and not isinstance(likelihoods[0], str):
            self._likelihoods = likelihoods
            return

        # Caso 3: Lista de nombres (Legacy / Inicialización interna)
        likelihood_names = likelihoods
        for name in likelihood_names:
            if name not in LIKELIHOOD_REGISTRY:
                available = list(LIKELIHOOD_REGISTRY.keys())
                raise KeyError(
                    f"Likelihood '{name}' no reconocido. "
                    f"Disponibles: {available}"
                )
            # Instanciar y cargar
            factory = LIKELIHOOD_REGISTRY[name]
            # Los lambdas no aceptan model como posicional, usar keyword
            try:
                lk = factory(model=model)
            except TypeError:
                lk = factory()
                lk.model = model

            lk.load_data(data_dir=data_dir)
            self._likelihoods.append(lk)

    def compute_loglike(self, params: dict) -> float:
        """
        ln L_total = Σᵢ ln L_i

        Si cualquier componente da -inf, el total es -inf.
        Esto garantiza que el sampler rechace puntos físicamente inválidos.
        """
        total = 0.0
        for lk in self._likelihoods:
            ll = lk.compute_loglike(params)
            if not np.isfinite(ll):
                return -np.inf
            total += ll
        return total

    @property
    def dataset_names(self) -> List[str]:
        return [lk.name for lk in self._likelihoods]
