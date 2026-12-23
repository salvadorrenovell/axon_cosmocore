# =============================================================================
# axon/stats/bayes.py
#
# Herramientas de Inferencia Bayesiana.
# Cálculo de Evidencia, Criterios de Información (AIC/BIC) y comparación de modelos.
# =============================================================================

import numpy as np

from scipy.special import logsumexp


def log_evidence(loglikes, *, log_prior_over_proposal=None, prior_draws=False):
    """Importance estimate. Both prior and proposal must be normalized.

    Supply a log density ratio per sample, or explicitly declare prior draws.
    Additive likelihood constants must match across models for ratios.
    """
    if (log_prior_over_proposal is None) != prior_draws:
        raise ValueError("Specify prior_draws=True or log_prior_over_proposal")
    y = np.asarray(loglikes, dtype=float)
    if y.ndim != 1 or not y.size or np.isnan(y).any() or np.isposinf(y).any():
        raise ValueError("Invalid log likelihoods")
    if not prior_draws:
        r = np.asarray(log_prior_over_proposal, dtype=float)
        if r.shape != y.shape or np.isnan(r).any() or np.isposinf(r).any():
            raise ValueError("Invalid density ratios")
        y = y + r
    if not np.isfinite(y).any():
        raise ValueError("No proposal in posterior support")
    return float(logsumexp(y) - np.log(len(y)))


def cpl_volume(w, wa):
    """Area of a rectangular uniform prior after conditioning on w+wa < 0."""
    a,b=w
    c,d=wa
    if not (a<b and c<d):
        raise ValueError("Invalid CPL rectangle")
    def primitive(t):
        return 0.5*(max(t-c,0)**2-max(t-d,0)**2)
    area=primitive(-a)-primitive(-b)
    if area<=0:
        raise ValueError("Empty CPL prior")
    return area


def dic(loglikes, n_params):
    """
    Deviance Information Criterion (DIC).
    DIC = -2 * log(L_mean) + 2 * p_D
    """
    mean_loglike = np.mean(loglikes)
    # p_D estimación efectiva de parámetros
    # D_bar = -2 * mean_loglike
    # D_hat = -2 * loglike(theta_mean) <- Necesitaríamos theta_mean
    # Aproximación simple:
    return -2.0 * mean_loglike + 2.0 * n_params

def bic(max_loglike, n_params, n_data):
    """
    Bayesian Information Criterion (BIC).
    BIC = k * ln(n) - 2 * ln(L_hat)
    """
    return n_params * np.log(n_data) - 2.0 * max_loglike

def aic(max_loglike, n_params):
    """
    Akaike Information Criterion (AIC).
    AIC = 2k - 2ln(L_hat)
    """
    return 2.0 * n_params - 2.0 * max_loglike

def information_table(loglikes, dimensions, n_nominal):
    """Report differences on common data. BIC uses a nominal count."""
    if not loglikes or set(loglikes) != set(dimensions) or n_nominal <= 1:
        raise ValueError("Incompatible model entries")
    if not np.isfinite(list(loglikes.values())).all():
        raise ValueError("Nonfinite fit")
    if any(not isinstance(k,int) or k <= 0 for k in dimensions.values()):
        raise ValueError("Invalid parameter count")
    table = {m: dict(k=dimensions[m], loglike=v, minus2logL=-2*v,
                     AIC=aic(v,dimensions[m]), BIC=bic(v,dimensions[m],n_nominal))
             for m,v in loglikes.items()}
    for key in ('minus2logL','AIC','BIC'):
        best = min(r[key] for r in table.values())
        for r in table.values():
            r['delta_'+key] = r[key]-best
    return table