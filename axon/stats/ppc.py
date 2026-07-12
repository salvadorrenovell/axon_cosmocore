# =============================================================================
# axon/stats/ppc.py
#
# Posterior Predictive Checks (PPC) y métricas de tensión entre datasets.
#
# PPC: Genera datos sintéticos a partir del posterior y compara con observados.
# Si el modelo describe bien los datos, las observaciones deben ser "típicas"
# dentro de la distribución predictiva.
#
# MÉTRICAS DE TENSIÓN:
#   1. Tensión gaussiana: |μ₁ - μ₂| / sqrt(σ₁² + σ₂²)
#   2. Evidence ratio (Bayesian model comparison)
#   3. Q_DMAP (Raveri & Hu 2019): tensión basada en diferencia de posteriors
#   4. Index of inconsistency (Marshall et al. 2006)
# =============================================================================

from __future__ import annotations
import warnings
import numpy as np
from typing import Callable, Dict, List, Optional, Tuple


# ── Posterior Predictive Check ────────────────────────────────────────────────

def posterior_predictive_check(
    flat_samples:    np.ndarray,
    param_names:     List[str],
    data_obs:        np.ndarray,
    predict_func:    Callable,
    n_ppc:           int = 500,
    quantiles:       List[float] = [0.025, 0.16, 0.50, 0.84, 0.975],
    seed:            int = 42,
) -> Dict:
    """
    Genera la distribución predictiva posterior p(y_rep | y_obs).

    Para cada muestra del posterior θ_i, genera y_rep ~ p(y | θ_i).
    Compara la distribución de y_rep con y_obs mediante estadísticos T(y).

    Parameters
    ----------
    flat_samples : (N, ndim) — muestras del posterior
    param_names  : lista de nombres
    data_obs     : array de datos observados (e.g., mu_obs para SNIa)
    predict_func : función que, dado dict de params, devuelve predicción del modelo
                   Firma: predict_func(params_dict) → ndarray de misma forma que data_obs
    n_ppc        : número de muestras del posterior a usar para PPC
    quantiles    : cuantiles de la distribución predictiva

    Returns
    -------
    dict con:
      'y_rep'        : (n_ppc, n_data) replicas
      'ppc_mean'     : media de y_rep por punto de dato
      'ppc_quantiles': dict cuantil → array(n_data)
      'p_value_mean' : fracción de réplicas con media > media observada
      'p_value_std'  : p-value para la desviación estándar
      't_obs_mean'   : estadístico T(y_obs) — media global
      't_rep_mean'   : T(y_rep) para cada réplica
    """
    rng     = np.random.default_rng(seed)
    N       = len(flat_samples)
    n_ppc   = min(n_ppc, N)
    idx     = rng.choice(N, size=n_ppc, replace=False)
    samples = flat_samples[idx]

    y_rep_list = []
    failed     = 0

    for i in range(n_ppc):
        params = dict(zip(param_names, samples[i]))
        try:
            y_pred = np.asarray(predict_func(params), dtype=float)
            if np.all(np.isfinite(y_pred)) and y_pred.shape == data_obs.shape:
                y_rep_list.append(y_pred)
            else:
                failed += 1
        except Exception:
            failed += 1

    if failed > 0:
        warnings.warn(
            f"[PPC] {failed}/{n_ppc} predicciones fallaron o devolvieron NaN.",
            UserWarning,
        )

    if len(y_rep_list) == 0:
        raise RuntimeError("Ninguna predicción PPC tuvo éxito. Verificar predict_func.")

    y_rep = np.array(y_rep_list)   # (n_ppc_valid, n_data)
    n_ppc_valid = y_rep.shape[0]

    # Estadísticos T(y)
    t_obs_mean = float(np.mean(data_obs))
    t_obs_std  = float(np.std(data_obs))
    t_rep_mean = y_rep.mean(axis=1)     # (n_ppc_valid,)
    t_rep_std  = y_rep.std(axis=1)

    # p-values bayesianos
    p_val_mean = float(np.mean(t_rep_mean > t_obs_mean))
    p_val_std  = float(np.mean(t_rep_std  > t_obs_std))

    # Distribución predictiva por punto
    ppc_mean = y_rep.mean(axis=0)
    ppc_q    = {f"q{int(q*100)}": np.quantile(y_rep, q, axis=0) for q in quantiles}

    return {
        "y_rep":           y_rep,
        "ppc_mean":        ppc_mean,
        "ppc_quantiles":   ppc_q,
        "p_value_mean":    p_val_mean,
        "p_value_std":     p_val_std,
        "t_obs_mean":      t_obs_mean,
        "t_rep_mean":      t_rep_mean,
        "t_rep_std":       t_rep_std,
        "n_ppc_used":      n_ppc_valid,
    }


# ── Tensión gaussiana simple ───────────────────────────────────────────────────

def gaussian_tension(
    mean1: float, sigma1: float,
    mean2: float, sigma2: float,
    name1: str = "Dataset 1",
    name2: str = "Dataset 2",
    param:  str = "parámetro",
) -> Dict:
    """
    Tensión gaussiana entre dos mediciones independientes del mismo parámetro.

    T = |μ₁ - μ₂| / sqrt(σ₁² + σ₂²)

    Interpretación aproximada:
      T < 1σ : consistentes
      1-2σ   : tensión leve
      2-3σ   : tensión moderada (merece atención)
      > 3σ   : tensión significativa (posible física nueva o sistemáticas)
    """
    delta  = mean1 - mean2
    sigma_comb = np.sqrt(sigma1**2 + sigma2**2)
    T      = abs(delta) / sigma_comb

    # p-value de dos colas (asumiendo gaussiano)
    from scipy.stats import norm
    p_value_2tail = float(2.0 * (1.0 - norm.cdf(T)))

    # Interpretación
    if T < 1.0:
        interpretation = "consistente"
    elif T < 2.0:
        interpretation = "tensión leve"
    elif T < 3.0:
        interpretation = "tensión moderada"
    elif T < 5.0:
        interpretation = "tensión significativa"
    else:
        interpretation = "tensión severa"

    return {
        "param":          param,
        "dataset1":       name1,
        "dataset2":       name2,
        "mean1":          float(mean1),
        "sigma1":         float(sigma1),
        "mean2":          float(mean2),
        "sigma2":         float(sigma2),
        "delta":          float(delta),
        "tension_sigma":  float(T),
        "p_value_2tail":  p_value_2tail,
        "interpretation": interpretation,
    }


# ── Tensión Q_DMAP (Raveri & Hu 2019) ─────────────────────────────────────────

def q_dmap_tension(
    map1:      np.ndarray,
    map2:      np.ndarray,
    cov1:      np.ndarray,
    cov2:      np.ndarray,
    param_names: List[str],
) -> Dict:
    """
    Estadístico Q_DMAP para medir tensión entre dos análisis con parámetros compartidos.

    Q_DMAP = (θ̂₁ - θ̂₂)ᵀ (C₁ + C₂)⁻¹ (θ̂₁ - θ̂₂)

    Bajo la hipótesis nula (consistencia), Q_DMAP ~ χ²(n_params).

    Ref: Raveri & Hu (2019) PhRvD 99, 043506

    Parameters
    ----------
    map1, map2 : vectores MAP de los dos análisis
    cov1, cov2 : matrices de covarianza de los posteriors
    param_names: nombres de parámetros

    Returns
    -------
    dict con Q_DMAP, p_value, n_sigma_equivalent, chi2_red
    """
    from scipy.stats import chi2 as chi2_dist

    ndim   = len(param_names)
    delta  = map1 - map2
    C_sum  = cov1 + cov2

    try:
        C_inv = np.linalg.solve(C_sum, np.eye(ndim))
    except np.linalg.LinAlgError:
        return {"error": "Matriz de covarianza singular."}

    Q = float(delta @ C_inv @ delta)
    p_value = float(1.0 - chi2_dist.cdf(Q, df=ndim))

    # Equivalente en sigma (prob de cola de distribución normal)
    from scipy.stats import norm
    n_sigma = float(norm.ppf(1.0 - p_value / 2.0)) if p_value > 0 else np.inf

    chi2_red = Q / ndim

    if p_value > 0.05:
        interpretation = "consistentes (p > 0.05)"
    elif p_value > 0.01:
        interpretation = "tensión moderada (0.01 < p < 0.05)"
    else:
        interpretation = "tensión significativa (p < 0.01)"

    return {
        "Q_DMAP":         Q,
        "n_params":       ndim,
        "chi2_red":       chi2_red,
        "p_value":        p_value,
        "n_sigma":        n_sigma,
        "interpretation": interpretation,
    }


# ── Índice de inconsistencia (Marshall et al. 2006) ───────────────────────────

def index_of_inconsistency(
    flat_samples1: np.ndarray,
    flat_samples2: np.ndarray,
    param_names:   List[str],
) -> Dict:
    """
    Índice de inconsistencia I basado en el solapamiento de los posteriors.

    I = 1 - ∫ min(p1(θ), p2(θ)) dθ
    I = 0 → posteriors idénticos (consistencia perfecta)
    I = 1 → sin solapamiento (inconsistencia máxima)

    Aproximación: KDE 1D para cada parámetro, integración numérica.

    Returns dict con I por parámetro + I_max (el peor caso).
    """
    from scipy.stats import gaussian_kde

    ndim = len(param_names)
    I_dict = {}

    for i, name in enumerate(param_names):
        x1 = flat_samples1[:, i]
        x2 = flat_samples2[:, i]

        lo = min(x1.min(), x2.min())
        hi = max(x1.max(), x2.max())

        if lo >= hi:
            I_dict[name] = 0.0
            continue

        grid = np.linspace(lo, hi, 2000)
        dx   = grid[1] - grid[0]

        try:
            kde1 = gaussian_kde(x1)
            kde2 = gaussian_kde(x2)
            p1   = kde1(grid)
            p2   = kde2(grid)
            # Normalizar
            p1  /= (p1.sum() * dx)
            p2  /= (p2.sum() * dx)
            overlap = float(np.minimum(p1, p2).sum() * dx)
            I_dict[name] = float(1.0 - overlap)
        except Exception:
            I_dict[name] = np.nan

    finite_vals = [v for v in I_dict.values() if np.isfinite(v)]
    I_max = max(finite_vals) if finite_vals else np.nan

    return {
        "I_by_param": I_dict,
        "I_max":      float(I_max),
        "I_mean":     float(np.mean(finite_vals)) if finite_vals else np.nan,
        "param_names": param_names,
    }


# ── Resumen de tensiones para múltiples datasets ──────────────────────────────

def tension_report(tensions: List[Dict]) -> None:
    """Imprime un resumen tabular de tensiones entre datasets."""
    print("\n" + "=" * 72)
    print(f"{'INFORME DE TENSIONES ENTRE DATASETS':^72}")
    print("=" * 72)
    print(f"{'Parámetro':<12} {'Dataset 1':<14} {'Dataset 2':<14} "
          f"{'Δμ':>8} {'T [σ]':>7} {'Interpretación':<20}")
    print("-" * 72)

    for t in tensions:
        print(
            f"{t.get('param','?'):<12} "
            f"{t.get('dataset1','?'):<14} "
            f"{t.get('dataset2','?'):<14} "
            f"{t.get('delta', 0):>+8.3f} "
            f"{t.get('tension_sigma', 0):>7.2f} "
            f"{t.get('interpretation',''):<20}"
        )

    print("=" * 72 + "\n")
