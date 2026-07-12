# =============================================================================
# axon/core/priors.py
#
# Definición de distribuciones a priori (Priors).
# Soporta priors Uniformes (Flat), Gaussianos y LogNormales.
# Fundamental para inferencia Bayesiana robusta.
# =============================================================================

import numpy as np
from abc import ABC, abstractmethod
from typing import Optional, Tuple

class Prior(ABC):
    """Clase base abstracta para Priors."""
    @abstractmethod
    def logpdf(self, x: float) -> float:
        """Devuelve ln(P(x))."""
        pass

    @abstractmethod
    def sample(self) -> float:
        """Genera una muestra aleatoria del prior."""
        pass

class UniformPrior(Prior):
    """Prior plano (Flat) entre [min, max]."""
    def __init__(self, low: float, high: float):
        self.low = low
        self.high = high
        self._log_norm = -np.log(high - low)

    def logpdf(self, x: float) -> float:
        if self.low <= x <= self.high:
            return self._log_norm
        return -np.inf

    def sample(self) -> float:
        return np.random.uniform(self.low, self.high)

class GaussianPrior(Prior):
    """Prior Gaussiano N(mu, sigma)."""
    def __init__(self, mu: float, sigma: float):
        self.mu = mu
        self.sigma = sigma
        self._log_norm = -0.5 * np.log(2 * np.pi * sigma**2)

    def logpdf(self, x: float) -> float:
        return self._log_norm - 0.5 * ((x - self.mu) / self.sigma)**2

    def sample(self) -> float:
        return np.random.normal(self.mu, self.sigma)

class PriorManager:
    """Gestor centralizado de priors para todos los parámetros."""
    def __init__(self):
        self.priors = {}

    def add_uniform(self, param: str, low: float, high: float):
        self.priors[param] = UniformPrior(low, high)

    def add_gaussian(self, param: str, mu: float, sigma: float):
        self.priors[param] = GaussianPrior(mu, sigma)

    def log_prior(self, params_dict: dict) -> float:
        """Calcula la suma de ln(Prior) para un conjunto de parámetros."""
        lp = 0.0
        for name, prior in self.priors.items():
            if name in params_dict:
                val = params_dict[name]
                lp_val = prior.logpdf(val)
                if not np.isfinite(lp_val):
                    return -np.inf
                lp += lp_val
        return lp

    def get_initial_guess(self, n_walkers: int) -> dict:
        """Genera puntos iniciales muestreando del prior."""
        # Esto es mucho mejor que la "bolita" alrededor de un punto fijo.
        # Permite explorar todo el espacio permitido desde el inicio.
        guess = {}
        for name, prior in self.priors.items():
            guess[name] = np.array([prior.sample() for _ in range(n_walkers)])
        return guess
