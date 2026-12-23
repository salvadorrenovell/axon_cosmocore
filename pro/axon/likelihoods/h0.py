# =============================================================================
# axon/likelihoods/h0.py
#
# Likelihood gaussiana para H0 local.
#
# Mediciones implementadas:
#   - SH0ES 2022 (Riess et al. 2022, ApJL 934, L7): H0 = 73.04 ± 1.04 km/s/Mpc
#   - SH0ES 2021 (Riess et al. 2021):                H0 = 73.2 ± 1.3
#   - H0LiCOW (Wong et al. 2020):                    H0 = 73.3 ± 1.76
#   - TDCOSMO (Birrer et al. 2020):                  H0 = 74.2 ± 1.6
#   - Megamaser Cosmology Project (Pesce et al. 2020): H0 = 73.9 ± 3.0
#   - CCHP/TRGB (Freedman et al. 2021):              H0 = 69.8 ± 1.7
#
# La tensión de Hubble (H0 local vs Planck 2018: 67.27 ± 0.60) es ~5σ.
# AXON puede cuantificar esta tensión combinando cualquier subconjunto.
#
# REFERENCIA:
#   Riess et al. (2022) ApJL 934, L7
#   Verde, Treu & Riess (2019) NatAst 3, 891 — review de la tensión H0
# =============================================================================

from __future__ import annotations
import numpy as np
from axon.likelihoods.base import LikelihoodBase


# Catálogo de mediciones de H0 local
H0_MEASUREMENTS = {
    "shoes_2022": {
        "H0": 73.04, "sigma": 1.04,
        "reference": "Riess et al. (2022) ApJL 934, L7",
        "method": "Cepheids + SNIa",
    },
    "shoes_2021": {
        "H0": 73.20, "sigma": 1.30,
        "reference": "Riess et al. (2021) ApJL 908, L6",
        "method": "Cepheids + SNIa",
    },
    "h0licow": {
        "H0": 73.30, "sigma": 1.76,
        "reference": "Wong et al. (2020) MNRAS 498, 1420",
        "method": "Strong lensing time delays",
    },
    "tdcosmo": {
        "H0": 74.20, "sigma": 1.60,
        "reference": "Birrer et al. (2020) A&A 643, A165",
        "method": "TDCOSMO (lensing + kinematics)",
    },
    "megamaser": {
        "H0": 73.90, "sigma": 3.00,
        "reference": "Pesce et al. (2020) ApJL 891, L1",
        "method": "Megamaser Cosmology Project",
    },
    "cchp_trgb": {
        "H0": 69.80, "sigma": 1.70,
        "reference": "Freedman et al. (2021) ApJ 919, 16",
        "method": "TRGB (Tip of the Red Giant Branch)",
    },
    "cchp_trgb_calibrated": {
        "H0": 72.53, "sigma": 2.10,
        "reference": "Scolnic et al. (2023)",
        "method": "TRGB recalibrado con geometría MW",
    },
}

# Planck 2018 (CMB) — para cuantificar tensión
H0_PLANCK_2018 = {"H0": 67.27, "sigma": 0.60,
                   "reference": "Planck Collaboration (2020) A&A 641, A6"}


class H0Likelihood(LikelihoodBase):
    """
    Likelihood gaussiana simple para la medición local de H0.

    ln L = -0.5 * [(H0_model - H0_obs)^2 / sigma^2 + ln(2π σ²)]

    El término constante ln(2π σ²) no afecta la inferencia de parámetros
    pero sí la evidencia bayesiana Z. Se incluye para cálculos correctos de Z.

    Parameters
    ----------
    measurement : str
        Clave del catálogo H0_MEASUREMENTS. Default: 'shoes_2022'
    data_dir : str
        No se usa (datos embebidos), pero requerido por la interfaz base.
    h0_val : float, optional
        Valor personalizado de H0 (sobreescribe measurement).
    h0_sigma : float, optional
        Incertidumbre personalizada (requerido si h0_val se especifica).
    """

    def __init__(
        self,
        measurement: str = "shoes_2022",
        data_dir:    str = "data",
        h0_val:      float = None,
        h0_sigma:    float = None,
    ):
        super().__init__(data_dir=data_dir)
        self.measurement = measurement

        if h0_val is not None:
            if h0_sigma is None or h0_sigma <= 0:
                raise ValueError(
                    "h0_sigma debe especificarse y ser > 0 junto con h0_val."
                )
            self._H0_obs   = float(h0_val)
            self._sigma_H0 = float(h0_sigma)
            self._reference = "Custom"
        elif measurement in H0_MEASUREMENTS:
            data = H0_MEASUREMENTS[measurement]
            self._H0_obs   = data["H0"]
            self._sigma_H0 = data["sigma"]
            self._reference = data["reference"]
        else:
            raise ValueError(
                f"Medición '{measurement}' no reconocida. "
                f"Disponibles: {list(H0_MEASUREMENTS.keys())}"
            )

    def load_data(self) -> None:
        """Los datos están embebidos en el catálogo — no se carga archivo."""
        pass

    def get_requirements(self):
        """Solo requiere H0."""
        return ["H0"]

    def compute_loglike(self, params: dict, **kwargs) -> float:
        """
        Calcula ln L(H0 | H0_obs, σ).

        Parameters
        ----------
        params : dict con clave 'H0'

        Returns
        -------
        float: log-likelihood (incluyendo constante normalización)
        """
        H0_model = params.get("H0")
        if H0_model is None:
            raise KeyError("params debe contener 'H0'.")

        delta  = H0_model - self._H0_obs
        sigma2 = self._sigma_H0 ** 2

        # Incluir constante de normalización para evidencia correcta
        ll = -0.5 * (delta**2 / sigma2 + np.log(2.0 * np.pi * sigma2))
        return float(ll)

    def tension_with_planck(self, H0_model: float, H0_sigma_model: float = 0.0) -> float:
        """
        Calcula la tensión en sigmas entre H0_model y Planck 2018.

        Tensión = |H0_model - H0_planck| / sqrt(σ²_model + σ²_planck)

        Parameters
        ----------
        H0_model       : valor central del posterior de H0
        H0_sigma_model : incertidumbre del posterior (0 si se ignora)

        Returns
        -------
        float: tensión en sigma
        """
        H0_pl = H0_PLANCK_2018["H0"]
        sig_pl = H0_PLANCK_2018["sigma"]

        sigma_total = np.sqrt(H0_sigma_model**2 + sig_pl**2)
        tension = abs(H0_model - H0_pl) / sigma_total
        return float(tension)

    def __repr__(self) -> str:
        return (
            f"H0Likelihood(H0_obs={self._H0_obs:.2f} ± {self._sigma_H0:.2f} km/s/Mpc, "
            f"ref='{self._reference}')"
        )


class H0CombinedLikelihood(LikelihoodBase):
    """
    Combinación de múltiples mediciones de H0 local.

    Cuando las mediciones son independientes:
      ln L_combined = Σ_i ln L_i

    Permite incluir o excluir mediciones específicas para estudiar robustez.
    """

    def __init__(
        self,
        measurements: list = None,
        data_dir: str = "data",
    ):
        super().__init__(data_dir=data_dir)

        if measurements is None:
            measurements = ["shoes_2022"]

        self._likelihoods = [
            H0Likelihood(m, data_dir=data_dir) for m in measurements
        ]
        self._measurement_names = measurements

    def load_data(self) -> None:
        pass

    def get_requirements(self):
        return ["H0"]

    def compute_loglike(self, params: dict, **kwargs) -> float:
        return sum(ll.compute_loglike(params) for ll in self._likelihoods)

    def __repr__(self) -> str:
        return f"H0CombinedLikelihood(measurements={self._measurement_names})"
