# =============================================================================
# axon/priors.py
# Definición de priors bayesianos y transformadas de cubo unitario.
#
# DISEÑO:
#   - PRIORS_FLAT: límites físicos duros (prior uniforme)
#   - PRIORS_GAUSSIAN: priors gaussianos para parámetros con calibración externa
#   - log_prior(): evalúa ln π(θ) — devuelve 0 o -inf para priors planos,
#                  y el valor gaussiano para parámetros con prior informativo
#   - prior_transform(): transforma [0,1]^n → espacio físico (para dynesty)
#
# REFERENCIAS:
#   Planck 2018 (arXiv:1807.06209) — cotas en parámetros base
#   Riess et al. 2022 (arXiv:2112.04510) — prior H0 de SH0ES
# =============================================================================

from __future__ import annotations
import numpy as np
from scipy.stats import norm as scipy_norm
from typing import Dict, List, Optional, Tuple


# ---------------------------------------------------------------------------
# 1. LÍMITES FÍSICOS (Priors planos / uniformes)
#    (low, high) — hard boundaries: fuera de estos rangos, ln π = -∞
# ---------------------------------------------------------------------------

PRIORS_FLAT: Dict[str, Tuple[float, float]] = {
    # ── Parámetros cosmológicos base ─────────────────────────────────────────
    "H0":    (40.0,  100.0),   # km/s/Mpc — rango amplio para tensión H0
    "Om":    (0.05,   0.7 ),   # densidad de materia total (no fracción de bariones)
    "Ok":    (-0.3,   0.3 ),   # curvatura espacial
    "Obh2":  (0.018,  0.026),  # densidad física de bariones — acotada por BBN
    "Och2":  (0.05,   0.20 ),  # densidad física de materia oscura fría
    "mnu":   (0.0,    0.6  ),  # suma de masas de neutrinos [eV]

    # ── Espectro de potencias primordial ────────────────────────────────────
    "ns":    (0.88,   1.06 ),  # índice espectral escalar
    "As":    (1.5e-9, 4.0e-9), # amplitud de perturbaciones escalares
    "tau":   (0.01,   0.30 ),  # profundidad óptica de reionización

    # ── Energía oscura dinámica ──────────────────────────────────────────────
    "w":     (-3.0,  -0.05),   # wCDM: ecuación de estado constante
    "w0":    (-3.0,  -0.05),   # CPL: valor presente
    "wa":    (-3.0,   3.0 ),   # CPL: variación temporal

    # ── Early Dark Energy ────────────────────────────────────────────────────
    "f_ede": (0.0,    0.5 ),   # fracción de EDE en z_c
    "z_c":   (100.0,  5000.0), # redshift crítico EDE

    # ── Parámetros nuisance / calibración ───────────────────────────────────
    "rd":    (130.0,  165.0),  # horizonte acústico [Mpc] como param libre
    "A_planck": (0.90, 1.10),  # calibración absoluta de Planck
    "sigma_int": (0.0, 0.5),   # dispersión intrínseca de SNIa (si no está en cov)
}


# ---------------------------------------------------------------------------
# 2. PRIORS GAUSSIANOS INFORMATIVOS
#    Para parámetros con calibración externa conocida.
#    Formato: (media, sigma)
#    Estos se SUMAN al prior plano (si el parámetro sale de PRIORS_FLAT → -inf)
# ---------------------------------------------------------------------------

PRIORS_GAUSSIAN: Dict[str, Tuple[float, float]] = {
    # H0 con prior SH0ES (Riess et al. 2022) — OPCIONAL, solo si se activa
    # "H0_shoes": (73.04, 1.04),

    # tau con prior de Planck (útil si no se usan datos de polarización CMB)
    "tau":    (0.054, 0.007),   # Planck 2018 low-ell

    # Obh2 con prior BBN (Cooke et al. 2018) — muy preciso
    "Obh2":   (0.02235, 0.00037),
}

# Parámetros que tienen prior gaussiano activo por defecto
_ACTIVE_GAUSSIAN: List[str] = []   # vacío por defecto — activar en runtime


# ---------------------------------------------------------------------------
# 3. EVALUADOR DE PRIOR
# ---------------------------------------------------------------------------

def log_prior(
    params,
    param_names=None,
    use_gaussian=None,
) -> float:
    """
    Evalúa ln π(θ).

    Soporta dos firmas:
      log_prior(params_dict, use_gaussian=...)
      log_prior(theta_array, param_names_list, use_gaussian=...)

    Para parámetros con prior plano: devuelve 0 si está dentro de los límites,
    -inf si está fuera.

    Para parámetros con prior gaussiano activo: suma ln N(x|μ,σ).

    Parameters
    ----------
    params : dict de parámetros propuestos, o ndarray
    param_names : list[str] — requerido si params es ndarray
    use_gaussian : lista de nombres de parámetros gaussianos a activar.
                   Si None, usa _ACTIVE_GAUSSIAN global.

    Returns
    -------
    float : ln π(θ) — 0.0 o valor gaussiano negativo, o -inf
    """
    # Normalizar: convertir array + names → dict si es necesario
    if isinstance(params, np.ndarray):
        if param_names is None:
            raise ValueError(
                "Si params es ndarray, se debe proporcionar param_names."
            )
        params = dict(zip(param_names, params))
    elif param_names is not None and not isinstance(params, dict):
        params = dict(zip(param_names, params))

    # Si use_gaussian es bool (llamada antigua con solo 2 args), ignorar
    if isinstance(use_gaussian, bool):
        use_gaussian = None

    active_gauss = use_gaussian if use_gaussian is not None else _ACTIVE_GAUSSIAN
    lp = 0.0

    # ── Priors planos ────────────────────────────────────────────────────────
    for name, value in params.items():
        if name not in PRIORS_FLAT:
            continue    # parámetros no registrados: sin restricción
        low, high = PRIORS_FLAT[name]
        if not (low < float(value) < high):
            return -np.inf

    # ── Consistencia física cruzada ──────────────────────────────────────────
    # Ωde debe ser positiva (energía oscura real)
    if "Om" in params and "Ok" in params:
        Om = float(params["Om"])
        Ok = float(params["Ok"])
        # Ωr ≈ 2.47e-5/h² — pequeño pero finito
        h  = float(params.get("H0", 70.0)) / 100.0
        Or = 2.47282e-5 / (h * h)
        Ode = 1.0 - Om - Ok - Or
        if Ode <= 0.0:
            return -np.inf

    # Neutrinos masivos: límite cosmológico superior (Planck 2018)
    if "mnu" in params and float(params["mnu"]) > 0.6:
        return -np.inf

    # ── Priors gaussianos ────────────────────────────────────────────────────
    for name in active_gauss:
        if name not in params or name not in PRIORS_GAUSSIAN:
            continue
        mu, sigma = PRIORS_GAUSSIAN[name]
        x = float(params[name])
        # ln N(x|μ,σ) = -0.5*((x-μ)/σ)² - ln(σ√2π)
        lp += -0.5 * ((x - mu) / sigma) ** 2 - np.log(sigma * np.sqrt(2.0 * np.pi))

    return lp


# ---------------------------------------------------------------------------
# 4. TRANSFORMADA DE CUBO UNITARIO (para dynesty)
#    Mapea u ∈ [0,1]^n → θ en el espacio físico.
#    Esta es la función inversa de la CDF del prior.
# ---------------------------------------------------------------------------

def make_prior_transform(param_names: List[str]):
    """
    Fábrica: devuelve la función prior_transform(u) para dynesty.

    Para prior plano U(a,b):   θ = a + (b-a)*u
    Para prior gaussiano N(μ,σ): θ = μ + σ * Φ⁻¹(u)   donde Φ es la CDF normal

    Returns
    -------
    prior_transform : callable (np.ndarray → np.ndarray)
    """
    # Pre-computar límites en el orden de param_names
    lows  = []
    highs = []
    gauss = []   # (index, mu, sigma) para priors gaussianos

    for i, name in enumerate(param_names):
        if name not in PRIORS_FLAT:
            raise KeyError(
                f"Parámetro '{name}' no tiene prior definido en PRIORS_FLAT. "
                "Añadirlo antes de crear la transformada."
            )
        low, high = PRIORS_FLAT[name]
        lows.append(low)
        highs.append(high)

        # Si tiene prior gaussiano activo, usar PPF normal en lugar de uniforme
        if name in PRIORS_GAUSSIAN and name in _ACTIVE_GAUSSIAN:
            mu, sigma = PRIORS_GAUSSIAN[name]
            gauss.append((i, mu, sigma, low, high))

    lows_arr  = np.array(lows,  dtype=np.float64)
    highs_arr = np.array(highs, dtype=np.float64)
    widths    = highs_arr - lows_arr

    def prior_transform(u: np.ndarray) -> np.ndarray:
        """
        u : array de forma (n_params,) con valores en [0, 1]
        Devuelve θ en el espacio físico.
        """
        theta = lows_arr + widths * u   # uniforme por defecto

        # Sobrescribir con gaussiana truncada para parámetros informativos
        for idx, mu, sigma, lo, hi in gauss:
            # PPF de la gaussiana truncada al intervalo [lo, hi]
            # Usamos scipy.stats.norm.ppf — más seguro que la inversión manual
            # Normalizar u al soporte de la gaussiana truncada
            cdf_lo = scipy_norm.cdf(lo, loc=mu, scale=sigma)
            cdf_hi = scipy_norm.cdf(hi, loc=mu, scale=sigma)
            u_mapped = cdf_lo + (cdf_hi - cdf_lo) * u[idx]
            theta[idx] = scipy_norm.ppf(u_mapped, loc=mu, scale=sigma)
            # Clamp por seguridad numérica
            theta[idx] = np.clip(theta[idx], lo + 1e-10, hi - 1e-10)

        return theta

    return prior_transform


# ---------------------------------------------------------------------------
# 5. UTILIDADES
# ---------------------------------------------------------------------------

def activate_gaussian_prior(name: str) -> None:
    """Activa un prior gaussiano para el parámetro dado."""
    if name not in PRIORS_GAUSSIAN:
        raise KeyError(f"No hay prior gaussiano definido para '{name}'.")
    if name not in _ACTIVE_GAUSSIAN:
        _ACTIVE_GAUSSIAN.append(name)


def deactivate_gaussian_prior(name: str) -> None:
    """Desactiva un prior gaussiano."""
    if name in _ACTIVE_GAUSSIAN:
        _ACTIVE_GAUSSIAN.remove(name)


def prior_volume(param_names: List[str]) -> float:
    """Volumen del espacio de priors (producto de anchos)."""
    vol = 1.0
    for name in param_names:
        if name in PRIORS_FLAT:
            lo, hi = PRIORS_FLAT[name]
            vol *= (hi - lo)
    return vol


def get_prior_center(param_names: List[str]) -> np.ndarray:
    """Centro del espacio de priors. Útil para inicialización."""
    return np.array([
        0.5 * (PRIORS_FLAT[n][0] + PRIORS_FLAT[n][1])
        for n in param_names
    ])


def get_prior_bounds(param_names: List[str]) -> Tuple[np.ndarray, np.ndarray]:
    """Devuelve (lows, highs) como arrays numpy."""
    lows  = np.array([PRIORS_FLAT[n][0] for n in param_names])
    highs = np.array([PRIORS_FLAT[n][1] for n in param_names])
    return lows, highs
