# =============================================================================
# axon/core/constants.py
# Constantes físicas CODATA 2018 — valores exactos o de máxima precisión.
# =============================================================================

# Velocidad de la luz (exacta por definición SI 2019)
C_LIGHT: float = 299792.458          # km/s

# Constante gravitacional (CODATA 2018)
G_CONST: float = 6.67430e-11         # m³ kg⁻¹ s⁻²

# Temperatura CMB (Fixsen 2009, ApJ 707 916)
T_CMB: float = 2.7255                # K

# Conversión de unidades
MPC_TO_KM: float  = 3.085677581e19   # km por Mpc
MPC_TO_M: float   = 3.085677581e22   # m por Mpc
KM_TO_MPC: float  = 1.0 / MPC_TO_KM
GYR_TO_S: float   = 3.1557600e16     # segundos por Gyr

# Constante de Hubble de referencia
HUBBLE_UNIT: float = 100.0           # km/s/Mpc/h

# Constante de Boltzmann (exacta CODATA 2018)
K_BOLTZMANN: float = 8.617333262e-5  # eV K⁻¹

# Densidad de radiación: Omega_r * h² (Planck 2018, T_CMB=2.7255 K)
OMEGA_R_H2: float = 2.47282e-5

# Densidad crítica de referencia (H0=100 km/s/Mpc)
RHO_CRIT_H2: float = 2.77536627e11   # M_sun Mpc⁻³ h²
