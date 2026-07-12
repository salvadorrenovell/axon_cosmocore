# =============================================================================
# axon/likelihoods/snia.py
# Likelihood de Supernovas Tipo Ia — dataset Pantheon+.
#
# MATEMÁTICA CRÍTICA:
#   Marginalización analítica de M_B (Conley et al. 2011, ApJS 192 1, ec.13).
#   chi²_marg = A - B²/C
#   donde A = δᵀ C⁻¹ δ,  B = 1ᵀ C⁻¹ δ,  C = 1ᵀ C⁻¹ 1
#
#   Esto elimina M_B como parámetro libre de forma exacta,
#   evitando el sesgo sistemático en H₀ de ~2-5 km/s/Mpc.
#
# UNIDADES:
#   D_L debe estar en Mpc.
#   μ_th = 5 * log10(D_L/Mpc) + 25
#   (25 = 5*log10(1 Mpc / 10 pc) = 5*log10(10⁵))
#
# ARCHIVOS REQUERIDOS (en data/):
#   pantheon_plus.csv   — columnas: z, mu, mu_err
#   pantheon_cov.npy    — matriz de covarianza full (stat+sys) como array 2D
#
# DESCARGA:
#   https://github.com/PantheonPlusSH0ES/DataRelease
# =============================================================================

from __future__ import annotations
import os
import numpy as np
import pandas as pd
from typing import Any, Optional, Dict

from .base import LikelihoodBase
from axon.core.cosmology import luminosity_distance


class PantheonLikelihood(LikelihoodBase):
    """
    Likelihood Pantheon+ simple.
    """

    def __init__(self):
        self._z = None
        self._mb = None
        self._dmb = None

    def set_data(self, data: Any) -> None:
        """Recibe un DataFrame con columnas [z, mb, dmb]."""
        if isinstance(data, pd.DataFrame):
            # Validar columnas
            if not {'z', 'mb', 'dmb'}.issubset(data.columns):
                 # Intentar mapeo si vienen con nombres distintos
                 # El controller ya debería haber normalizado, pero por seguridad:
                 if 'zcmb' in data.columns: data['z'] = data['zcmb']
                 if 'mu' in data.columns: data['mb'] = data['mu']
                 if 'mu_err' in data.columns: data['dmb'] = data['mu_err']
            
            # Filtrar datos malos
            mask = (data['z'] > 0.01)
            clean_data = data[mask]
            
            self._z = clean_data['z'].values
            self._mb = clean_data['mb'].values
            self._dmb = clean_data['dmb'].values
        else:
            raise ValueError("PantheonLikelihood espera un pandas DataFrame.")

    def loglike(self, provider, theta: Optional[Dict[str, float]] = None) -> float:
        if self._z is None:
            return 0.0
            
        # 1. Obtener distancias de luminosidad teóricas
        # provider debe tener método get_background(z) -> {'DA': ..., 'H': ...}
        # Ojo: CAMB da DA (Angular), y DL = DA * (1+z)^2
        results = provider.get_background(self._z)
        da = results['DA']
        dl = da * (1.0 + self._z)**2
        
        # 2. Calcular módulo de distancia teórico
        # mu = 5 log10(dL) + 25
        # dL en Mpc
        mu_th = 5.0 * np.log10(dl) + 25.0
        
        # 3. Marginalización analítica de M (Magnitud absoluta)
        # diff = mu_obs - mu_th (donde mu_obs es mb)
        # chi2 = sum( (mb - mu_th - M)^2 / sigma^2 )
        # Minimizando respecto a M analíticamente:
        # M_best = sum((mb - mu_th)/sigma^2) / sum(1/sigma^2)
        
        diff = self._mb - mu_th
        inv_var = 1.0 / self._dmb**2
        
        wt_sum = np.sum(inv_var)
        wt_diff = np.sum(diff * inv_var)
        M_best = wt_diff / wt_sum
        
        chi2 = np.sum( (diff - M_best)**2 * inv_var )
        
        return -0.5 * chi2
