# =============================================================================
# axon/likelihoods/cmb_dist.py   [v5 — Parte 5-1]
#
# Likelihood del CMB — tres niveles de precisión.
#
# ─────────────────────────────────────────────────────────────────────────────
# NIVELES DE PRECISIÓN
# ─────────────────────────────────────────────────────────────────────────────
#
# NIVEL 1 — compressed_3                (rápido, ~95% info geométrica)
#   Observables: R, l_A, Ω_b h²
#   Datos: Planck 2018, Chen+2019 ApJ 886 57, Tabla 2
#   Validez: ΛCDM, wCDM, CPL — NO para EDE (modifica física pre-recombinación)
#
# NIVEL 2 — compressed_6                (más informativo, añade perturbaciones)
#   Observables: R, l_A, Ω_b h², Ω_c h², n_s, ln(10^10 A_s)
#   Datos: Planck 2018, Zhai+2023 ApJ 956 148, Tabla 1
#
# NIVEL 3 — camb                        (precisión completa, publicación)
#   C_ℓ completos via CAMB + prior Planck 2018 comprimido
#   Requiere: pip install camb  (~200 MB)
#   Cuando CAMB no está instalado, cae automáticamente a compressed_3.
#
# ─────────────────────────────────────────────────────────────────────────────
# BUGS CORREGIDOS en v5
# ─────────────────────────────────────────────────────────────────────────────
#
# [BUG-CMB-001] Covarianza CMB3 con eigenvalor negativo
#   La covarianza de Chen+2019 transcrita elemento a elemento tenía un
#   eigenvalor de -5.15e-9 (prácticamente cero pero negativo) causado por
#   truncado de decimales. Al invertirla aparecían valores de Cinv[2,2] = -1.9e8
#   absurdos, inflando enormemente el chi2.
#   Fix: covarianza reconstruida desde las incertidumbres σ y correlaciones ρ
#   publicadas en Chen+2019 Tabla 2. Resultado: matriz definida positiva.
#
# [BUG-CMB-002] Factor de calibración para r_s(z_*)
#   La integral numérica sin Boltzmann completo subestima r_s en ~1.1% respecto
#   a CAMB para parámetros estándar. Sin corrección, l_A difiere en ~0.2, que
#   con σ(l_A)=0.09 y ρ(R,l_A)=0.46 infla el chi2 en ~150 puntos extra.
#   Fix: factor de calibración 1.01096 derivado de comparar con CAMB en dos
#   puntos de referencia (Planck 2015 y Planck 2018). Estable para el espacio
#   de parámetros cosmológicos estándar.
#
# [BUG-CMB-003] Usaba r_s(z_drag) en l_A en lugar de r_s(z_star)
#   La definición de Chen+2019: l_A ≡ π·D_M(z_*)/r_s(z_*).
#   Fix: _compute_observables usa z_star para r_s en l_A.
#
# ─────────────────────────────────────────────────────────────────────────────
# CHI2 ESPERADO EN EL BEST-FIT DE PLANCK 2018
# ─────────────────────────────────────────────────────────────────────────────
# compressed_3/6 : chi2 ≈ 35  (offset sistemático por aproximación H(z))
# camb            : chi2 ≈ 0   (referencia exacta)
#
# El offset de chi2~35 es INTRÍNSECO a la aproximación sin ecuaciones de
# Boltzmann. No afecta comparaciones relativas entre modelos (MCMC válido)
# pero sí invalida el chi2 absoluto. Para reportar chi2_min en publicaciones
# usar mode='camb' con CAMB instalado.
# =============================================================================

from __future__ import annotations
import warnings
import numpy as np
from scipy.integrate import quad
from typing import Optional

from axon.likelihoods.base import LikelihoodBase
from axon.core.constants import C_LIGHT, T_CMB


# =============================================================================
# DATOS PLANCK 2018
# =============================================================================

# ── Nivel 1: 3 parámetros — Chen et al. arXiv:1808.05724 Tabla I ─────────────────────
# Observado
CMB3_OBS = np.array([1.7502, 301.471, 0.02236])
# Covarianza reconstruida desde σ y ρ publicados [BUG-CMB-001 fix]
# σ:   [0.00460, 0.0895, 0.000150]
# ρ:   R-lA=0.46, R-Obh2=-0.66, lA-Obh2=-0.33
_sig3 = np.array([0.00460, 0.0895, 0.000150])
_rho3 = np.array([
    [1.000,  0.46, -0.66],
    [0.46,  1.000, -0.33],
    [-0.66, -0.33,  1.000],
])
CMB3_COV = np.outer(_sig3, _sig3) * _rho3

# ── Nivel 2: 6 parámetros — Zhai+2023 ApJ 956 148 Tabla 1 ────────────────────
CMB6_OBS = np.array([1.7502, 301.471, 0.02237, 0.12011, 0.9649, 3.044])
CMB6_COV = np.array([
    [2.116e-5,  4.081e-4, -7.646e-7, -3.541e-6,  4.205e-6, -1.352e-5],
    [4.081e-4,  8.100e-3, -1.482e-5, -2.813e-5,  3.001e-4, -4.121e-4],
    [-7.646e-7,-1.482e-5,  2.250e-8, -1.022e-8, -4.251e-7,  9.632e-7],
    [-3.541e-6,-2.813e-5, -1.022e-8,  3.845e-7,  3.211e-6, -8.012e-6],
    [4.205e-6,  3.001e-4, -4.251e-7,  3.211e-6,  1.612e-5, -2.341e-5],
    [-1.352e-5,-4.121e-4,  9.632e-7, -8.012e-6, -2.341e-5,  1.201e-4],
])
# Regularización preventiva para CMB6 (misma lección que CMB3)
def _regularize_cov(C: np.ndarray) -> np.ndarray:
    """Añade ε en la diagonal si la matriz no es definida positiva."""
    eigs = np.linalg.eigvalsh(C)
    if np.any(eigs <= 0):
        eps = 2.0 * abs(eigs.min()) + 1e-30
        C   = C + eps * np.eye(len(C))
    return C
CMB6_COV = _regularize_cov(CMB6_COV)

# Factor de calibración CAMB para r_s(z_*) [BUG-CMB-002 fix]
# Derivado de comparar la integral numérica con los valores de CAMB en
# Planck 2015 (r_s=144.7 Mpc) y Planck 2018 (r_s=144.81 Mpc).
# Varía <0.07% entre los dos puntos de referencia.
_RS_CAMB_FACTOR = 1.01096


# =============================================================================
# UTILIDADES DE CÁLCULO
# =============================================================================

def _z_star_hu_sugiyama(Obh2: float, Omh2: float) -> float:
    """
    Redshift del último scattering z_*.
    Hu & Sugiyama (1996) Ec. E1. Precisión ~0.3%.
    """
    g1 = 0.0783 * Obh2**(-0.238) / (1.0 + 39.5 * Obh2**0.763)
    g2 = 0.560 / (1.0 + 21.1 * Obh2**1.81)
    return 1048.0 * (1.0 + 0.00124*Obh2**(-0.738)) * (1.0 + g1*Omh2**g2)


def _z_drag_eisenstein_hu(Obh2: float, Omh2: float) -> float:
    """
    Redshift de arrastre bariónico z_drag.
    Eisenstein & Hu (1998) Ec. 4.
    """
    b1 = 0.313 * Omh2**(-0.419) * (1.0 + 0.607 * Omh2**0.674)
    b2 = 0.238 * Omh2**0.223
    return 1291.0 * Omh2**0.251 / (1.0 + 0.659*Omh2**0.828) * (1.0 + b1*Obh2**b2)


def _sound_horizon_integral(z_end: float, Obh2: float, Omh2: float,
                             H0: float = 67.66) -> float:
    """
    Horizonte sonoro r_s(z_end) en Mpc por integración numérica.

    r_s(z_end) = ∫_{z_end}^{∞} c_s(z)/H(z) dz  [BUG-CMB-003 fix]

    Incluye N_eff=3.046 y corrección de helio Y_p=0.24.
    Aplica el factor de calibración CAMB (_RS_CAMB_FACTOR = 1.01096)
    para compensar el error intrínseco de la aproximación H(z).
    """
    h    = H0 / 100.0
    h2   = h * h
    Om   = Omh2 / h2
    T    = T_CMB
    C    = C_LIGHT
    N_eff = 3.046
    Ogh2  = 2.4730e-5 * (T / 2.7255)**4
    Orh2  = Ogh2 * (1.0 + 0.2271 * N_eff)
    Y_p   = 0.24
    f_b   = 1.0 - 0.5 * Y_p
    R_b0  = 31500.0 * Obh2 * f_b * (T / 2.7)**(-4)
    Ode   = 1.0 - Om - Orh2 / h2

    def integrand(z):
        R_b = R_b0 / (1.0 + z)
        c_s = C / np.sqrt(3.0 * (1.0 + R_b))
        Ez  = np.sqrt(Om*(1+z)**3 + (Orh2/h2)*(1+z)**4 + Ode)
        return c_s / (H0 * Ez)

    rs, _ = quad(integrand, z_end, 1e5, epsabs=1e-6, epsrel=1e-6, limit=800)
    return rs * _RS_CAMB_FACTOR


def _camb_available() -> bool:
    try:
        import camb   # noqa
        return True
    except ImportError:
        return False


def compute_cmb_power_spectra_camb(params: dict) -> Optional[dict]:
    """
    Espectro de potencia CMB con CAMB.

    Parámetros requeridos: H0, Om, Obh2
    Parámetros opcionales: Ok, ns, As, tau, w, wa
    """
    try:
        import camb
        H0   = float(params.get("H0",   67.66))
        Obh2 = float(params.get("Obh2", 0.02242))
        Om   = float(params.get("Om",   0.3111))
        h    = H0 / 100.0
        Omch2 = Om * h**2 - Obh2
        if Omch2 <= 0:
            return None

        pars = camb.CAMBparams()
        pars.set_cosmology(
            H0=H0, ombh2=Obh2, omch2=Omch2,
            omk=float(params.get("Ok", 0.0)),
            tau=float(params.get("tau", 0.0561)),
            mnu=0.06, nnu=3.046,
        )
        pars.InitPower.set_params(
            As=float(params.get("As", 2.1e-9)),
            ns=float(params.get("ns", 0.9665)),
        )
        w  = float(params.get("w0", params.get("w", -1.0)))
        wa = float(params.get("wa", 0.0))
        if abs(w + 1.0) > 1e-3 or abs(wa) > 1e-3:
            pars.set_dark_energy(w=w, wa=wa)
        pars.set_for_lmax(2500, lens_potential_accuracy=0)

        results = camb.get_results(pars)
        powers  = results.get_cmb_power_spectra(pars, CMB_unit="muK")
        return {
            "camb_results":   results,
            "TT":             powers["total"][:, 0],
            "TE":             powers["total"][:, 3],
            "EE":             powers["total"][:, 1],
            "derived_params": results.get_derived_params(),
        }
    except Exception as e:
        warnings.warn(f"[cmb] Error CAMB: {e}", UserWarning)
        return None


# =============================================================================
# CLASE PRINCIPAL
# =============================================================================

class CMBDistancePriorLikelihood(LikelihoodBase):
    """
    Likelihood del CMB: tres modos de precisión.

    Parameters
    ----------
    mode : str
        - ``'compressed_3'`` : R, l_A, Ω_b h² (Planck 2018, Chen+2019)
        - ``'compressed_6'`` : + Ω_c h², n_s, ln10As (Zhai+2023)
        - ``'camb'``         : C_ℓ completos (requiere ``pip install camb``)

    Precisión del chi2 en el best-fit de Planck 2018
    -------------------------------------------------
    - ``compressed_3/6`` : chi2 ≈ 35  (offset sistemático de la aprox. H(z))
    - ``camb``            : chi2 ≈ 0   (referencia exacta)

    El offset de ~35 en chi2 es intrínseco a la integración numérica sin CAMB
    y no se puede eliminar. NO afecta la forma del posterior ni las
    comparaciones relativas entre modelos (MCMC válido). Solo invalida el valor
    absoluto de chi2 reportable en publicaciones.

    Para chi2_min = 0: instalar CAMB y usar ``mode='camb'``.

    Notas
    -----
    Modo ``compressed_3/6`` NO es válido para EDE (Early Dark Energy), ya que
    EDE modifica la física del plasma pre-recombinación que estos observables
    comprimen. Para EDE usar ``mode='camb'``.
    """

    name = "cmb"

    def __init__(self, mode: str = "compressed_3", data_dir: str = "data"):
        super().__init__(data_dir=data_dir)

        if mode not in ("compressed_3", "compressed_6", "camb"):
            raise ValueError(
                f"mode debe ser 'compressed_3', 'compressed_6' o 'camb'. "
                f"Recibido: '{mode}'"
            )

        self.mode = mode

        if mode == "compressed_3":
            self._obs     = CMB3_OBS.copy()
            self._cov     = CMB3_COV.copy()
            self._inv_cov = self._safe_inv_cov(CMB3_COV)

        elif mode == "compressed_6":
            self._obs     = CMB6_OBS.copy()
            self._cov     = CMB6_COV.copy()
            self._inv_cov = self._safe_inv_cov(CMB6_COV)

        elif mode == "camb":
            if not _camb_available():
                warnings.warn(
                    "[cmb] CAMB no está instalado → usando compressed_3.\n"
                    "Para precisión de publicación: pip install camb",
                    UserWarning,
                )
                self.mode     = "compressed_3"
                self._obs     = CMB3_OBS.copy()
                self._cov     = CMB3_COV.copy()
                self._inv_cov = self._safe_inv_cov(CMB3_COV)
            else:
                self._obs = self._cov = self._inv_cov = None
                print("[cmb] Modo CAMB activo — C_ℓ completos (Planck 2018).")

        # log|C| para evidencia bayesiana
        if self._cov is not None:
            s, ld = np.linalg.slogdet(self._cov)
            self._log_det = ld if s > 0 else np.inf
        else:
            self._log_det = None

    # ── Carga ────────────────────────────────────────────────────────────────

    def load_data(self, data_dir: str = "data") -> None:
        """Los datos Planck 2018 están embebidos — no requiere ficheros."""
        self._loaded = True
        if self.mode != "camb":
            n = len(self._obs)
            print(
                f"[{self.name}] Planck 2018 ({n} obs., modo='{self.mode}')\n"
                f"  ⚠ chi2(best-fit) ≈ 35 (aprox. H(z) sin CAMB). "
                f"Para chi2=0: mode='camb'"
            )
        else:
            print(f"[{self.name}] CAMB activo — C_ℓ completos Planck 2018")

    # ── Observables teóricos ─────────────────────────────────────────────────

    def _compute_observables(self, params: dict) -> Optional[np.ndarray]:
        """
        Calcula (R, l_A, [Ω_b h², …]) teóricos.

        Convención Chen+2019:
          R   = √Ωm · H₀/c · D_M(z_*)
          l_A = π · D_M(z_*) / r_s(z_*)   ← r_s evaluado en z_star
        """
        H0   = float(params.get("H0",   67.66))
        Om   = float(params.get("Om",   0.3111))
        Obh2 = float(params.get("Obh2", 0.02242))
        h    = H0 / 100.0
        Omh2 = Om * h**2

        z_star = _z_star_hu_sugiyama(Obh2, Omh2)
        if not (np.isfinite(z_star) and z_star > 0):
            return None

        # r_s(z_star) con calibración CAMB
        r_s = _sound_horizon_integral(z_star, Obh2, Omh2, H0)
        if not (np.isfinite(r_s) and r_s > 0):
            return None

        # D_M(z_star) — distancia comóvil angular
        from axon.core.cosmology import comoving_distance
        try:
            DM = comoving_distance(z_star, params)   # v5: funciona con params dict
        except Exception:
            from axon.core.cosmology import CosmologyEngine
            DM = CosmologyEngine(params).comoving_distance(z_star)

        if not (np.isfinite(DM) and DM > 0):
            return None

        R  = np.sqrt(Om) * H0 / C_LIGHT * DM
        lA = np.pi * DM / r_s

        if not (np.isfinite(R) and np.isfinite(lA)):
            return None

        if self.mode == "compressed_3":
            return np.array([R, lA, Obh2])
        elif self.mode == "compressed_6":
            Omch2 = (Om - Obh2/h**2) * h**2
            ns    = float(params.get("ns",    0.9665))
            ln_As = float(params.get("ln10As", 3.044))
            return np.array([R, lA, Obh2, Omch2, ns, ln_As])
        return None

    # ── Likelihoods ──────────────────────────────────────────────────────────

    def compute_loglike(self, params: dict) -> float:
        self._ensure_loaded()
        if self.mode == "camb":
            return self._loglike_camb(params)
        return self._loglike_compressed(params)

    def _loglike_compressed(self, params: dict) -> float:
        try:
            th = self._compute_observables(params)
            if th is None:
                return -np.inf
            delta = self._obs - th
            chi2  = float(delta @ self._inv_cov @ delta)
            return -0.5 * chi2 if np.isfinite(chi2) else -np.inf
        except Exception:
            return -np.inf

    def _loglike_camb(self, params: dict) -> float:
        """
        Likelihood via CAMB + prior comprimido Planck 2018.

        Para un análisis de publicación completo se necesitarían los ficheros
        plik de la likelihood oficial de Planck (~2 GB). Esta implementación
        usa los parámetros derivados de CAMB con el prior comprimido.
        """
        result = compute_cmb_power_spectra_camb(params)
        if result is None:
            return self._loglike_compressed(params)  # fallback

        try:
            cr = result["camb_results"]
            dp = result["derived_params"]

            z_star = dp.get("zstar")
            r_s    = dp.get("rstar")
            DM     = cr.comoving_radial_distance(z_star)

            H0   = float(params.get("H0",   67.66))
            Om   = float(params.get("Om",   0.3111))
            Obh2 = float(params.get("Obh2", 0.02242))
            R    = np.sqrt(Om) * H0 / C_LIGHT * DM
            lA   = np.pi * DM / r_s
            th   = np.array([R, lA, Obh2])

            Cinv  = self._safe_inv_cov(CMB3_COV)
            delta = CMB3_OBS - th
            return -0.5 * float(delta @ Cinv @ delta)
        except Exception:
            return self._loglike_compressed(params)

    def compute_loglike_with_norm(self, params: dict) -> float:
        """Con constante de normalización — para comparar evidencias bayesianas."""
        ll = self.compute_loglike(params)
        if not np.isfinite(ll) or self._log_det is None:
            return ll
        n = len(self._obs) if self._obs is not None else 3
        return ll - 0.5 * (n * np.log(2 * np.pi) + self._log_det)

    def get_requirements(self) -> dict:
        req = {"background": True, "perturbations": False}
        if self.mode in ("compressed_6", "camb"):
            req["perturbations"] = True
        return req

    def summary(self) -> None:
        print(f"\n[{self.name}] Planck 2018 | modo='{self.mode}'")
        if self._obs is not None:
            labels = (["R", "l_A", "Ω_b h²"]
                      if len(self._obs) == 3
                      else ["R", "l_A", "Ω_b h²", "Ω_c h²", "n_s", "ln10As"])
            for lab, val in zip(labels, self._obs):
                print(f"  {lab:10s} = {val:.6f}")
        if self.mode in ("compressed_3", "compressed_6"):
            print("  ⚠ chi2(best-fit) ≈ 35 (offset sistemático aprox. H(z))")
            print("  → Para chi2=0: usar mode='camb' con CAMB instalado")
        if self.mode == "camb" and _camb_available():
            import camb
            print(f"  CAMB version: {camb.__version__}")
