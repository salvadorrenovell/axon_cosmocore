# =============================================================================
# axon/stats/mcmc_diagnostics.py
#
# Diagnósticos de convergencia para cadenas MCMC.
# =============================================================================

import numpy as np

def acceptance_ratio(sampler) -> float:
    """Calcula la fracción de aceptación media de los walkers."""
    if hasattr(sampler, "acceptance_fraction"):
        return float(np.mean(sampler.acceptance_fraction))
    return 0.0

def autocorrelation_time(sampler):
    """
    Estima el tiempo de autocorrelación integrado (tau).
    Devuelve la media sobre todos los parámetros.
    """
    try:
        tau = sampler.get_autocorr_time(quiet=True)
        return float(np.mean(tau))
    except Exception:
        return np.nan

def gelman_rubin(chain):
    """
    Calcula el estadístico R-hat de Gelman-Rubin.
    
    Parameters
    ----------
    chain : array_like (n_walkers, n_steps, n_params)
    
    Returns
    -------
    r_hat : array_like (n_params,)
    """
    m, n, p = chain.shape
    
    # Medias de cada cadena
    chain_means = np.mean(chain, axis=1) # (m, p)
    # Media global
    global_mean = np.mean(chain_means, axis=0) # (p,)
    
    # Varianza entre cadenas (Between-chain variance B)
    B = (n / (m - 1)) * np.sum((chain_means - global_mean)**2, axis=0)
    
    # Varianza dentro de cadenas (Within-chain variance W)
    chain_vars = np.var(chain, axis=1, ddof=1) # (m, p)
    W = np.mean(chain_vars, axis=0)
    
    # Varianza marginal posterior estimada (V_hat)
    V_hat = ((n - 1) / n) * W + (1 / n) * B
    
    # R-hat
    R_hat = np.sqrt(V_hat / W)
    
    return R_hat
