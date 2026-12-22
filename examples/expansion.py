"""Compare two flat cosmologies at fixed physical matter densities."""
import csv
import sys

import camb
import numpy as np

from axon.core.boltzmann import BoltzmannSolver


def expansion(z, w):
    solver = BoltzmannSolver()
    solver.setup_model(
        dict(H0=67.4, Obh2=0.0224, Och2=0.120, Ok=0.0, mnu=0.06,
             Neff=3.046, w=w, wa=0.0),
        model_type="lcdm" if w == -1 else "wcdm",
    )
    hz = camb.get_background(solver.pars).hubble_parameter(z)
    if not np.all(np.isfinite(hz)) or not np.all(hz > 0):
        raise ValueError("Expected finite, positive expansion rates")
    np.testing.assert_allclose(hz[0], 67.4, rtol=1e-8)
    return hz


def main():
    z = np.linspace(0, 3, 121)
    reference = expansion(z, -1.0)
    alternative = expansion(z, -0.8)
    delta = 100 * (alternative / reference - 1)
    if not 3.0 < delta[40] < 6.0:
        raise ValueError("Unexpected relative change at z=1. Check model inputs.")
    out = csv.writer(sys.stdout, lineterminator="\n")
    out.writerow(["z", "H_LCDM_km_s_Mpc", "H_wCDM_km_s_Mpc", "delta_percent"])
    for row in zip(z, reference, alternative, delta):
        out.writerow([f"{value:.6f}" for value in row])


if __name__ == "__main__":
    main()
