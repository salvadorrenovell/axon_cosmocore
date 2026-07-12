# =============================================================================
# axon/__init__.py
# API pública de AXON COSMOCORE
# =============================================================================

from axon.config   import AxonConfig, SamplerConfig, PhysicsConfig
from axon.priors   import PRIORS_FLAT, log_prior
from axon.core.cosmology import CosmologyEngine
from axon.core.cache     import LRUCache

# Pipeline: requiere emcee/dynesty (opcionales para tests básicos)
try:
    from axon.pipeline import AxonRunner
    _PIPELINE_AVAILABLE = True
except ImportError as _e:
    _PIPELINE_AVAILABLE = False
    import warnings
    warnings.warn(
        f"Pipeline no disponible (falta dependencia: {_e}). "
        "Instalar con: pip install emcee dynesty",
        ImportWarning, stacklevel=2
    )

__version__ = "2.0.0"
__author__  = "AXON COSMOCORE Team"

__all__ = [
    "AxonConfig", "SamplerConfig", "PhysicsConfig",
    "PRIORS_FLAT", "log_prior",
    "CosmologyEngine", "LRUCache",
]
if _PIPELINE_AVAILABLE:
    __all__.append("AxonRunner")
