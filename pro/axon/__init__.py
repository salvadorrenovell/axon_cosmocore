"""Public API. Import the scientific stack only when requested."""
from importlib import import_module

__version__ = "2.7.0.dev1"
__author__ = "Salvador Renovell"
__license__ = "GPL-3.0-only"
_EXPORTS = {
    'AxonConfig':'config', 'SamplerConfig':'config', 'PhysicsConfig':'config',
    'PRIORS_FLAT':'priors', 'log_prior':'priors', 'CosmologyEngine':'core.cosmology',
    'LRUCache':'core.cache', 'AxonRunner':'pipeline.runner',
}
__all__ = list(_EXPORTS)


def __getattr__(name):
    if name not in _EXPORTS:
        raise AttributeError(name)
    value = getattr(import_module('.'+_EXPORTS[name],__name__), name)
    globals()[name] = value
    return value


def __dir__():
    return sorted(set(globals()).union(__all__))
