"""Recompute the two demonstration spectra directly with CAMB 1.6.5."""
from pathlib import Path
import hashlib
import json

import camb
import numpy as np


def spectra(run, amplitude):
    p, feature = run["params"], run["feature"]
    pars = camb.CAMBparams()
    pars.set_cosmology(H0=p["H0"], ombh2=p["Obh2"], omch2=0.12,
                       mnu=p["mnu"], nnu=p["Neff"], tau=run["tau"])
    pars.omch2 = p["Om"] * (p["H0"] / 100)**2 - p["Obh2"] - pars.omnuh2
    pars.InitPower.set_params(As=p["As"], ns=p["ns"])
    if amplitude:
        # Evaluate the input law with CAMB on a denser grid than the desktop.
        k = np.geomspace(1e-9, 1e3, 16385)
        u = np.log(k / feature["pk_k"]) / feature["pk_width"]
        power = pars.scalar_power(k) * (1 + amplitude * np.exp(-0.5 * u**2))
        pars.set_initial_power_table(k, power, effective_ns_for_nonlinear=p["ns"])
    pars.set_for_lmax(run["lmax"], lens_potential_accuracy=run["lens_potential_accuracy"])
    cls = camb.get_results(pars).get_lensed_scalar_cls(
        lmax=run["lmax"], CMB_unit="muK", raw_cl=False)
    return cls[2:, [0, 1, 3]]


def main():
    demo = Path(__file__).resolve().parents[1] / "docs" / "cmb-demo"
    run = json.loads((demo / "run.json").read_text(encoding="utf-8"))
    data = demo / "cmb.csv"
    if hashlib.sha256(data.read_bytes()).hexdigest() != run["sha256"]["cmb.csv"]:
        raise ValueError("Check cmb.csv against the original export")
    table = np.loadtxt(data, delimiter=",", skiprows=1)
    np.testing.assert_array_equal(table[:, 0], np.arange(2, 2001))
    print("CAMB", camb.__version__, "reference", run["camb"])
    for label, amp, start in [("base", 0.0, 1), ("feature", run["feature"]["pk_amp"], 4)]:
        expected = table[:, start:start + 3]
        result = spectra(run, amp)
        if not np.isfinite(result).all() or not np.isfinite(expected).all():
            raise ValueError("Non-finite spectrum")
        print(label, "max absolute differences TT EE TE [microK^2]",
              np.max(np.abs(result - expected), axis=0))
        np.testing.assert_allclose(result, expected, rtol=1e-6, atol=1e-6)


if __name__ == "__main__":
    main()
