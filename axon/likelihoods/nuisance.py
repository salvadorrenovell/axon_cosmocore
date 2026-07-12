from dataclasses import dataclass
from typing import Optional, Dict, Tuple, Any
import numpy as np

@dataclass
class NuisanceParam:
    name: str
    prior_type: str  # 'uniform', 'gaussian'
    bounds: Optional[Tuple[float, float]] = None
    mean: float = 0.0
    std: float = 1.0

class NuisanceManager:
    def __init__(self):
        self.params: Dict[str, NuisanceParam] = {}
    
    def add_param(self, name: str, prior_type: str, bounds: Optional[Tuple[float, float]] = None, mean: float = 0.0, std: float = 1.0):
        self.params[name] = NuisanceParam(name, prior_type, bounds, mean, std)
        
    def get_names(self) -> list:
        return list(self.params.keys())
        
    def get_bounds(self) -> Dict[str, Tuple[float, float]]:
        b = {}
        for name, p in self.params.items():
            if p.prior_type == 'uniform' and p.bounds:
                b[name] = p.bounds
            elif p.prior_type == 'gaussian':
                if p.bounds:
                    b[name] = p.bounds
                else:
                    b[name] = (p.mean - 5*p.std, p.mean + 5*p.std)
        return b
        
    def logprior(self, param_values: Dict[str, float]) -> float:
        lp = 0.0
        for name, p in self.params.items():
            val = param_values.get(name)
            if val is None:
                continue
                
            if p.prior_type == 'uniform':
                if p.bounds:
                    if not (p.bounds[0] <= val <= p.bounds[1]):
                        return -np.inf
            elif p.prior_type == 'gaussian':
                lp += -0.5 * ((val - p.mean) / p.std)**2
                if p.bounds:
                    if not (p.bounds[0] <= val <= p.bounds[1]):
                        return -np.inf
        return lp
