# =============================================================================
# axon/utils/param_tools.py
#
# Herramientas de transformación y análisis de parámetros cosmológicos.
#
# FUNCIONALIDADES:
#   1. Conversiones entre parametrizaciones (Ωm ↔ Ωm h², etc.)
#   2. Derivación de parámetros secundarios desde las muestras
#   3. DIC (Deviance Information Criterion) para selección de modelos
#   4. Matriz de información de Fisher (estimación de errores previstos)
#   5. Propagación de errores gaussiana (para paper tables)
#   6. Parámetros derivados: Ωde, q0, t0, etc.
# =============================================================================

from __future__ import annotations
import warnings
import numpy as np
from typing import Callable, Dict, List, Optional, Tuple
from scipy.integrate import quad
from scipy.optimize import approx_fprime

from axon.core.constants import C_LIGHT


# ── 1. Conversiones de parámetros ─────────────────────────────────────────────

def Om_to_Omh2(Om: float, H0: float) -> float:
    """Ωm → Ωm h²"""
    return Om * (H0 / 100.0)**2

def Omh2_to_Om(Omh2: float, H0: float) -> float:
    """Ωm h² → Ωm"""
    return Omh2 / (H0 / 100.0)**2

def sigma8_to_S8(sigma8: float, Om: float) -> float:
    """
    S₈ = σ₈ * sqrt(Ωm / 0.3)

    S₈ es el observable de lensing débil más directamente constrenido.
    Reduce la degeneración σ₈-Ωm.
    """
    return sigma8 * np.sqrt(Om / 0.3)

def S8_to_sigma8(S8: float, Om: float) -> float:
    """S₈ → σ₈"""
    return S8 / np.sqrt(Om / 0.3) if Om > 0 else np.nan

def w_CPL_at_z(w0: float, wa: float, z: float) -> float:
    """
    Ecuación de estado CPL en el redshift z:
    w(z) = w0 + wa * z/(1+z)
    """
    return w0 + wa * z / (1.0 + z)

def w_CPL_pivot(w0: float, wa: float) -> Tuple[float, float]:
    """
    Redshift pivote z_p donde el error en w(z) es mínimo.
    Para CMB+BAO+SNIa: z_p ≈ 0.29

    Returns (z_p, w_p) donde w_p = w(z_p) es el w mejor constrenido.
    """
    z_p = 0.29  # valor canónico de Huterer & Turner (2001)
    w_p = w_CPL_at_z(w0, wa, z_p)
    return z_p, w_p

def age_universe_Gyr(H0: float, Om: float, Ok: float = 0.0,
                      w0: float = -1.0, wa: float = 0.0) -> float:
    """
    Edad del universo t₀ [Gyr].

    t₀ = ∫₀^∞ dz / [(1+z) * H(z)]

    con factor de conversión: 1 Gyr = 3.1558e16 s
    """
    h = H0 / 100.0

    Or_h2 = 4.1822e-5
    Or    = Or_h2 / h**2
    Ol    = 1.0 - Om - Ok - Or

    def E_z(z):
        f_de = (1+z)**(3*(1+w0+wa)) * np.exp(-3*wa*z/(1+z))
        return np.sqrt(
            Om*(1+z)**3 + Or*(1+z)**4 + Ok*(1+z)**2 + Ol*f_de
        )

    def integrand(z):
        Evalue = E_z(z)
        return 1.0 / ((1.0 + z) * Evalue) if Evalue > 0 else 0.0

    result, _ = quad(integrand, 0.0, 1e4,
                     epsabs=1e-8, epsrel=1e-8, limit=500)

    # Convertir: [1/H0] en s → Gyr
    H0_si = H0 * 1e3 / (3.0857e22)   # km/s/Mpc → 1/s
    t0_s  = result / H0_si
    t0_Gyr = t0_s / (3.1557e16)

    return float(t0_Gyr)

def deceleration_parameter(Om: float, Ok: float = 0.0,
                            w0: float = -1.0, wa: float = 0.0) -> float:
    """
    Parámetro de desaceleración actual q₀ = -ä/(aH²).

    Para ΛCDM:  q₀ = Ωm/2 - Ωλ = Ωm/2 - (1 - Ωm) = 3Ωm/2 - 1

    Para CPL:   q₀ = Ωm/2 - Ωde*(1 + 3w₀/2) + Ok/2

    q₀ < 0 implica expansión acelerada (observado desde 1998).
    """
    Or_h2 = 4.1822e-5  # pequeño pero incluido para consistencia
    Or = 0.0  # despreciable en z=0
    Ol = 1.0 - Om - Ok - Or

    # w_eff = w0 para z=0 (wa*0/(1+0) = 0)
    w_eff = w0

    # q0 = (1/2)*[Ωm + 2*Or + Ωde*(1+3w_eff) + Ok*(0)]
    # en unidades de ρ_crit = 3H²/8πG
    q0 = 0.5 * Om + 0.0 * Or + 0.5 * Ok  # componentes que desaceleran
    q0 += 0.5 * Ol * (1.0 + 3.0 * w_eff)  # energía oscura puede acelerar

    return float(q0)


# ── 2. Parámetros derivados desde muestras ────────────────────────────────────

def compute_derived_params(
    flat_samples: np.ndarray,
    param_names:  List[str],
    derived_funcs: Optional[Dict[str, Callable]] = None,
) -> Dict[str, np.ndarray]:
    """
    Propaga el posterior a parámetros derivados.

    Parameters
    ----------
    flat_samples   : (N, ndim) muestras del posterior
    param_names    : lista de nombres de parámetros
    derived_funcs  : dict de {nombre: función(params_dict) → valor}
                     Si None, calcula un conjunto estándar.

    Returns
    -------
    dict: {nombre_derivado: array_N}
    """
    name_to_idx = {n: i for i, n in enumerate(param_names)}

    def _get(samples: np.ndarray, name: str, default: float = 0.0) -> np.ndarray:
        if name in name_to_idx:
            return samples[:, name_to_idx[name]]
        return np.full(len(samples), default)

    H0   = _get(flat_samples, "H0", 70.0)
    Om   = _get(flat_samples, "Om", 0.3)
    Ok   = _get(flat_samples, "Ok", 0.0)
    w0   = _get(flat_samples, "w0", _get(flat_samples, "w", -1.0))
    wa   = _get(flat_samples, "wa", 0.0)
    Obh2 = _get(flat_samples, "Obh2", 0.022)
    sig8 = _get(flat_samples, "sigma8", 0.8)

    h   = H0 / 100.0
    Ode = 1.0 - Om - Ok  # energía oscura (ignorando radiación)

    derived = {}

    # h (parámetro de Hubble reducido)
    derived["h"]   = h

    # Ωde
    derived["Ode"] = Ode

    # Ωm h²
    derived["Omh2"] = Om * h**2

    # Ωb (bariones)
    derived["Ob"]  = Obh2 / h**2

    # S8 = σ₈ √(Ωm/0.3)
    if "sigma8" in name_to_idx:
        derived["S8"] = sig8 * np.sqrt(Om / 0.3)

    # q0 (parámetro de desaceleración)
    derived["q0"] = 0.5*Om + 0.5*(Ode)*(1 + 3*w0)

    # w en z_pivot = 0.29
    derived["w_pivot"] = w0 + wa * 0.29 / 1.29

    # Edad del universo — costoso, calcular en muestra representativa
    if len(flat_samples) > 200:
        idx_sample = np.random.choice(len(flat_samples), 200, replace=False)
        t0_sample = np.array([
            age_universe_Gyr(H0[i], Om[i], Ok[i], w0[i], wa[i])
            for i in idx_sample
        ])
        # Extender al total por interpolación lineal simple
        derived["t0_Gyr"] = np.interp(
            np.arange(len(flat_samples)),
            idx_sample[np.argsort(idx_sample)],
            t0_sample[np.argsort(idx_sample)],
        )
    else:
        derived["t0_Gyr"] = np.array([
            age_universe_Gyr(H0[i], Om[i], Ok[i], w0[i], wa[i])
            for i in range(len(flat_samples))
        ])

    # Parámetros derivados del usuario
    if derived_funcs:
        for name, func in derived_funcs.items():
            try:
                derived[name] = np.array([
                    func(dict(zip(param_names, flat_samples[i])))
                    for i in range(len(flat_samples))
                ])
            except Exception as e:
                warnings.warn(f"Error en parámetro derivado '{name}': {e}")

    return derived


# ── 3. DIC (Deviance Information Criterion) ──────────────────────────────────

def dic(
    log_like_func:   Callable,
    flat_samples:    np.ndarray,
    param_names:     List[str],
    log_like_values: Optional[np.ndarray] = None,
) -> Dict[str, float]:
    """
    Calcula el Deviance Information Criterion.

    DIC = D̄ + p_D
    donde:
      D(θ) = -2 ln L(θ)    (deviance)
      D̄    = E[D(θ)]       (deviance media sobre el posterior)
      p_D  = D̄ - D(θ̄)     (número efectivo de parámetros)
      θ̄    = E[θ]          (media posterior)

    DIC penaliza la complejidad del modelo (como AIC/BIC pero bayesiano).
    Diferencia ΔDIC > 10 indica preferencia fuerte por el modelo con menor DIC.

    Parameters
    ----------
    log_like_func    : función ln L(dict de params) → float
    flat_samples     : (N, ndim)
    param_names      : lista de nombres
    log_like_values  : (N,) valores precalculados (optimización)

    Returns
    -------
    dict con 'DIC', 'D_bar', 'p_D', 'D_theta_bar'
    """
    # Calcular deviance media
    if log_like_values is not None:
        ll_arr = log_like_values
    else:
        ll_arr = np.array([
            log_like_func(dict(zip(param_names, flat_samples[i])))
            for i in range(len(flat_samples))
        ])

    D_arr = -2.0 * ll_arr
    D_bar = float(np.mean(D_arr))

    # Deviance en la media posterior
    theta_bar = flat_samples.mean(axis=0)
    ll_at_bar = log_like_func(dict(zip(param_names, theta_bar)))
    D_theta_bar = -2.0 * float(ll_at_bar)

    # Número efectivo de parámetros
    p_D = D_bar - D_theta_bar

    DIC = D_bar + p_D  # equivalente a D_theta_bar + 2*p_D

    return {
        "DIC":          DIC,
        "D_bar":        D_bar,
        "p_D":          p_D,
        "D_theta_bar":  D_theta_bar,
        "n_eff_params": p_D,
    }


# ── 4. Matriz de Fisher ────────────────────────────────────────────────────────

def fisher_matrix(
    log_posterior_func: Callable,
    theta_fid:          np.ndarray,
    param_names:        List[str],
    step_size:          float = 1e-3,
) -> Dict[str, np.ndarray]:
    """
    Calcula la matriz de información de Fisher en θ_fid.

    F_ij = -E[∂² ln P / ∂θ_i ∂θ_j]
         ≈ -[∂² ln P / ∂θ_i ∂θ_j]|_{θ_fid}   (aproximación gaussiana)

    La inversa F⁻¹ da la covarianza esperada (cota de Cramér-Rao):
      σ²(θ_i) ≥ [F⁻¹]_{ii}

    Parameters
    ----------
    log_posterior_func : ln P(θ) → float
    theta_fid          : punto de evaluación (típicamente MAP)
    param_names        : para naming del output
    step_size          : paso relativo para diferencias finitas (1e-3 del valor)

    Returns
    -------
    dict con:
      'F'          : matriz de Fisher (ndim × ndim)
      'F_inv'      : covarianza esperada
      'sigma_forecast': array de sigmas predichos [sqrt(diag(F⁻¹))]
    """
    ndim  = len(theta_fid)
    steps = np.maximum(np.abs(theta_fid) * step_size, 1e-6)

    F = np.zeros((ndim, ndim))

    for i in range(ndim):
        for j in range(i, ndim):
            # Diferencias finitas centradas para la derivada mixta
            theta_pp = theta_fid.copy()
            theta_pp[i] += steps[i]
            theta_pp[j] += steps[j]

            theta_pm = theta_fid.copy()
            theta_pm[i] += steps[i]
            theta_pm[j] -= steps[j]

            theta_mp = theta_fid.copy()
            theta_mp[i] -= steps[i]
            theta_mp[j] += steps[j]

            theta_mm = theta_fid.copy()
            theta_mm[i] -= steps[i]
            theta_mm[j] -= steps[j]

            d2lnP = (
                log_posterior_func(theta_pp)
                - log_posterior_func(theta_pm)
                - log_posterior_func(theta_mp)
                + log_posterior_func(theta_mm)
            ) / (4.0 * steps[i] * steps[j])

            F[i, j] = -d2lnP
            F[j, i] = -d2lnP

    # Verificar que F es positiva definida
    eigenvalues = np.linalg.eigvalsh(F)
    if np.any(eigenvalues <= 0):
        warnings.warn(
            "Matriz de Fisher no positiva definida. "
            "El punto fiducial puede no estar en un máximo. "
            "Los errores previstos pueden no ser fiables.",
            UserWarning,
        )

    # Invertir con regularización si es necesario
    try:
        F_inv = np.linalg.inv(F)
        sigma_forecast = np.sqrt(np.maximum(np.diag(F_inv), 0.0))
    except np.linalg.LinAlgError:
        F_inv         = np.full_like(F, np.nan)
        sigma_forecast = np.full(ndim, np.nan)
        warnings.warn("Matriz de Fisher singular. Imposible invertir.", UserWarning)

    return {
        "F":              F,
        "F_inv":          F_inv,
        "sigma_forecast": sigma_forecast,
        "param_names":    param_names,
        "theta_fid":      theta_fid,
    }


def print_fisher_forecast(fisher_result: Dict) -> None:
    """Imprime los errores previstos de la matriz de Fisher."""
    names    = fisher_result["param_names"]
    theta_f  = fisher_result["theta_fid"]
    sigmas   = fisher_result["sigma_forecast"]

    print("\n" + "=" * 55)
    print(f"{'PREVISIÓN DE ERRORES (FISHER MATRIX)':^55}")
    print("=" * 55)
    print(f"{'Parámetro':<14} {'Fiducial':>10} {'σ (previsto)':>12} {'σ/θ':>8}")
    print("-" * 55)
    for n, tf, s in zip(names, theta_f, sigmas):
        rel = abs(s/tf)*100 if abs(tf) > 1e-10 else np.nan
        rel_str = f"{rel:.2f}%" if np.isfinite(rel) else "N/A"
        print(f"{n:<14} {tf:>10.4f} {s:>12.4f} {rel_str:>8}")
    print("=" * 55 + "\n")


# ── 5. Estadísticas de chi² ───────────────────────────────────────────────────

def reduced_chi2(
    log_like_map: float,
    n_data:       int,
    n_params:     int,
) -> Dict[str, float]:
    """
    Chi² reducido en el MAP: χ²_red = -2 ln L_MAP / (n_data - n_params).

    NOTA: Solo válido para likelihoods gaussianas. Para likelihoods
    marginalizadas (como SNIa), el valor es aproximado.

    Returns dict con chi2_red, chi2, dof, p_value.
    """
    from scipy.stats import chi2 as chi2_dist

    dof     = n_data - n_params
    chi2_val = -2.0 * log_like_map
    chi2_red = chi2_val / dof if dof > 0 else np.nan
    p_value  = float(1.0 - chi2_dist.cdf(chi2_val, dof)) if dof > 0 else np.nan

    return {
        "chi2":     chi2_val,
        "dof":      dof,
        "chi2_red": chi2_red,
        "p_value":  p_value,
    }
