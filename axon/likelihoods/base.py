from abc import ABC, abstractmethod
from typing import Any, Optional, Dict

class LikelihoodBase(ABC):
    @abstractmethod
    def set_data(self, data: Any) -> None:
        ...

    @abstractmethod
    def loglike(self, provider, theta: Optional[Dict[str, float]] = None) -> float:
        ...

# Alias for compatibility
Likelihood = LikelihoodBase
