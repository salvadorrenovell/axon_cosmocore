# =============================================================================
# axon/data/mock_generator.py
#
# Generador de datos observacionales sintéticos para:
#   - Tests unitarios sin datos reales
#   - Análisis de sesgo y cobertura de intervalos de credibilidad
#   - Simulaciones de experimentos futuros (e.g., LSST, Euclid)
#
# FILOSOFÍA:
#   Los datos se generan a partir de un modelo "verdadero" conocido,
#   añadiendo ruido gaussiano con la covarianza del survey.
#   Esto permite verificar que el motor recupera los parámetros correctos.
#
# SURVEYS SIMULADOS:
#   - SNIa: tipo Pantheon+ (1701 SNe, z ∈ [0.01, 2.26])
#   - BAO: tipo BOSS+DESI (10 bins en z)
#   - H0: medición local gaussiana
# =============================================================================

from __future__ import annotations
import os
import numpy as np
import pandas as pd
from scipy.integrate import quad
from typing import Dict, Optional, Tuple

from axon.core.constants import C_LIGHT


# ── Cosmología de referencia (Planck 2018 TT,TE,EE+lowE) ─────────────────────

FIDUCIAL_LCDM = {
    "H0":    67.66,
    "Om":    0.3111,
    "Obh2":  0.02242,
    "Och2":  0.11933,
    "Ok":    0.0,
    "w":    -1.0,
    "w0":   -1.0,
    "wa":    0.0,
    "sigma8": 0.8102,
    "rd":    147.09,   # Mpc
}

FIDUCIAL_CPL = {
    **FIDUCIAL_LCDM,
    "w0": -0.9, "wa": 0.3,
    "H0": 67.5, "Om": 0.315,
}


class MockCosmology:
    """
    Cosmología simple para generación de mocks. Sin caché, sin optimizaciones.
    Solo usada internamente por el generador.
    """

    def __init__(self, params: dict):
        self.H0  = params["H0"]
        self.Om  = params["Om"]
        self.Ok  = params.get("Ok", 0.0)
        self.w0  = params.get("w0", params.get("w", -1.0))
        self.wa  = params.get("wa", 0.0)
        self.h   = self.H0 / 100.0

        Or_h2    = 4.1822e-5
        self.Or  = Or_h2 / self.h**2
        self.Ol  = 1.0 - self.Om - self.Ok - self.Or

    def E_z(self, z: float) -> float:
        if self.w0 == -1.0 and self.wa == 0.0:
            return np.sqrt(
                self.Om*(1+z)**3 + self.Or*(1+z)**4
                + self.Ok*(1+z)**2 + self.Ol
            )
        else:
            f_de = (1+z)**(3*(1+self.w0+self.wa)) * np.exp(-3*self.wa*z/(1+z))
            return np.sqrt(
                self.Om*(1+z)**3 + self.Or*(1+z)**4
                + self.Ok*(1+z)**2 + self.Ol * f_de
            )

    def comoving_distance(self, z: float) -> float:
        """χ(z) [Mpc]"""
        integrand = lambda zp: C_LIGHT / (self.H0 * self.E_z(zp))
        result, _ = quad(integrand, 0.0, z,
                          epsabs=1e-10, epsrel=1e-10, limit=200)
        return result

    def luminosity_distance(self, z: float) -> float:
        """D_L(z) [Mpc]"""
        chi = self.comoving_distance(z)
        if abs(self.Ok) < 1e-6:
            D_C = chi
        elif self.Ok > 0:
            K = np.sqrt(self.Ok)
            D_C = C_LIGHT / (self.H0 * K) * np.sinh(K * chi * self.H0 / C_LIGHT)
        else:
            K = np.sqrt(-self.Ok)
            D_C = C_LIGHT / (self.H0 * K) * np.sin(K * chi * self.H0 / C_LIGHT)
        return (1.0 + z) * D_C

    def mu(self, z: float) -> float:
        """Módulo de distancia μ(z) [mag]"""
        D_L = self.luminosity_distance(z)
        if D_L <= 0:
            return np.nan
        return 5.0 * np.log10(D_L) + 25.0

    def D_V(self, z: float) -> float:
        """
        Distancia de volumen esférico BAO:
        D_V(z) = [D_C²(z) * c*z/H(z)]^{1/3}   [Mpc]
        """
        D_C = self.comoving_distance(z)
        H_z = self.H0 * self.E_z(z)
        return (D_C**2 * C_LIGHT * z / H_z) ** (1.0/3.0)

    def H(self, z: float) -> float:
        """H(z) [km/s/Mpc]"""
        return self.H0 * self.E_z(z)


# ── Generador de mocks SNIa ────────────────────────────────────────────────────

class MockSNIaGenerator:
    """
    Genera catálogo sintético de SNIa tipo Pantheon+.

    Las magnitudes se generan como:
      μ_obs = μ_th(z) + M_B + ε_stat + ε_sys
      ε_stat ~ N(0, σ_stat)
      ε_sys  ~ N(0, σ_sys) (correlacionado entre SNe del mismo redshift bin)
    """

    # Distribución de redshifts típica de Pantheon+
    _Z_BINS = np.concatenate([
        np.linspace(0.01, 0.1,  100),  # SNe cercanas
        np.linspace(0.1,  0.5,  500),  # zona de oro
        np.linspace(0.5,  1.0,  600),  # z medio
        np.linspace(1.0,  2.26, 501),  # alto redshift
    ])

    def __init__(
        self,
        params:    dict = None,
        n_sne:     int  = 1701,
        sigma_mu:  float = 0.12,   # error fotométrico típico por SNe [mag]
        seed:      int  = 42,
    ):
        self.cosmo    = MockCosmology(params or FIDUCIAL_LCDM)
        self.n_sne    = n_sne
        self.sigma_mu = sigma_mu
        self.rng      = np.random.default_rng(seed)

    def generate(
        self,
        output_dir:    Optional[str] = None,
        M_B_true:      float = -19.30,
    ) -> Dict[str, np.ndarray]:
        """
        Genera el catálogo mock de SNIa.

        Returns
        -------
        dict con claves: 'z', 'mu_obs', 'mu_err', 'mu_th', 'cov_matrix'
        Y opcionalmente guarda CSV y covarianza numpy en output_dir.
        """
        # Muestrear redshifts de la distribución
        z_arr = self.rng.choice(self._Z_BINS, size=self.n_sne, replace=True)
        z_arr = np.sort(z_arr)
        # Añadir dispersión aleatoria pequeña dentro de cada bin
        z_arr += self.rng.uniform(-0.005, 0.005, size=self.n_sne)
        z_arr = np.clip(z_arr, 0.01, 2.30)

        # Módulo de distancia teórico
        mu_th = np.array([self.cosmo.mu(z) for z in z_arr])

        # Ruido intrínseco + fotométrico
        sigma_arr = np.full(self.n_sne, self.sigma_mu)
        # Las SNe de bajo z tienen error algo mayor (peculiar velocities)
        sigma_arr[z_arr < 0.05] = np.sqrt(self.sigma_mu**2 + (300/3e5/np.log(10)*5)**2)

        noise   = self.rng.normal(0.0, sigma_arr)
        mu_obs  = mu_th + M_B_true + noise   # observado = teórico + M_B + ruido

        # Covarianza: diagonal stat + bloque sistemático simple
        cov = np.diag(sigma_arr**2)
        # Añadir correlación sistemática a nivel de survey (~0.02 mag)
        sigma_sys = 0.02
        cov += sigma_sys**2   # covarianza constante (sys no correlacionada simplificada)

        result = {
            "z":          z_arr,
            "mu_obs":     mu_obs,
            "mu_err":     sigma_arr,
            "mu_th":      mu_th,
            "M_B_true":   M_B_true,
            "cov_matrix": cov,
            "params":     dict(self.cosmo.__dict__),
        }

        if output_dir:
            self._save(result, output_dir)

        return result

    def _save(self, result: dict, output_dir: str) -> None:
        """Guarda el mock en el formato esperado por PantheonLikelihood."""
        os.makedirs(output_dir, exist_ok=True)

        # CSV compatible con PantheonLikelihood
        df = pd.DataFrame({
            "zHD":     result["z"],
            "MU_SH0ES":result["mu_obs"],
            "MU_ERR":  result["mu_err"],
        })
        df.to_csv(os.path.join(output_dir, "pantheon_plus.csv"), index=False)

        # Matriz de covarianza
        np.save(os.path.join(output_dir, "pantheon_cov.npy"), result["cov_matrix"])

        print(
            f"[mock] SNIa guardado: {output_dir}/pantheon_plus.csv "
            f"({len(result['z']):,} SNe)"
        )


# ── Generador de mocks BAO ─────────────────────────────────────────────────────

class MockBAOGenerator:
    """
    Genera mediciones sintéticas de BAO tipo BOSS+DESI.

    Genera D_V(z)/r_d para un conjunto de redshifts con ruido gaussiano.
    """

    # z, sigma(DV/rd) [fracción de precisión del survey]
    _SURVEY_SPEC = [
        (0.15,  0.04),   # MGS
        (0.38,  0.012),  # BOSS LOWZ
        (0.51,  0.010),  # BOSS CMASS
        (0.61,  0.009),  # BOSS CMASS-2
        (0.698, 0.015),  # eBOSS ELG
        (0.835, 0.010),  # eBOSS
        (1.48,  0.020),  # eBOSS QSO
        (2.33,  0.015),  # Ly-α forest
        (0.51,  0.008),  # DESI BGS
        (1.49,  0.012),  # DESI QSO
    ]

    def __init__(self, params: dict = None, seed: int = 42):
        self.cosmo = MockCosmology(params or FIDUCIAL_LCDM)
        self.rng   = np.random.default_rng(seed)
        # Extraer rd de los params si está disponible
        self.rd = params.get("rd", 147.09) if params else 147.09

    def generate(
        self,
        output_dir: Optional[str] = None,
    ) -> Dict[str, np.ndarray]:
        """
        Genera el catálogo mock de BAO.

        Returns dict con z, DV_rd_obs, DV_rd_err, DV_rd_th
        """
        z_arr       = np.array([s[0] for s in self._SURVEY_SPEC])
        prec_arr    = np.array([s[1] for s in self._SURVEY_SPEC])

        DV_th = np.array([self.cosmo.D_V(z) / self.rd for z in z_arr])

        # Añadir ruido gaussiano fraccional
        sigma_arr = prec_arr * DV_th
        noise     = self.rng.normal(0.0, sigma_arr)
        DV_obs    = DV_th + noise

        result = {
            "z":         z_arr,
            "DV_rd_obs": DV_obs,
            "DV_rd_err": sigma_arr,
            "DV_rd_th":  DV_th,
            "rd_true":   self.rd,
        }

        if output_dir:
            self._save(result, output_dir)

        return result

    def _save(self, result: dict, output_dir: str) -> None:
        """Guarda el mock en el formato esperado por BAOLikelihood."""
        os.makedirs(output_dir, exist_ok=True)

        # El BAOLikelihood usa datos hardcoded, pero este archivo puede
        # usarse para tests directos
        df = pd.DataFrame({
            "z":       result["z"],
            "DV_rd":   result["DV_rd_obs"],
            "sigma":   result["DV_rd_err"],
        })
        df.to_csv(os.path.join(output_dir, "bao_mock.csv"), index=False)
        print(f"[mock] BAO guardado: {output_dir}/bao_mock.csv ({len(result['z'])} puntos)")


# ── Función de conveniencia ────────────────────────────────────────────────────

def generate_all_mocks(
    params: dict = None,
    output_dir: str = "data/mock",
    seed: int = 42,
) -> Dict[str, dict]:
    """
    Genera todos los mocks (SNIa + BAO) en un solo comando.

    Parameters
    ----------
    params     : parámetros de la cosmología fiducial
    output_dir : directorio de salida
    seed       : semilla aleatoria

    Returns
    -------
    dict con mocks generados
    """
    p = params or FIDUCIAL_LCDM

    snia_gen = MockSNIaGenerator(params=p, seed=seed)
    bao_gen  = MockBAOGenerator(params=p, seed=seed + 1)

    mocks = {
        "snia": snia_gen.generate(output_dir=output_dir),
        "bao":  bao_gen.generate(output_dir=output_dir),
    }

    print(
        f"\n[mock] Todos los mocks generados en '{output_dir}':\n"
        f"  SNIa: {len(mocks['snia']['z']):,} supernovas\n"
        f"  BAO:  {len(mocks['bao']['z'])} mediciones\n"
        f"  Fiducial: H0={p['H0']}, Om={p['Om']}"
    )

    return mocks
