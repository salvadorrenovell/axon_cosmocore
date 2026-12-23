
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
        
        from axon.pipeline.precision import pack, specification, ORDER
        limits, _ = specification(self.lkl)
        lmax = max(limits)
        if provider.results is None:
            raise RuntimeError("CAMB results required")
        cls = provider.results.get_lensed_scalar_cls(
            lmax=lmax, CMB_unit="muK", raw_cl=True)
        spectra = dict(zip(ORDER[:4], cls.T))
        vector = pack(self.lkl, spectra, {} if theta is None else theta)
        value = float(np.asarray(self.lkl(vector)).item())
        if not np.isfinite(value) or value <= -1.e29:
            raise ValueError("Invalid Planck likelihood")
        return value
