
import os
import numpy as np
from typing import Dict, Any, Optional
from .base import Likelihood

# GLOBAL CACHE for clik objects (Singleton Pattern per Process)
# This prevents "clik already initialized" errors when using multiprocessing.
_CLIK_CACHE = {}

class PlanckClikLikelihood(Likelihood):
    """
    Wrapper for the Official Planck Likelihood Code (clik).
    Requires 'clik' python module to be installed and 'path_to_clik' folder.
    """
    def __init__(self, clik_file: str):
        self.clik_file = clik_file
        self.lkl = None
        self._param_names = []
        
        if not os.path.exists(clik_file):
            print(f"WARNING: Planck clik file not found at {clik_file}")
            return
            
        try:
            import clik
            # Check Global Cache first
            if clik_file in _CLIK_CACHE:
                self.lkl = _CLIK_CACHE[clik_file]
            else:
                self.lkl = clik.clik(clik_file)
                _CLIK_CACHE[clik_file] = self.lkl
                print(f"PlanckClik initialized (NEW): {clik_file}")

            self._param_names = list(self.lkl.get_extra_parameter_names())
        except ImportError:
            print("ERROR: 'clik' python module not found. Cannot use PlanckClikLikelihood.")
        except Exception as e:
            print(f"ERROR loading clik file: {e}")

    def __del__(self):
        self.lkl = None

    def __getstate__(self):
        state = self.__dict__.copy()
        state['lkl'] = None 
        return state

    def __setstate__(self, state):
        self.__dict__.update(state)
        if self.clik_file and os.path.exists(self.clik_file):
            try:
                import clik
                if self.clik_file in _CLIK_CACHE:
                    self.lkl = _CLIK_CACHE[self.clik_file]
                else:
                    self.lkl = clik.clik(self.clik_file)
                    _CLIK_CACHE[self.clik_file] = self.lkl
            except ImportError:
                print("ERROR: 'clik' module missing in worker process.")
                self.lkl = None
            except Exception as e:
                print(f"ERROR re-initializing clik in worker: {e}")
                self.lkl = None

    def set_data(self, data: Any) -> None:
        pass

    def loglike(self, provider, theta: Optional[Dict[str, float]] = None) -> float:
        if self.lkl is None:
            return -np.inf
        
        # 1. Obtener espectro de potencias del provider (CAMB)
        # Necesitamos Cls en microK^2
        # El provider debe tener un método get_cmb_cls()
        try:
            cls = provider.get_cmb_power_spectra(lmax=2500) # l, tt, te, ee, bb
            
            # Planck clik espera un vector plano con (TT, EE, BB, TE, TB, EB) o similar dependiendo del archivo
            # Esto es complejo porque depende de qué likelihood sea (TTTEEE, lowl, etc.)
            # Por simplicidad en esta migración, asumimos que provider nos da lo que clik pide
            # O mejor, pasamos el vector Cls si logramos formatearlo
            
            # TODO: Lógica de mapeo exacta entre CAMB Cls y Clik inputs
            # Esta parte requiere refinamiento con documentación de Planck
            
            return -np.inf # Placeholder hasta resolver el mapeo exacto
            
        except Exception:
            return -np.inf
