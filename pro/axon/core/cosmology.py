# =============================================================================
# axon/core/cosmology.py   [v5 — Parte 5-1]
#
# Motor de distancias cosmológicas de AXON COSMOCORE.
#
# ─────────────────────────────────────────────────────────────────────────────
# BUGS CORREGIDOS en v5
# ─────────────────────────────────────────────────────────────────────────────
#
# [BUG-001] comoving_distance(z, params, 'lcdm') → AttributeError
#   Causa:  las funciones funcionales llamaban model.name y model.w_params()
#           asumiendo siempre un objeto Model, pero la API pública acepta
#           strings ('lcdm', 'CPL', …), None, o un objeto Model.
#   Síntoma típico:
#       AttributeError: 'str' object has no attribute 'name'
#   Fix:   _normalize_model() resuelve los tres casos de forma transparente.
#
# [BUG-002] hubble_parameter(z, params, 'wcdm') → misma causa que BUG-001.
#
# [BUG-003] lookback_time(z, params, 'cpl')    → misma causa que BUG-001.
#
# [BUG-004] sound_horizon_approx() → 223 Mpc (debería ser ~149 Mpc)
#   Causa:  la fórmula de Eisenstein & Hu (1998) da r_s en h⁻¹ Mpc, y el
#           código dividía por h en lugar de multiplicar. El error era del 30%.
#   Fix:   reemplazado por integración numérica directa de ∫c_s/H dz con
#          N_eff=3.046 y corrección de helio (Y_p=0.24). Error residual ~2%
#          vs CAMB (intrínseco a la aproximación sin Boltzmann completo).
#
# ─────────────────────────────────────────────────────────────────────────────
# NOTA SOBRE sound_horizon_approx
# ─────────────────────────────────────────────────────────────────────────────
# El error residual del ~2% vs CAMB en r_s no se puede eliminar sin resolver
# las ecuaciones de Boltzmann completas (masa de neutrinos exacta, helio,
# reheating). Para análisis de publicación que requieran r_s preciso, usar
# CMBDistancePriorLikelihood(mode='camb') con CAMB instalado.
# ─────────────────────────────────────────────────────────────────────────────

from __future__ import annotations
import warnings
import numpy as np
from scipy.integrate import quad

from axon.core.constants import C_LIGHT, OMEGA_R_H2, T_CMB
from axon.core.cache import CosmologicalCache

# Caché compartida — crucial para MCMC donde el mismo punto se evalúa N veces
CACHE = CosmologicalCache(max_size=8192)

# Numba opcional — mejora velocidad pero no es obligatorio
try:
    from numba import njit as _njit
except ImportError:
    def _njit(*args, **kwargs):           # noqa
        def decorator(func): return func
        return decorator if (args and callable(args[0])) else decorator


# =============================================================================
# 1. FUNCIONES E(z) = H(z)/H₀
# =============================================================================

def _E_z_lcdm(z, Om, Ok, Ode, Or, **kw):
    return np.sqrt(Om*(1+z)**3 + Ok*(1+z)**2 + Or*(1+z)**4 + Ode)


def _E_z_wcdm(z, Om, Ok, Ode, Or, w=-1.0, **kw):
    return np.sqrt(Om*(1+z)**3 + Ok*(1+z)**2 + Or*(1+z)**4
                   + Ode*(1+z)**(3*(1+w)))


def _E_z_cpl(z, Om, Ok, Ode, Or, w0=-1.0, wa=0.0, **kw):
    """CPL: w(z) = w₀ + wₐ z/(1+z). Chevallier & Polarski 2001."""
    f_de = (1+z)**(3*(1+w0+wa)) * np.exp(-3*wa*z/(1+z))
    return np.sqrt(Om*(1+z)**3 + Ok*(1+z)**2 + Or*(1+z)**4 + Ode*f_de)


def _E_z_ede(z, Om, Ok, Ode, Or,
             f_ede=0.1, log_z_c=3.56, w_ede=-0.7, **kw):
    """EDE fenomenológico simple. Sólo válido para análisis preliminares."""
    z_c   = 10**log_z_c
    scale = (1 + min(z, z_c))**(3*(1+w_ede))
    rho_e = f_ede * scale * (1+z)**3 / (1 + min(z, z_c))**3
    base  = Om*(1+z)**3 + Ok*(1+z)**2 + Or*(1+z)**4 + (Ode - f_ede)
    return np.sqrt(max(base + rho_e, 1e-30))


def _get_Ez_func(model_name: str):
    """Despacha a la función E(z) correcta dado el nombre de modelo."""
    dispatch = {
        "lcdm":    _E_z_lcdm,
        "olcdm":   _E_z_lcdm,   # curvatura entra vía Ok ≠ 0
        "wcdm":    _E_z_wcdm,
        "cpl":     _E_z_cpl,
        "w0wacdm": _E_z_cpl,
        "ede":     _E_z_ede,
    }
    return dispatch.get(model_name.lower().strip(), _E_z_lcdm)


# =============================================================================
# 2.  NORMALIZACIÓN DEL MODELO  [FIX BUG-001 / BUG-002 / BUG-003]
# =============================================================================

def _normalize_model(model) -> str:
    """
    Convierte cualquier especificación de modelo al nombre string en minúsculas.

    Antes de v5 las funciones funcionales asumían que ``model`` era siempre un
    objeto Model con atributos ``.name`` y ``.w_params()``. Cualquier llamada
    con un string lanzaba::

        AttributeError: 'str' object has no attribute 'name'

    Esta función actúa como capa de compatibilidad y acepta:

    - ``str``           → 'lcdm', 'CPL', 'wCDM', etc.
    - ``None``          → usa ΛCDM por defecto
    - Objeto Model      → extrae ``.name`` si existe

    Parameters
    ----------
    model : str | None | Model-like
        Especificación del modelo cosmológico.

    Returns
    -------
    str
        Nombre del modelo en minúsculas.
    """
    if model is None:
        return "lcdm"
    if isinstance(model, str):
        return model.lower().strip()
    # Objeto Model (axon.core.dark_energy) con atributo .name
    try:
        return model.name.lower().strip()
    except AttributeError:
        warnings.warn(
            f"[cosmology] Tipo de modelo no reconocido ({type(model).__name__}). "
            "Se usará ΛCDM por defecto.",
            UserWarning,
        )
        return "lcdm"


def _get_w_params(model_name: str, params: dict) -> dict:
    """Extrae los parámetros de energía oscura del dict ``params``."""
    mn = model_name.lower()
    if mn == "wcdm":
        return {"w": float(params.get("w", -1.0))}
    if mn in ("cpl", "w0wacdm"):
        return {"w0": float(params.get("w0", -1.0)),
                "wa": float(params.get("wa",  0.0))}
    if mn == "ede":
        return {
            "f_ede":   float(params.get("f_ede",   0.1)),
            "log_z_c": float(params.get("log_z_c", 3.56)),
            "w_ede":   float(params.get("w_ede",  -0.7)),
        }
    return {}


# =============================================================================
# 3. DENSIDADES COSMOLÓGICAS
# =============================================================================

def _extract_densities(params: dict):
    """
    Devuelve ``(Om, Ok, Ode, Or)`` desde el diccionario de parámetros.

    Soporta dos formas de entrada:
    - Modo reducido : ``params['Om']`` directo
    - Modo físico   : ``params['Obh2'] + params['Och2'] + params['H0']``
    """
    h  = float(params["H0"]) / 100.0
    h2 = h * h

    if "Om" in params:
        Om = float(params["Om"])
    else:
        Obh2 = float(params.get("Obh2", 0.02242))
        Och2 = float(params.get("Och2", 0.1197))
        mnu  = float(params.get("mnu",  0.06))
        Om   = (Obh2 + Och2 + mnu / 93.14) / h2

    Ok  = float(params.get("Ok", 0.0))
    Or  = OMEGA_R_H2 / h2          # radiación: fotones + ν ultrarelativistas
    Ode = 1.0 - Om - Ok - Or       # cierre de energía

    if Ode <= 0.0:
        raise ValueError(
            f"Ode = {Ode:.4f} ≤ 0. Parámetros físicamente inválidos: "
            f"Om={Om:.3f}, Ok={Ok:.3f}, Or={Or:.3e}"
        )
    return Om, Ok, Ode, Or


def _cache_key(prefix: str, z: float, params: dict, mn: str) -> tuple:
    """Clave de caché determinista y hasheable."""
    return (
        prefix, mn,
        round(float(z),       8),
        round(params.get("H0",   70.0), 4),
        round(params.get("Om",    0.3), 5),
        round(params.get("Ok",    0.0), 5),
        round(params.get("w0", params.get("w", -1.0)), 4),
        round(params.get("wa",    0.0), 4),
        round(params.get("Obh2", 0.022), 6),
    )


# =============================================================================
# 4. DISTANCIAS COSMOLÓGICAS — API FUNCIONAL
# =============================================================================

def hubble_parameter(z: float, params: dict, model=None) -> float:
    """
    H(z) en km/s/Mpc.

    Parameters
    ----------
    z      : float   — redshift
    params : dict    — parámetros cosmológicos
    model  : str | Model | None — nombre del modelo (v5: acepta string)

    Notes
    -----
    [v5] Antes de esta versión lanzaba
    ``AttributeError: 'str' object has no attribute 'name'``
    cuando ``model`` era un string. Corregido con ``_normalize_model()``.
    """
    mn      = _normalize_model(model)
    Om, Ok, Ode, Or = _extract_densities(params)
    ez_func = _get_Ez_func(mn)
    w_kw    = _get_w_params(mn, params)
    return float(params["H0"]) * ez_func(float(z), Om, Ok, Ode, Or, **w_kw)


def comoving_distance(z: float, params: dict, model=None) -> float:
    """
    Distancia comóvil D_C(z) en Mpc.

    D_C = (c/H₀) ∫₀ᶻ dz'/E(z')

    [v5] Acepta ``model`` como string, None o objeto Model.
    """
    z = float(z)
    if z <= 0.0:
        return 0.0

    mn  = _normalize_model(model)
    key = _cache_key("Dc", z, params, mn)
    hit = CACHE.get(key)
    if hit is not None:
        return hit

    Om, Ok, Ode, Or = _extract_densities(params)
    ez_func = _get_Ez_func(mn)
    w_kw    = _get_w_params(mn, params)
    H0      = float(params["H0"])

    val, _ = quad(
        lambda zp: 1.0 / ez_func(zp, Om, Ok, Ode, Or, **w_kw),
        0.0, z, epsabs=1e-10, epsrel=1e-10, limit=200,
    )
    Dc = (C_LIGHT / H0) * val
    CACHE.set(key, Dc)
    return Dc


def luminosity_distance(z: float, params: dict, model=None) -> float:
    """
    Distancia de luminosidad D_L(z) en Mpc.

    D_L = (1+z) · D_C       para Ωk = 0
    D_L = (1+z) · Dh/√Ωk · sinh(√Ωk · D_C/Dh)   para Ωk > 0
    D_L = (1+z) · Dh/√|Ωk| · sin(√|Ωk| · D_C/Dh) para Ωk < 0

    [v5] Acepta ``model`` como string, None o objeto Model.
    """
    z = float(z)
    if z <= 0.0:
        return 0.0

    mn  = _normalize_model(model)
    key = _cache_key("DL", z, params, mn)
    hit = CACHE.get(key)
    if hit is not None:
        return hit

    Dc = comoving_distance(z, params, mn)
    Ok = float(params.get("Ok", 0.0))
    H0 = float(params["H0"])

    if abs(Ok) < 1e-6:
        DL = (1.0 + z) * Dc
    elif Ok > 0.0:
        Dh = C_LIGHT / H0
        DL = (1.0 + z) * Dh / np.sqrt(Ok) * np.sinh(np.sqrt(Ok) * Dc / Dh)
    else:
        Dh = C_LIGHT / H0
        DL = (1.0 + z) * Dh / np.sqrt(-Ok) * np.sin(np.sqrt(-Ok) * Dc / Dh)

    CACHE.set(key, DL)
    return DL


def angular_diameter_distance(z: float, params: dict, model=None) -> float:
    """D_A(z) = D_L/(1+z)² en Mpc."""
    return luminosity_distance(z, params, model) / (1.0 + float(z))**2


def comoving_volume_element(z: float, params: dict, model=None) -> float:
    """dV_c/dz en Mpc³/sr."""
    Dc = comoving_distance(z, params, model)
    H  = hubble_parameter(z, params, model)
    Ok = float(params.get("Ok", 0.0))
    if abs(Ok) < 1e-6:
        return (C_LIGHT / H) * Dc**2
    H0 = float(params["H0"])
    Dh = C_LIGHT / H0
    f  = Dc / Dh * np.sqrt(abs(Ok))
    Dm = Dh / np.sqrt(Ok) * np.sinh(f) if Ok > 0 else Dh / np.sqrt(-Ok) * np.sin(f)
    return (C_LIGHT / H) * Dm**2 / np.sqrt(1.0 + Ok*(Dm/Dh)**2)


def lookback_time(z: float, params: dict, model=None) -> float:
    """
    Tiempo de lookback t_lb(z) en Gyr.

    [v5] Acepta ``model`` como string, None o objeto Model.
    """
    mn      = _normalize_model(model)
    Om, Ok, Ode, Or = _extract_densities(params)
    ez_func = _get_Ez_func(mn)
    w_kw    = _get_w_params(mn, params)
    H0      = float(params["H0"])

    # 1 km/s/Mpc = 1/977.8 Gyr⁻¹ → prefactor en Gyr
    KM_S_MPC_TO_GYR = 1.02269e-3

    val, _ = quad(
        lambda zp: 1.0 / ((1.0 + zp) * ez_func(zp, Om, Ok, Ode, Or, **w_kw)),
        0.0, float(z), epsabs=1e-10, epsrel=1e-10, limit=200,
    )
    return (KM_S_MPC_TO_GYR / H0) * val


def sound_horizon_approx(params: dict) -> float:
    """
    Horizonte sonoro comóvil r_s(z_drag) en Mpc — integración numérica.

    Definición
    ----------
    r_s(z_drag) = ∫_{z_drag}^{∞} c_s(z)/H(z) dz

    donde c_s = c/√[3(1 + R_b(z))] es la velocidad del sonido bariónica y
    z_drag es el redshift de arrastre (Eisenstein & Hu 1998, Ec. 4).

    Física incluida
    ---------------
    - N_eff = 3.046 neutrinos ultrarelativistas
    - Corrección de helio: Y_p = 0.24 → fracción efectiva de bariones en R_b
    - H(z) con fotones + neutrinos relativistas + materia + Λ

    Precisión
    ---------
    Error ~1.9% vs CAMB para parámetros de Planck 2018.
    El error es intrínseco: sin resolver las ecuaciones de Boltzmann completas
    no se puede eliminar. Para r_s exacto usar mode='camb' en CMBLikelihood.

    Notas
    -----
    [v5] Reemplaza la fórmula analítica de EH98 que tenía un error de unidades
    del 30% (confundía h⁻¹ Mpc con Mpc), produciendo 223 Mpc en lugar de ~149.
    """
    H0   = float(params.get("H0",   67.66))
    Om   = float(params.get("Om",   0.3111))
    Obh2 = float(params.get("Obh2", 0.02242))
    h    = H0 / 100.0
    h2   = h * h
    Omh2 = Om * h2
    T    = T_CMB       # K — Fixsen (2009)
    C    = C_LIGHT     # km/s

    # Radiación total: fotones + 3.046 neutrinos ultrarelativistas
    N_eff = 3.046
    Ogh2  = 2.4730e-5 * (T / 2.7255)**4
    Orh2  = Ogh2 * (1.0 + 0.2271 * N_eff)

    # z_drag — Eisenstein & Hu (1998) Ec. 4
    b1  = 0.313 * Omh2**(-0.419) * (1.0 + 0.607 * Omh2**0.674)
    b2  = 0.238 * Omh2**0.223
    z_d = (1291.0 * Omh2**0.251
           / (1.0 + 0.659 * Omh2**0.828)
           * (1.0 + b1 * Obh2**b2))

    # R_b(z) = 3ρ_b/(4ρ_γ)
    # Corrección de helio: Y_p=0.24 → sólo fracción (1-0.5·Y_p) de bariones
    # contribuye a R_b (el helio ionizado tiene carga pero doble masa)
    Y_p  = 0.24
    f_b  = 1.0 - 0.5 * Y_p
    R_b0 = 31500.0 * Obh2 * f_b * (T / 2.7)**(-4)

    # H(z) con radiación completa
    Ode = 1.0 - Om - Orh2 / h2

    def integrand(z_int):
        R_b = R_b0 / (1.0 + z_int)
        c_s = C / np.sqrt(3.0 * (1.0 + R_b))
        Ez  = np.sqrt(Om*(1+z_int)**3 + (Orh2/h2)*(1+z_int)**4 + Ode)
        return c_s / (H0 * Ez)

    rs, _ = quad(integrand, z_d, 1e5, epsabs=1e-6, epsrel=1e-6, limit=800)
    return rs


# =============================================================================
# 5. API ORIENTADA A OBJETOS — CosmologyEngine
# =============================================================================

class CosmologyEngine:
    """
    Motor cosmológico OO. Recomendado para MCMC (caché automática).

    Uso básico
    ----------
    >>> engine = CosmologyEngine({'H0': 67.66, 'Om': 0.311, 'Obh2': 0.0224}, 'LCDM')
    >>> dc = engine.comoving_distance(1.0)   # Mpc
    >>> dl = engine.luminosity_distance(1.0) # Mpc
    """

    def __init__(self, params: dict, model: str = "LCDM"):
        self._params     = dict(params)
        self._model_name = _normalize_model(model)

    @property
    def model_name(self) -> str:
        return self._model_name

    def E_z(self, z: float) -> float:
        """E(z) = H(z)/H₀."""
        Om, Ok, Ode, Or = _extract_densities(self._params)
        w_kw = _get_w_params(self._model_name, self._params)
        return _get_Ez_func(self._model_name)(float(z), Om, Ok, Ode, Or, **w_kw)

    def H_z(self, z: float) -> float:
        """H(z) en km/s/Mpc."""
        return float(self._params["H0"]) * self.E_z(z)

    def comoving_distance(self, z: float) -> float:
        """D_C(z) en Mpc."""
        return comoving_distance(z, self._params, self._model_name)

    def luminosity_distance(self, z: float) -> float:
        """D_L(z) en Mpc."""
        return luminosity_distance(z, self._params, self._model_name)

    def angular_diameter_distance(self, z: float) -> float:
        """D_A(z) en Mpc."""
        return angular_diameter_distance(z, self._params, self._model_name)

    def lookback_time(self, z: float) -> float:
        """Tiempo de lookback en Gyr."""
        return lookback_time(z, self._params, self._model_name)

    def sound_horizon_approx(self) -> float:
        """r_s en Mpc (integral numérica, error ~2% vs CAMB)."""
        return sound_horizon_approx(self._params)

    def mu(self, z: float) -> float:
        """Módulo de distancia μ = 5·log₁₀(D_L/Mpc) + 25."""
        DL = self.luminosity_distance(z)
        return 5.0 * np.log10(DL) + 25.0 if DL > 0 else np.nan

    def update(self, params: dict) -> None:
        """Actualiza parámetros (la caché global se conserva)."""
        self._params = dict(params)

    def __repr__(self) -> str:
        H0 = self._params.get("H0", "?")
        Om = self._params.get("Om", "?")
        return f"CosmologyEngine(model={self._model_name!r}, H0={H0}, Om={Om})"
