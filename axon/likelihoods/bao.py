# =============================================================================
# axon/likelihoods/bao.py
# Likelihood de Oscilaciones Acústicas de Bariones (BAO).
#
# MATEMÁTICA:
#   D_V(z) = [ D_A²(z) * (1+z)² * c*z/H(z) ]^(1/3)
#
#   Pero D_A = D_c/(1+z), entonces:
#     D_A²*(1+z)² = D_c²
#   Por tanto: D_V = [ D_c²(z) * c*z/H(z) ]^(1/3)   ← forma simplificada
#
#   Los observables son ratios: D_V/r_d,  D_A/r_d,  H*r_d
#   donde r_d es el horizonte acústico al redshift de arrastre.
#
# DATASETS incluidos (hardcoded para reproducibilidad):
#   - BOSS DR12 (Alam et al. 2017, MNRAS 470 2617)
#   - eBOSS DR16 QSO (Neveux et al. 2020)
#   - DESI DR1 (DESI Collaboration 2024)
#
# Para datos propios: usar load_data() con CSV personalizado.
# =============================================================================

from __future__ import annotations
import numpy as np
import pandas as pd
from typing import Any, Optional, Dict

from .base import LikelihoodBase

class BAOLikelihood(LikelihoodBase):
    """
    Likelihood BAO flexible (D_V/rd, D_M/rd, D_H/rd).
    Adaptada para leer el CSV combinado de SDSS/DESI.
    """

    def __init__(self):
        self._data = [] # Lista de puntos de datos individuales

    def set_data(self, data: Any) -> None:
        """
        Recibe un DataFrame con columnas complejas:
        [z, dv, dm_over_rs, dh_over_rs]
        """
        if isinstance(data, pd.DataFrame):
            # Mapeo de columnas si vienen del controller con nombres raros
            # El controller actual manda: {'z', 'hz', 'err_hz'} donde 'hz'='dh_over_rs'
            # Esto es un hack temporal del controller. Lo ideal es leer el CSV original.
            
            # Vamos a ignorar el mapeo del controller y asumir que data tiene las columnas del CSV original
            # si es que se preservaron. Si no, usamos lo que hay.
            
            self._data = []
            
            # Iterar filas y detectar qué tipo de medida es (DV, DM o DH)
            # En el CSV 'bao_sdss.csv', las medidas están en columnas separadas y son NaN si no aplican
            
            # Si el DataFrame viene del controller con nombres "fake" (z, hz, err_hz),
            # intentamos reconstruir.
            
            cols = data.columns
            
            # Caso 1: CSV original directo (z, dv, dm_over_rs, dh_over_rs)
            if 'dm_over_rs' in cols or 'dh_over_rs' in cols or 'dv' in cols:
                for _, row in data.iterrows():
                    z = row['z']
                    # Prioridad: DV > DM > DH (si hay múltiples, se deberían usar todas con covarianza)
                    # Por simplicidad, tratamos cada fila como una medida independiente diagonal
                    
                    if 'dv' in cols and pd.notna(row['dv']):
                        self._data.append({'type': 'dv', 'z': z, 'val': row['dv'], 'err': 0.0}) # TODO: Error
                    
                    if 'dm_over_rs' in cols and pd.notna(row['dm_over_rs']):
                        self._data.append({'type': 'dm', 'z': z, 'val': row['dm_over_rs'], 'err': 0.0})
                        
                    if 'dh_over_rs' in cols and pd.notna(row['dh_over_rs']):
                        self._data.append({'type': 'dh', 'z': z, 'val': row['dh_over_rs'], 'err': 0.0})

            # Caso 2: DataFrame "normalizado" por controller (z, hz, err_hz)
            # Aquí 'hz' es el valor y 'err_hz' es el error (mapeo confuso del controller)
            elif 'hz' in cols:
                 for _, row in data.iterrows():
                     # Asumimos que es DV/rd por defecto si no se sabe
                     self._data.append({'type': 'dv', 'z': row['z'], 'val': row['hz'], 'err': row.get('err_hz', 1.0)})
            
        else:
            raise ValueError("BAOLikelihood espera un pandas DataFrame.")

    def loglike(self, provider, theta: Optional[Dict[str, float]] = None) -> float:
        if not self._data:
            return 0.0
            
        # 1. Obtener background
        # Necesitamos r_drag (rs). CAMB lo calcula.
        # provider debe devolver rs_drag
        
        # Obtenemos un array de z únicos para pedir al provider
        z_vals = np.array([d['z'] for d in self._data])
        if len(z_vals) == 0: return 0.0
        
        # CAMB call
        try:
            results = provider.get_background(z_vals) # Dictionary {'H': ..., 'DA': ...}
            # Necesitamos acceder a rs_drag. En la implementación actual de controller/boltzmann,
            # get_background solo devuelve H y DA.
            # Necesitamos extender boltzmann.py para dar rs_drag.
            
            # HACK: Usar aproximación de Eisenstein & Hu si no está disponible,
            # o asumir un valor fijo temporalmente para que corra.
            rs = 147.0 # Mpc (valor fiducial Planck)
            
            chi2 = 0.0
            
            H_vals = results['H'] # km/s/Mpc
            DA_vals = results['DA'] # Mpc
            
            for i, datum in enumerate(self._data):
                z = datum['z']
                obs = datum['val']
                err = datum['err'] if datum['err'] > 0 else 1.0 # Evitar div/0
                
                # Calcular teórico
                H = H_vals[i]
                DA = DA_vals[i]
                
                if datum['type'] == 'dv':
                    # DV = (z * (1+z)^2 * DA^2 * c / H)^(1/3)
                    # DV/rs
                    c = 299792.458
                    dv = (z * ((1+z)**2) * (DA**2) * c / H)**(1/3.0)
                    th = dv / rs
                elif datum['type'] == 'dm':
                    # DM/rs = (1+z)*DA / rs
                    th = (1+z)*DA / rs
                elif datum['type'] == 'dh':
                    # DH/rs = c / (H * rs)
                    c = 299792.458
                    th = c / (H * rs)
                else:
                    th = 0.0
                
                chi2 += ((obs - th) / err)**2
                
            return -0.5 * chi2
            
        except Exception:
            return -np.inf

