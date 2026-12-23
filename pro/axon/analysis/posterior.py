# =============================================================================
# axon/analysis/posterior.py
#
# Análisis de distribuciones posteriores: MAP, intervalos de credibilidad,
# correlaciones, tensiones entre parámetros, comparación de modelos.
#
# IMPLEMENTACIÓN PROPIA (sin dependencia de arviz para el núcleo):
#   - scipy para optimización MAP
#   - numpy para estadísticas de orden
#   - Kernel Density Estimation (KDE) para posteriors suavizados
# =============================================================================

from __future__ import annotations
import numpy as np
import scipy.optimize as opt
import scipy.stats as stats
from typing import Sequence, Callable, Dict, List, Optional, Tuple


# ── Estimación MAP ─────────────────────────────────────────────────────────────

def map_estimate(
    flat_samples: np.ndarray,
    log_prob:     np.ndarray,
) -> Tuple[np.ndarray, float]:
    """
    Estimación de máxima a posteriori (MAP) directa desde muestras.

    Devuelve la muestra con mayor log-probabilidad posterior.
    Esto es un MAP aproximado (exactitud limitada por la resolución del muestreo).

    Parameters
    ----------
    flat_samples : (N, ndim)
    log_prob     : (N,)

    Returns
    -------
    (theta_map, logp_map)
    """
    idx      = np.argmax(log_prob)
    theta_map = flat_samples[idx].copy()
    return theta_map, float(log_prob[idx])


def map_optimize(
    neg_log_posterior: Callable,
    theta_init:        np.ndarray,
    bounds:            Optional[List[Tuple[float, float]]] = None,
    method:            str = "Nelder-Mead",
) -> Dict:
    """
    MAP refinado vía optimización numérica desde punto inicial.

    Usa scipy.optimize.minimize con el método especificado.
    Para posteriors multimodales, correr múltiples inicializaciones.

    Parameters
    ----------
    neg_log_posterior : función que devuelve -ln(posterior)
    theta_init        : punto inicial (e.g. MAP aproximado de muestras)
    bounds            : [(low, high), ...] — requerido para L-BFGS-B
    method            : 'Nelder-Mead', 'L-BFGS-B', 'Powell'

    Returns
    -------
    dict con 'theta_map', 'logp_map', 'success', 'message'
    """
    result = opt.minimize(
        neg_log_posterior,
        theta_init,
        method=method,
        bounds=bounds if method != "Nelder-Mead" else None,
        options={"maxiter": 10_000, "fatol": 1e-8, "xatol": 1e-8}
        if method == "Nelder-Mead"
        else {"maxiter": 10_000, "ftol": 1e-10},
    )

    return {
        "theta_map":  result.x,
        "logp_map":   -float(result.fun),
        "success":    result.success,
        "message":    result.message,
        "n_evals":    result.nfev,
    }


# ── Estadísticas de orden ──────────────────────────────────────────────────────

def posterior_stats(
    flat_samples: np.ndarray,
    param_names:  List[str],
    quantiles:    Sequence[float] = (0.025, 0.16, 0.50, 0.84, 0.975),
) -> Dict:
    """
    Estadísticas completas del posterior marginal para cada parámetro.

    Incluye: media, mediana, moda KDE, desviación estándar, MAD,
    skewness, kurtosis, intervalos de credibilidad por cuantil e HDI.

    Returns
    -------
    dict[param_name] → dict de estadísticas
    """
    n_samples, n_params = flat_samples.shape
    assert len(param_names) == n_params

    result = {}
    for i, name in enumerate(param_names):
        x = flat_samples[:, i]

        # Moda vía KDE de Silverman
        mode_val = _kde_mode(x)

        # HDI 68% y 95%
        hdi_68 = _hdi(x, 0.68)
        hdi_95 = _hdi(x, 0.95)

        q_vals = np.quantile(x, quantiles)

        result[name] = {
            "mean":        float(x.mean()),
            "median":      float(np.median(x)),
            "mode_kde":    float(mode_val),
            "std":         float(x.std(ddof=1)),
            "mad":         float(np.median(np.abs(x - np.median(x)))),
            "skewness":    float(stats.skew(x)),
            "kurtosis":    float(stats.kurtosis(x)),
            "hdi_68":      hdi_68,
            "hdi_95":      hdi_95,
            **{f"q{int(q*100)}": float(q_vals[j]) for j, q in enumerate(quantiles)},
        }

    return result


def _kde_mode(x: np.ndarray, n_grid: int = 1024) -> float:
    """Estima la moda del posterior marginal vía KDE de Silverman."""
    if len(x) < 10:
        return float(np.median(x))

    lo, hi = x.min(), x.max()
    if lo == hi:
        return float(lo)

    bandwidth = 1.06 * x.std() * len(x) ** (-0.2)   # Silverman
    grid      = np.linspace(lo, hi, n_grid)
    kde_vals  = np.sum(
        np.exp(-0.5 * ((grid[:, np.newaxis] - x[np.newaxis, :]) / bandwidth) ** 2),
        axis=1,
    )
    return float(grid[np.argmax(kde_vals)])


def _hdi(x: np.ndarray, credibility: float) -> Tuple[float, float]:
    """Highest Density Interval para muestras 1D."""
    n      = len(x)
    s      = np.sort(x)
    width  = int(np.floor(credibility * n))
    if width >= n:
        return float(s[0]), float(s[-1])
    gaps = s[width:] - s[:n - width]
    idx  = np.argmin(gaps)
    return float(s[idx]), float(s[idx + width])


# ── Tensión entre parámetros ───────────────────────────────────────────────────

def parameter_tension(
    samples_a: np.ndarray,
    samples_b: np.ndarray,
    param_idx: int = 0,
    method:    str = "shift",
) -> Dict:
    """
    Calcula la tensión estadística entre dos conjuntos de muestras para
    un parámetro dado. Relevante para comparar, por ejemplo, H0 de
    Planck vs H0 de SH0ES.

    Métodos disponibles:
      'shift' : tensión gaussiana simple |μ1 - μ2| / sqrt(σ1² + σ2²)
      'overlap': fracción de solapamiento de posteriors 1D

    Parameters
    ----------
    samples_a, samples_b : muestras planas (N, ndim)
    param_idx            : índice del parámetro a comparar
    method               : 'shift' o 'overlap'

    Returns
    -------
    dict con tensión en sigmas y métricas auxiliares
    """
    xa = samples_a[:, param_idx]
    xb = samples_b[:, param_idx]

    mu_a, sig_a = xa.mean(), xa.std(ddof=1)
    mu_b, sig_b = xb.mean(), xb.std(ddof=1)

    tension_sigma = abs(mu_a - mu_b) / np.sqrt(sig_a**2 + sig_b**2)

    result = {
        "mean_a":  float(mu_a),
        "mean_b":  float(mu_b),
        "std_a":   float(sig_a),
        "std_b":   float(sig_b),
        "delta":   float(mu_a - mu_b),
        "tension_sigma": float(tension_sigma),
        "method":  method,
    }

    if method == "overlap":
        # Calcular solapamiento de KDE 1D
        lo  = min(xa.min(), xb.min())
        hi  = max(xa.max(), xb.max())
        grid = np.linspace(lo, hi, 2000)
        bw_a = 1.06 * sig_a * len(xa) ** (-0.2)
        bw_b = 1.06 * sig_b * len(xb) ** (-0.2)
        kde_a = np.mean(
            np.exp(-0.5 * ((grid[:, None] - xa[None, :]) / bw_a) ** 2), axis=1
        )
        kde_b = np.mean(
            np.exp(-0.5 * ((grid[:, None] - xb[None, :]) / bw_b) ** 2), axis=1
        )
        # Normalizar
        dx = grid[1] - grid[0]
        kde_a /= (kde_a.sum() * dx)
        kde_b /= (kde_b.sum() * dx)
        # Solapamiento = integral de min(p1, p2)
        overlap = float(np.minimum(kde_a, kde_b).sum() * dx)
        result["overlap_fraction"] = overlap

    return result


# ── Correlaciones posteriores ─────────────────────────────────────────────────

def posterior_correlations(
    flat_samples: np.ndarray,
    param_names:  List[str],
) -> Dict:
    """
    Calcula la matriz de correlación posterior y detecta degeneraciones.

    Returns dict con:
      'matrix'         : ndarray (ndim, ndim) — matriz de correlación
      'strong_pairs'   : list de (param_i, param_j, r) con |r| > 0.7
      'anticorrelated' : list de (param_i, param_j, r) con r < -0.5
    """
    corr_matrix = np.corrcoef(flat_samples.T)
    n_params    = len(param_names)

    strong_pairs    = []
    anticorrelated  = []

    for i in range(n_params):
        for j in range(i + 1, n_params):
            r = corr_matrix[i, j]
            if abs(r) > 0.7:
                strong_pairs.append((param_names[i], param_names[j], float(r)))
            if r < -0.5:
                anticorrelated.append((param_names[i], param_names[j], float(r)))

    # Ordenar por |r| descendente
    strong_pairs.sort(key=lambda x: -abs(x[2]))

    return {
        "matrix":        corr_matrix,
        "param_names":   param_names,
        "strong_pairs":  strong_pairs,
        "anticorrelated": anticorrelated,
    }


# ── Contornos 2D ──────────────────────────────────────────────────────────────

def credible_contours_2d(
    x: np.ndarray,
    y: np.ndarray,
    n_grid:  int = 128,
    levels:  Sequence[float] = (0.68, 0.95),
) -> Dict:
    """
    Calcula contornos de credibilidad 2D para un par de parámetros.
    Usa KDE 2D con ancho de banda de Scott.

    Returns dict con:
      'xi', 'yi' : grillas de evaluación
      'zi'       : densidad KDE normalizada
      'levels'   : niveles de densidad correspondientes a cada credibilidad
    """
    n    = len(x)
    xmin, xmax = x.min(), x.max()
    ymin, ymax = y.min(), y.max()

    xi = np.linspace(xmin, xmax, n_grid)
    yi = np.linspace(ymin, ymax, n_grid)
    Xi, Yi = np.meshgrid(xi, yi)

    # Ancho de banda de Scott
    bwx = 1.059 * x.std() * n ** (-0.2)
    bwy = 1.059 * y.std() * n ** (-0.2)

    # KDE 2D (vectorizado)
    dx = ((Xi.ravel()[:, None] - x[None, :]) / bwx) ** 2
    dy = ((Yi.ravel()[:, None] - y[None, :]) / bwy) ** 2
    zi = np.exp(-0.5 * (dx + dy)).mean(axis=1).reshape(n_grid, n_grid)

    # Calcular nivel de densidad para cada credibilidad
    # Ordenar densidades de mayor a menor y acumular
    zi_norm = zi / zi.sum()
    zi_flat = np.sort(zi_norm.ravel())[::-1]
    cumsum  = np.cumsum(zi_flat)

    level_vals = []
    for cred in levels:
        # Encontrar el umbral de densidad que encierra la fracción `cred`
        idx_thresh = np.searchsorted(cumsum, cred)
        idx_thresh = min(idx_thresh, len(zi_flat) - 1)
        level_vals.append(float(zi_norm.max() * zi_flat[idx_thresh] / zi_flat[0]))

    return {
        "xi":     xi,
        "yi":     yi,
        "zi":     zi,
        "zi_norm": zi_norm,
        "levels": level_vals,
        "credibilities": list(levels),
    }
