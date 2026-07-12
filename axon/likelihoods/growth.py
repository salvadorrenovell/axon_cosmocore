# =============================================================================
# axon/likelihoods/growth.py
#
# Likelihood de la tasa de crecimiento de estructura: f σ₈(z).
#
# f σ₈(z) = -d ln σ₈ / d ln(1+z) × σ₈(z)
#          = f(z) × σ₈(z)
#
# donde f(z) = d ln D / d ln a ≈ Ωm(z)^γ con γ ≈ 0.55 (ΛCDM)
# (Peebles 1980; Lahav et al. 1991; Linder 2005)
#
# DATASETS IMPLEMENTADOS:
#   - 6dFGS (z=0.067): Beutler et al. (2012) MNRAS 423, 3430
#   - SDSS DR7 MGS (z=0.15): Howlett et al. (2015) MNRAS 449, 848
#   - BOSS DR12 (z=0.38, 0.51, 0.61): Alam et al. (2017) MNRAS 470, 2617
#   - eBOSS QSO (z=1.48): Hou et al. (2021) MNRAS 500, 1201
#   - VIPERS (z=0.60, 0.86): Pezzotta et al. (2017) A&A 604, A33
#
# NOTA SOBRE SIGMA8:
#   sigma8 = amplitud de fluctuaciones de materia en esferas de 8 Mpc/h.
#   En AXON (sin CMB completo), sigma8 es un parámetro libre o
#   derivado vía D(z) normalizado.
#
# REFERENCIA:
#   Nesseris et al. (2017) PhRvD 96, 023542 — compilación
#   Sagredo et al. (2018) — datasets RSD seleccionados
# =============================================================================

from __future__ import annotations
import numpy as np
from scipy.integrate import quad, odeint
from typing import Optional

from axon.likelihoods.base import LikelihoodBase
from axon.core.constants import C_LIGHT


# ── Catálogo de mediciones f*sigma8 ─────────────────────────────────────────

# Columnas: [z, f*sigma8, sigma_fs8]
# Selección para minimizar correlaciones entre datasets (Nesseris+ 2017)
FS8_DATA = {
    "6dfgs": {
        "z": np.array([0.067]),
        "fs8": np.array([0.423]),
        "sigma": np.array([0.055]),
        "ref": "Beutler et al. (2012) MNRAS 423, 3430",
    },
    "sdss_mgs": {
        "z": np.array([0.15]),
        "fs8": np.array([0.490]),
        "sigma": np.array([0.145]),
        "ref": "Howlett et al. (2015) MNRAS 449, 848",
    },
    "boss_dr12": {
        "z":   np.array([0.38, 0.51, 0.61]),
        "fs8": np.array([0.497, 0.458, 0.436]),
        # Covarianza 3×3 (Alam et al. 2017) — diag como aproximación
        "sigma": np.array([0.045, 0.038, 0.034]),
        "cov":   np.array([
            [2.025e-3,  1.296e-3,  8.04e-4],
            [1.296e-3,  1.444e-3,  8.17e-4],
            [8.04e-4,   8.17e-4,   1.156e-3],
        ]),
        "ref": "Alam et al. (2017) MNRAS 470, 2617",
    },
    "eboss_qso": {
        "z":   np.array([1.48]),
        "fs8": np.array([0.462]),
        "sigma": np.array([0.045]),
        "ref": "Hou et al. (2021) MNRAS 500, 1201",
    },
    "vipers": {
        "z":   np.array([0.60, 0.86]),
        "fs8": np.array([0.550, 0.400]),
        "sigma": np.array([0.120, 0.110]),
        "ref": "Pezzotta et al. (2017) A&A 604, A33",
    },
}

# Dataset combinado (todos los surveys) para uso simplificado
FS8_COMBINED = {
    key: np.concatenate([v[key] for v in FS8_DATA.values() if key in v])
    for key in ("z", "fs8", "sigma")
}


class GrowthRateLikelihood(LikelihoodBase):
    """
    Likelihood de f σ₈(z) para constrainar el crecimiento de estructura.

    Soporta dos modos:
      'simple'  : usa la aproximación f(z) ≈ Ωm(z)^γ (rápido)
      'ode'     : integra la ecuación de crecimiento lineal (exacto pero lento)

    Parameters
    ----------
    datasets : list[str]
        Nombres de datasets del catálogo FS8_DATA.
        Si None, usa todos los datasets combinados.
    growth_mode : str
        'simple' (default) o 'ode'.
    gamma : float
        Índice de crecimiento (0.55 para ΛCDM, ~0.68 para f(R)).
    data_dir : str
    """

    def __init__(
        self,
        datasets:    list = None,
        growth_mode: str  = "simple",
        gamma:       float = 0.55,
        data_dir:    str  = "data",
    ):
        super().__init__(data_dir=data_dir)

        if growth_mode not in ("simple", "ode"):
            raise ValueError("growth_mode debe ser 'simple' o 'ode'.")

        self.growth_mode = growth_mode
        self.gamma       = gamma

        # Construir arrays de datos
        if datasets is None:
            self._z_arr    = FS8_COMBINED["z"]
            self._fs8_arr  = FS8_COMBINED["fs8"]
            self._sig_arr  = FS8_COMBINED["sigma"]
            self._cov_mat  = np.diag(self._sig_arr**2)
        else:
            z_list, fs8_list, sig_list = [], [], []
            self._cov_blocks = {}
            for ds in datasets:
                if ds not in FS8_DATA:
                    raise ValueError(
                        f"Dataset '{ds}' no reconocido. "
                        f"Disponibles: {list(FS8_DATA.keys())}"
                    )
                d = FS8_DATA[ds]
                z_list.append(d["z"])
                fs8_list.append(d["fs8"])
                sig_list.append(d["sigma"])
                if "cov" in d:
                    self._cov_blocks[ds] = d["cov"]

            self._z_arr   = np.concatenate(z_list)
            self._fs8_arr = np.concatenate(fs8_list)
            self._sig_arr = np.concatenate(sig_list)

            # Construir covarianza bloque-diagonal
            n = len(self._z_arr)
            self._cov_mat = np.diag(self._sig_arr**2)
            # Si hay bloques de covarianza, sustituir bloques correspondientes
            # (implementación simplificada: asume que los datasets están en orden)

        self._inv_cov = self._safe_inv_cov(self._cov_mat)

    def load_data(self) -> None:
        """Datos embebidos."""
        pass

    def get_requirements(self):
        return ["H0", "Om", "sigma8"]

    def compute_loglike(self, params: dict, **kwargs) -> float:
        """
        Calcula ln L de f σ₈.

        Parámetros requeridos:
          H0     : [km/s/Mpc]
          Om     : Ωm
          sigma8 : σ₈(z=0)
          Ok     : Ωk (default 0)
          w0, wa : energía oscura (default ΛCDM)

        Returns
        -------
        float: log-likelihood
        """
        H0     = params["H0"]
        Om     = params["Om"]
        sigma8 = params.get("sigma8", 0.8)
        Ok     = params.get("Ok", 0.0)

        try:
            fs8_th = self._compute_fs8_theory(
                H0, Om, Ok, sigma8, params, self._z_arr
            )
        except Exception:
            return -np.inf

        if not np.all(np.isfinite(fs8_th)):
            return -np.inf

        delta = fs8_th - self._fs8_arr
        chi2  = float(delta @ self._inv_cov @ delta)

        # Constante de normalización
        sign, logdet = np.linalg.slogdet(2.0 * np.pi * self._cov_mat)
        log_norm = -0.5 * logdet if sign > 0 else 0.0

        return float(-0.5 * chi2 + log_norm)

    # ── Cálculo teórico de f*sigma8 ───────────────────────────────────────────

    def _Om_z(self, z: float, Om: float, Ok: float, Or: float,
               params: dict) -> float:
        """Ωm(z) = Ωm (1+z)³ / E²(z)"""
        Or = Or if Or else 0.0
        Ol = 1.0 - Om - Ok - Or
        w0 = params.get("w0", params.get("w", -1.0))
        wa = params.get("wa", 0.0)
        f_de = (1+z)**(3*(1+w0+wa)) * np.exp(-3*wa*z/(1+z))
        E2 = Om*(1+z)**3 + Or*(1+z)**4 + Ok*(1+z)**2 + Ol*f_de
        if E2 <= 0:
            return 0.0
        return Om * (1+z)**3 / E2

    def _compute_fs8_theory(
        self,
        H0: float, Om: float, Ok: float,
        sigma8_0: float, params: dict,
        z_arr: np.ndarray,
    ) -> np.ndarray:
        """
        Calcula f(z) * σ₈(z) para cada z en z_arr.

        Modos:
          simple: f(z) = Ωm(z)^γ, σ₈(z) = σ₈,0 * D(z)/D(0)
          ode   : integra ec. de crecimiento δ'' + (2+f')δ' - 3/2 Ωm E² δ = 0
        """
        h  = H0 / 100.0
        Or = 4.1822e-5 / h**2   # radiación total

        if self.growth_mode == "simple":
            # Factor de crecimiento lineal D(z) vía integración numérica
            # D(z) ∝ H(z) ∫_z^∞ dz' / (H(z')(1+z'))³
            def _E(z, p=params):
                Ol = 1.0 - Om - Ok - Or
                w0 = p.get("w0", p.get("w", -1.0))
                wa = p.get("wa", 0.0)
                f_de = (1+z)**(3*(1+w0+wa)) * np.exp(-3*wa*z/(1+z))
                return np.sqrt(
                    Om*(1+z)**3 + Or*(1+z)**4 + Ok*(1+z)**2 + Ol*f_de
                )

            # Normalizar D(0) = 1
            D_arr = np.array([
                self._growth_factor(zp, Om, Ok, Or, params) for zp in z_arr
            ])
            D0    = self._growth_factor(0.0, Om, Ok, Or, params)

            fs8_arr = np.zeros(len(z_arr))
            for i, z in enumerate(z_arr):
                f_z  = self._Om_z(z, Om, Ok, Or, params) ** self.gamma
                sig8_z = sigma8_0 * D_arr[i] / D0
                fs8_arr[i] = f_z * sig8_z

            return fs8_arr

        else:
            # Modo ODE — integrar D + f desde a=0 a cada z
            return self._fs8_from_ode(Om, Ok, Or, sigma8_0, params, z_arr)

    def _growth_factor(
        self, z: float, Om: float, Ok: float, Or: float, params: dict
    ) -> float:
        """
        Factor de crecimiento D(z) por el integral de Carroll, Press & Turner (1992):
          D(z) ∝ H(z) ∫_z^∞ dz' / [H(z')]³ / (1+z')

        Normalizado a D(z=0) = 1 (se cancela en el cociente D(z)/D(0)).
        """
        Ol = 1.0 - Om - Ok - Or
        w0 = params.get("w0", params.get("w", -1.0))
        wa = params.get("wa", 0.0)

        def _E2(zp):
            f_de = (1+zp)**(3*(1+w0+wa)) * np.exp(-3*wa*zp/(1+zp))
            return Om*(1+zp)**3 + Or*(1+zp)**4 + Ok*(1+zp)**2 + Ol*f_de

        def integrand(zp):
            E2_val = _E2(zp)
            if E2_val <= 0:
                return 0.0
            return (1.0 + zp) / E2_val**(1.5)

        # Integral desde z a z_max (truncada en 30 para convergencia)
        z_max = max(30.0, z + 20.0)
        integral, _ = quad(integrand, z, z_max,
                           epsabs=1e-8, epsrel=1e-8, limit=200)

        E_z = np.sqrt(_E2(z))
        if E_z <= 0:
            return 0.0

        return E_z * integral

    def _fs8_from_ode(
        self, Om: float, Ok: float, Or: float,
        sigma8_0: float, params: dict,
        z_arr: np.ndarray,
    ) -> np.ndarray:
        """
        Integra la ecuación de crecimiento lineal en escala de factor a.

        d²δ/dτ² + (2 - q) * H * dδ/dτ - 3/2 * Ωm * H² * δ = 0

        Parametrizado en términos de u = D y v = dD/dlna:
          du/dlna = v
          dv/dlna = -(2 + dlnH/dlna) * v + 3/2 * Ωm(a) * u
        """
        Ol = 1.0 - Om - Ok - Or
        w0 = params.get("w0", params.get("w", -1.0))
        wa = params.get("wa", 0.0)

        def _E2(a):
            z_a = 1.0/a - 1.0
            f_de = a**(-3*(1+w0+wa)) * np.exp(-3*wa*(1-a))
            return Om/a**3 + Or/a**4 + Ok/a**2 + Ol*f_de

        def growth_ode(y, lna):
            a = np.exp(lna)
            u, v = y
            E2 = _E2(a)
            if E2 <= 0:
                return [v, 0.0]
            E = np.sqrt(E2)
            # dln E/dlna
            a_p  = a * (1.0 + 1e-5)
            dE2  = (_E2(a_p) - E2) / (a * 1e-5)
            dlnH = 0.5 * dE2 / E2

            Om_a   = Om / (a**3 * E2)
            dv_dlna = -(2.0 + dlnH) * v + 1.5 * Om_a * u
            return [v, dv_dlna]

        # Condiciones iniciales en a_i << 1 (EdS: D ∝ a, f = 1)
        a_i   = 1e-4
        lna_i = np.log(a_i)
        u0    = a_i   # D(a_i) ∝ a en EdS
        v0    = a_i   # dD/dlna = D en EdS (f = 1)

        # Puntos de evaluación
        a_arr   = 1.0 / (1.0 + z_arr)
        lna_eval = np.log(a_arr)
        lna_span = np.sort(np.concatenate([[lna_i], lna_eval]))
        lna_span = np.unique(lna_span)

        sol = odeint(growth_ode, [u0, v0], lna_span,
                     rtol=1e-8, atol=1e-10)

        # Interpolar en los z de interés
        D_arr = np.interp(lna_eval, lna_span, sol[:, 0])
        f_arr = np.interp(lna_eval, lna_span, sol[:, 1]) / D_arr

        # Normalizar D(z=0)
        D0 = np.interp(0.0, lna_span, sol[:, 0])

        fs8_arr = f_arr * sigma8_0 * D_arr / D0
        return fs8_arr
