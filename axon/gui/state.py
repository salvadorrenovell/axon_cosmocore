# =============================================================================
# axon/gui/state.py
#
# Modelo de Estado (State Management)
# Almacena toda la información reactiva de la aplicación para desacoplar
# los widgets de los datos.
# =============================================================================

from dataclasses import dataclass, field
from typing import List, Dict, Optional
import pandas as pd

@dataclass
class AppState:
    # Configuración de UI
    language: str = "es"
    theme: str = "dark"
    
    # Configuración Científica
    model_name: str = "LCDM"
    sampler_type: str = "emcee"
    n_walkers: int = 32
    n_steps: int = 1000
    n_burn: int = 200
    n_live: int = 300  # Nested Sampling
    
    # Selección de Datos
    use_snia: bool = True
    use_bao: bool = True
    use_h0: bool = False
    
    # Datos cargados (DataFrames)
    df_snia: Optional[pd.DataFrame] = None
    df_bao: Optional[pd.DataFrame] = None
    
    # Resultados
    last_results: Optional[Dict] = None
    
    # Flags de UI
    is_busy: bool = False
    progress_value: int = 0
    status_message: str = "Listo."
    
    def reset_results(self):
        self.last_results = None
        self.progress_value = 0
        self.status_message = "Resultados limpiados."
