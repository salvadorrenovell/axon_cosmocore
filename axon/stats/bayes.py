# =============================================================================
# axon/stats/bayes.py
#
# Herramientas de Inferencia Bayesiana.
# Cálculo de Evidencia, Criterios de Información (AIC/BIC) y comparación de modelos.
# =============================================================================

import numpy as np

def log_evidence(loglikes):
    """
    Estimación simple de la evidencia logarítmica (ln Z) usando el método de
    media armónica (Harmonic Mean Estimator).
    NOTA: Este método es conocido por ser inestable numéricamente, pero sirve
    como primera aproximación rápida. Para precisión real, usar Nested Sampling.
    """
    if not loglikes:
        return 0.0
    # Evidencia ~ <L> (media de likelihoods, no loglikes)
    # ln(Z) = ln(mean(exp(loglikes)))
    # Usamos logsumexp para estabilidad
    return float(np.logaddexp.reduce(loglikes) - np.log(len(loglikes)))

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
