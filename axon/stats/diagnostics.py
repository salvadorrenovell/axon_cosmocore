# =============================================================================
# axon/stats/diagnostics.py
#
# Diagnósticos de convergencia de cadenas MCMC.
#
# Implementaciones desde cero (sin dependencias de arviz para el núcleo)
# para garantizar corrección matemática exacta.
#
# DIAGNÓSTICOS IMPLEMENTADOS:
#   1. R̂ (Gelman-Rubin): convergencia entre cadenas
#   2. R̂ bulk / tail (Vehtari et al. 2021): versión robusta actual
#   3. ESS bulk / tail: tamaño efectivo de muestra
#   4. Monte Carlo Standard Error (MCSE)
#   5. Divergencias (para HMC/NUTS)
#   6. Resumen tabular completo
#
# REFERENCIA:
#   Gelman & Rubin (1992) Stat. Sci. 7, 457
#   Vehtari et al. (2021) Bayesian Analysis 16(2), 667
# =============================================================================

from __future__ import annotations
import warnings
import numpy as np
from typing import Dict, List, Optional, Tuple


# ── Gelman-Rubin clásico ──────────────────────────────────────────────────────

def gelman_rubin(chains: np.ndarray) -> np.ndarray:
    """
    Calcula el estadístico R̂ de Gelman-Rubin para diagnóstico de convergencia.

    Parámetros
    ----------
    chains : ndarray de forma (n_chains, n_steps, n_params)
        Cadenas MCMC. Se requieren ≥ 2 cadenas.

    Returns
    -------
    r_hat : ndarray de forma (n_params,)
        R̂ por parámetro. Valores < 1.01 indican convergencia aceptable.
        Valores > 1.1 indican no convergencia.

    MATEMÁTICA:
        Dada M cadenas de longitud N:
          B = (N / (M-1)) * Σ_m (θ̄_m - θ̄)²      # varianza entre cadenas
          W = (1/M) * Σ_m s²_m                     # varianza intra-cadena
          V̂ar = ((N-1)/N)*W + (1 + 1/N)*B/N        # estimador varianza marginal
          R̂ = sqrt(V̂ar / W)
    """
    chains = np.asarray(chains, dtype=float)

    if chains.ndim == 2:
        # (n_steps, n_params) → añadir dimensión de cadenas
        chains = chains[np.newaxis, :, :]

    if chains.ndim != 3:
        raise ValueError(
            f"chains debe tener forma (n_chains, n_steps, n_params), "
            f"recibido shape={chains.shape}"
        )

    n_chains, n_steps, n_params = chains.shape

    if n_chains < 2:
        warnings.warn(
            "R̂ requiere ≥ 2 cadenas. Con 1 cadena devuelve NaN.",
            UserWarning
        )
        return np.full(n_params, np.nan)

    if n_steps < 4:
        warnings.warn(
            f"n_steps={n_steps} muy pequeño para R̂ significativo.",
            UserWarning
        )

    N = n_steps
    M = n_chains

    # Media por cadena: shape (n_chains, n_params)
    chain_means = chains.mean(axis=1)

    # Media global: shape (n_params,)
    grand_mean = chain_means.mean(axis=0)

    # B: varianza entre cadenas (escalada × N)
    B = N / (M - 1) * np.sum((chain_means - grand_mean) ** 2, axis=0)

    # W: varianza intra-cadena (media de varianzas de cada cadena)
    # Usamos ddof=1 (varianza muestral corregida)
    chain_vars = chains.var(axis=1, ddof=1)          # (n_chains, n_params)
    W = chain_vars.mean(axis=0)                       # (n_params,)

    # Estimador de varianza marginal
    var_hat = ((N - 1) / N) * W + (1.0 + 1.0 / M) * B / N

    # R̂ — proteger contra W ≈ 0 (parámetros no identificados)
    with np.errstate(invalid="ignore", divide="ignore"):
        r_hat = np.where(W > 0, np.sqrt(var_hat / W), np.nan)

    return r_hat


# ── R̂ robusto (Vehtari et al. 2021) ─────────────────────────────────────────

def split_r_hat(chains: np.ndarray) -> np.ndarray:
    """
    R̂ dividido (split-R̂): más sensible a no estacionariedad.
    Divide cada cadena en dos mitades y aplica Gelman-Rubin a 2M cadenas.

    Vehtari et al. (2021) recomiendan este sobre el R̂ clásico.
    """
    chains = np.asarray(chains, dtype=float)

    if chains.ndim == 2:
        chains = chains[np.newaxis, :, :]

    n_chains, n_steps, n_params = chains.shape
    half = n_steps // 2

    # Dividir cada cadena en dos mitades → 2*n_chains cadenas
    first_half  = chains[:, :half, :]
    second_half = chains[:, half:2*half, :]
    split_chains = np.concatenate([first_half, second_half], axis=0)

    return gelman_rubin(split_chains)


def rank_r_hat(chains: np.ndarray) -> Dict[str, np.ndarray]:
    """
    R̂ bulk y R̂ tail según Vehtari et al. (2021).

    R̂ bulk: sensibilidad a la escala de la distribución
    R̂ tail: sensibilidad a las colas (cuantiles 0.1 y 0.9)

    Returns dict con claves 'bulk' y 'tail'.
    """
    chains = np.asarray(chains, dtype=float)

    if chains.ndim == 2:
        chains = chains[np.newaxis, :, :]

    n_chains, n_steps, n_params = chains.shape

    # R̂ bulk: transformación normal de los rangos
    all_samples = chains.reshape(-1, n_params)
    ranks = np.argsort(np.argsort(all_samples, axis=0), axis=0)
    # Normalizar a distribución normal estándar
    n_total = all_samples.shape[0]
    z_scores = _normal_quantile((ranks + 0.375) / (n_total + 0.25))

    z_chains = z_scores.reshape(n_chains, n_steps, n_params)
    r_hat_bulk = split_r_hat(z_chains)

    # R̂ tail: usando indicadores de cola (I(x < q10) y I(x < q90))
    q10 = np.quantile(all_samples, 0.10, axis=0)
    q90 = np.quantile(all_samples, 0.90, axis=0)

    # Indicadores binarios
    tail_chains_low  = (chains <= q10[np.newaxis, np.newaxis, :]).astype(float)
    tail_chains_high = (chains <= q90[np.newaxis, np.newaxis, :]).astype(float)

    r_hat_tail_low  = split_r_hat(tail_chains_low)
    r_hat_tail_high = split_r_hat(tail_chains_high)

    r_hat_tail = np.maximum(r_hat_tail_low, r_hat_tail_high)

    return {"bulk": r_hat_bulk, "tail": r_hat_tail}


def _normal_quantile(p: np.ndarray) -> np.ndarray:
    """Función cuantil de la normal estándar (probit)."""
    from scipy.special import ndtri
    return ndtri(np.clip(p, 1e-10, 1 - 1e-10))


# ── ESS (Effective Sample Size) ───────────────────────────────────────────────

def effective_sample_size(chains: np.ndarray) -> Dict[str, np.ndarray]:
    """
    Calcula ESS bulk y ESS tail.

    ESS bulk: basado en autocorrelación (para medias y varianzas)
    ESS tail: para cuantiles extremos

    Método: estimación espectral de Geyer (1992) con autocorrelación
    por pares consecutivos para evitar sesgo.

    Returns dict con claves 'bulk' y 'tail'.
    """
    chains = np.asarray(chains, dtype=float)

    if chains.ndim == 2:
        chains = chains[np.newaxis, :, :]

    n_chains, n_steps, n_params = chains.shape
    total_n = n_chains * n_steps

    ess_bulk = np.zeros(n_params)
    ess_tail = np.zeros(n_params)

    for p in range(n_params):
        # ESS bulk: autocorrelación integrada por el método de Geyer
        acov = _autocov_mean(chains[:, :, p])
        ess_bulk[p] = _ess_from_autocov(acov, total_n)

        # ESS tail: folded-ESS para cuantiles (transformación de indicadores)
        all_vals = chains[:, :, p].ravel()
        median_p = np.median(all_vals)
        folded   = np.abs(chains[:, :, p] - median_p)
        acov_t   = _autocov_mean(folded)
        ess_tail[p] = _ess_from_autocov(acov_t, total_n)

    return {"bulk": np.round(ess_bulk).astype(int),
            "tail": np.round(ess_tail).astype(int)}


def _autocov_mean(chains: np.ndarray) -> np.ndarray:
    """
    Estima la autocovarianza promedio entre cadenas usando FFT.
    chains: (n_chains, n_steps)
    Devuelve: autocovarianza media de lag 0 a n_steps-1
    """
    n_chains, n_steps = chains.shape

    # Centrar cada cadena
    means    = chains.mean(axis=1, keepdims=True)
    centered = chains - means

    acov_sum = np.zeros(n_steps)
    for c in range(n_chains):
        # Autocovarianza vía FFT (O(n log n))
        n_fft = 2 * n_steps
        ft    = np.fft.rfft(centered[c], n=n_fft)
        acov_sum += np.fft.irfft(ft * np.conj(ft))[:n_steps]

    # Normalizar por (n_chains * n_steps)
    acov = acov_sum / (n_chains * n_steps)
    return acov


def _ess_from_autocov(acov: np.ndarray, n_total: int) -> float:
    """
    ESS = n_total / (1 + 2 * Σ_k ρ_k) con suma truncada por el método
    de pares positivos de Geyer (evita sesgo de autocorrelaciones negativas).
    """
    var0 = acov[0]
    if var0 <= 0:
        return 1.0

    rho = acov / var0

    # Suma de autocorrelaciones por pares (Geyer 1992)
    # Parar cuando la suma de un par sea negativa
    rho_sum = 0.0
    for k in range(1, len(rho) - 1, 2):
        pair = rho[k] + rho[k + 1]
        if pair <= 0:
            break
        rho_sum += pair

    iat = 1.0 + 2.0 * rho_sum   # Integrated autocorrelation time
    ess = n_total / max(iat, 1.0)
    return min(ess, float(n_total))


# ── Monte Carlo Standard Error ────────────────────────────────────────────────

def mcse(chains: np.ndarray, quantiles: Optional[List[float]] = None) -> Dict:
    """
    Error estándar de Monte Carlo para medias y cuantiles.

    MCSE_mean = sqrt(var / ESS_bulk)
    MCSE_quantile[q]: método de batching o Lunn & Thomas (1998)

    Returns dict con 'mean', 'sd', y cuantiles si se especifican.
    """
    chains = np.asarray(chains, dtype=float)
    if chains.ndim == 2:
        chains = chains[np.newaxis, :, :]

    n_chains, n_steps, n_params = chains.shape
    flat = chains.reshape(-1, n_params)
    total_n = flat.shape[0]

    ess = effective_sample_size(chains)

    mean_vals = flat.mean(axis=0)
    var_vals  = flat.var(axis=0, ddof=1)

    mcse_mean = np.sqrt(np.maximum(var_vals, 0) / np.maximum(ess["bulk"], 1))
    mcse_sd   = mcse_mean / np.sqrt(2)

    result = {"mean": mcse_mean, "sd": mcse_sd}

    if quantiles is not None:
        mcse_q = {}
        for q in quantiles:
            # MCSE del cuantil q: estimación asintótica
            q_vals = np.quantile(flat, q, axis=0)
            # f(x) local (densidad empírica con bandwidth de Silverman)
            mcse_q_vals = np.zeros(n_params)
            for p in range(n_params):
                h = 1.06 * flat[:, p].std() * total_n ** (-0.2)
                kernel_vals = np.exp(-0.5 * ((flat[:, p] - q_vals[p]) / h) ** 2)
                f_q = kernel_vals.mean() / h / np.sqrt(2 * np.pi)
                if f_q > 1e-12:
                    mcse_q_vals[p] = np.sqrt(q * (1 - q) / (total_n * f_q**2))
                else:
                    mcse_q_vals[p] = np.nan
            mcse_q[f"q{int(100*q)}"] = mcse_q_vals
        result["quantiles"] = mcse_q

    return result


# ── Resumen tabular ───────────────────────────────────────────────────────────

def convergence_summary(
    chains:      np.ndarray,
    param_names: List[str],
    quantiles:   List[float] = [0.025, 0.25, 0.50, 0.75, 0.975],
) -> Dict:
    """
    Genera un resumen completo de convergencia y estadísticas posteriores.

    Parámetros
    ----------
    chains : ndarray (n_chains, n_steps, n_params) ó (n_steps, n_params)
    param_names : list[str]
    quantiles : cuantiles a calcular

    Returns
    -------
    dict con claves por parámetro, cada una con:
      mean, sd, hdi_3%, hdi_97%, ess_bulk, ess_tail,
      r_hat, r_hat_bulk, r_hat_tail, mcse_mean
    """
    chains = np.asarray(chains, dtype=float)
    if chains.ndim == 2:
        chains = chains[np.newaxis, :, :]

    flat = chains.reshape(-1, chains.shape[-1])

    rhat_classic  = split_r_hat(chains)
    rhat_robust   = rank_r_hat(chains)
    ess           = effective_sample_size(chains)
    mcse_vals     = mcse(chains)

    summary = {}
    for i, name in enumerate(param_names):
        vals = flat[:, i]
        q_vals = np.quantile(vals, quantiles)

        # HDI 94% (equal-tailed CI en ausencia de arviz)
        hdi_lo, hdi_hi = _hdi(vals, 0.94)

        summary[name] = {
            "mean":        float(vals.mean()),
            "sd":          float(vals.std(ddof=1)),
            "hdi_3%":      float(hdi_lo),
            "hdi_97%":     float(hdi_hi),
            "ess_bulk":    int(ess["bulk"][i]),
            "ess_tail":    int(ess["tail"][i]),
            "r_hat":       float(rhat_classic[i]),
            "r_hat_bulk":  float(rhat_robust["bulk"][i]),
            "r_hat_tail":  float(rhat_robust["tail"][i]),
            "mcse_mean":   float(mcse_vals["mean"][i]),
            **{f"q{int(q*100)}": float(q_vals[j]) for j, q in enumerate(quantiles)},
        }

    # Flags globales de no convergencia
    r_hat_vals  = np.array([summary[n]["r_hat_bulk"] for n in param_names])
    ess_b_vals  = np.array([summary[n]["ess_bulk"] for n in param_names])

    n_unconverged = int(np.sum(r_hat_vals > 1.01))
    n_low_ess     = int(np.sum(ess_b_vals < 400))

    meta = {
        "n_unconverged_params": n_unconverged,
        "n_low_ess_params":     n_low_ess,
        "max_r_hat":            float(np.nanmax(r_hat_vals)),
        "min_ess_bulk":         int(np.min(ess_b_vals)),
        "converged":            n_unconverged == 0 and n_low_ess == 0,
    }

    if not meta["converged"]:
        warnings.warn(
            f"[convergence] {n_unconverged} parámetros con R̂ > 1.01, "
            f"{n_low_ess} con ESS < 400. Extender la cadena.",
            UserWarning,
        )

    return {"params": summary, "meta": meta}


def _hdi(samples: np.ndarray, credibility: float = 0.94) -> Tuple[float, float]:
    """
    Highest Density Interval (HDI) para distribución unimodal.
    Método: ventana deslizante sobre muestras ordenadas.
    """
    n      = len(samples)
    sorted_s = np.sort(samples)
    width  = int(np.floor(credibility * n))

    intervals = sorted_s[width:] - sorted_s[:n - width]
    idx_min   = np.argmin(intervals)

    return float(sorted_s[idx_min]), float(sorted_s[idx_min + width])


def print_summary(summary: Dict, fmt: str = "text") -> None:
    """Imprime el resumen de convergencia en formato tabular."""
    params = summary["params"]
    meta   = summary["meta"]

    print("\n" + "=" * 90)
    print(f"{'DIAGNÓSTICO DE CONVERGENCIA AXON':^90}")
    print("=" * 90)
    print(
        f"{'Param':<12} {'mean':>9} {'sd':>8} {'hdi_3%':>9} {'hdi_97%':>9} "
        f"{'ESS_bulk':>9} {'R̂':>7} {'R̂_tail':>8}"
    )
    print("-" * 90)

    for name, s in params.items():
        flag = ""
        if s["r_hat_bulk"] > 1.01:
            flag += " ⚠R̂"
        if s["ess_bulk"] < 400:
            flag += " ⚠ESS"
        print(
            f"{name:<12} {s['mean']:>9.4f} {s['sd']:>8.4f} "
            f"{s['hdi_3%']:>9.4f} {s['hdi_97%']:>9.4f} "
            f"{s['ess_bulk']:>9d} {s['r_hat_bulk']:>7.4f} "
            f"{s['r_hat_tail']:>8.4f}{flag}"
        )

    print("-" * 90)
    status = "✓ CONVERGIDO" if meta["converged"] else "✗ NO CONVERGIDO"
    print(
        f"\n{status}  |  max R̂ = {meta['max_r_hat']:.4f}  |  "
        f"min ESS_bulk = {meta['min_ess_bulk']:,}"
    )
    print("=" * 90 + "\n")
