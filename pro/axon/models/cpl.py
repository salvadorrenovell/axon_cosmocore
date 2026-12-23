from dataclasses import dataclass

@dataclass
class CPLModel:
    """Chevallier-Polarski-Linder parametrization."""
    H0: float = 67.4
    Omega_m: float = 0.315
    Omega_L: float = 0.685
    w0: float = -1.0
    wa: float = 0.0

    def get_params(self):
        return {
            'H0': self.H0,
            'Om': self.Omega_m,
            'w': self.w0,
            'wa': self.wa
        }
