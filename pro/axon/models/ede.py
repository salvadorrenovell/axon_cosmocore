from dataclasses import dataclass

@dataclass
class EDEModel:
    """Early Dark Energy model."""
    H0: float = 67.4
    Omega_m: float = 0.315
    f_ede: float = 0.07  # Fraction of EDE
    log10_z_c: float = 3.5  # Critical redshift

    def get_params(self):
        # Mapeo a parámetros que CAMB entienda (si soporta EDE, si no, requiere hack)
        # Por ahora devolvemos estructura básica
        return {
            'H0': self.H0,
            'Om': self.Omega_m,
            'f_ede': self.f_ede,
            'z_c': 10**self.log10_z_c
        }
