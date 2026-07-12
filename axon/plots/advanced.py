# =============================================================================
# axon/plots/advanced.py
#
# Visualizaciones avanzadas de AXON COSMOCORE.
#
# PLOTS:
#   1. bao_residuals_plot    : residuales BAO por survey con modelo
#   2. growth_rate_plot      : f*sigma8(z) observado vs teórico
#   3. h0_comparison_plot    : compilación de mediciones de H0 local
#   4. ppc_plot              : distribución predictiva posterior vs datos
#   5. w_evolution_plot      : w(z) para CPL con envolvente del posterior
#   6. omegam_sigma8_plot    : contorno S8 clásico de lensing débil
# =============================================================================

from __future__ import annotations
import os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from typing import Dict, List, Optional

from axon.plots.visualizer import _setup_publication_style, COLORS


# ── 1. Residuales BAO ────────────────────────────────────────────────────────

def bao_residuals_plot(
    z_obs:       np.ndarray,
    DV_rd_obs:   np.ndarray,
    DV_rd_err:   np.ndarray,
    models:      Dict[str, np.ndarray],
    survey_labels: Optional[List[str]] = None,
    output_path:   Optional[str] = None,
) -> plt.Figure:
    """
    Residuales BAO D_V/r_d observados vs modelos teóricos.

    Parameters
    ----------
    z_obs, DV_rd_obs, DV_rd_err : datos observacionales
    models  : {nombre_modelo: array DV_rd_th(z_obs)}
    survey_labels : etiquetas para cada punto (nombre del survey)
    """
    _setup_publication_style()

    model_colors = [COLORS["primary"], COLORS["secondary"],
                    COLORS["tertiary"], COLORS["quaternary"]]
    ref_name = list(models.keys())[0]
    ref_vals = models[ref_name]

    fig, (ax1, ax2) = plt.subplots(
        2, 1, figsize=(8, 6), sharex=True,
        gridspec_kw={"height_ratios": [3, 1], "hspace": 0.06}
    )

    # Panel superior: D_V/r_d vs z
    ax1.errorbar(
        z_obs, DV_rd_obs, yerr=DV_rd_err,
        fmt="ok", ms=5, elinewidth=1.2, capsize=3,
        label="Observaciones BAO", zorder=5
    )

    z_fine = np.linspace(z_obs.min(), z_obs.max(), 300)
    for i, (name, vals) in enumerate(models.items()):
        c = model_colors[i % len(model_colors)]
        ax1.plot(
            np.sort(z_obs), vals[np.argsort(z_obs)],
            color=c, lw=1.5, label=name, zorder=3
        )

    if survey_labels:
        for z, dv, err, lab in zip(z_obs, DV_rd_obs, DV_rd_err, survey_labels):
            ax1.annotate(
                lab, (z, dv + err + 0.05),
                fontsize=6, ha="center", color="gray"
            )

    ax1.set_ylabel(r"$D_V(z)/r_d$", fontsize=11)
    ax1.legend(fontsize=8, loc="upper left")
    ax1.set_title("Escala Acústica Bariónica — AXON COSMOCORE",
                  fontsize=11, fontweight="bold")

    # Panel inferior: residuales respecto al primer modelo
    ax2.axhline(0, color="black", lw=0.8)
    ax2.fill_between(z_obs, -DV_rd_err/ref_vals, DV_rd_err/ref_vals,
                     alpha=0.15, color="gray")
    ax2.errorbar(
        z_obs,
        (DV_rd_obs - ref_vals) / ref_vals,
        yerr=DV_rd_err / ref_vals,
        fmt="ok", ms=4, elinewidth=0.8, capsize=2
    )
    for i, (name, vals) in enumerate(list(models.items())[1:], start=1):
        c = model_colors[i % len(model_colors)]
        resid = (vals - ref_vals) / ref_vals
        ax2.plot(np.sort(z_obs), resid[np.argsort(z_obs)], color=c, lw=1.0)

    ax2.set_xlabel(r"$z$", fontsize=11)
    ax2.set_ylabel(r"$\Delta(D_V/r_d)$", fontsize=9)
    ax2.set_ylim(-0.06, 0.06)

    if output_path:
        os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)
        fig.savefig(output_path, dpi=300, bbox_inches="tight")
        print(f"[plots] BAO residuales: {output_path}")

    return fig


# ── 2. Tasa de crecimiento ────────────────────────────────────────────────────

def growth_rate_plot(
    z_obs:    np.ndarray,
    fs8_obs:  np.ndarray,
    fs8_err:  np.ndarray,
    fs8_models: Dict[str, np.ndarray],
    survey_labels: Optional[List[str]] = None,
    output_path:   Optional[str] = None,
) -> plt.Figure:
    """
    f σ₈(z) observado vs predicciones teóricas.
    """
    _setup_publication_style()

    model_colors = [COLORS["primary"], COLORS["secondary"],
                    COLORS["tertiary"], COLORS["quaternary"]]

    fig, ax = plt.subplots(figsize=(7, 5))

    # Observaciones
    ax.errorbar(
        z_obs, fs8_obs, yerr=fs8_err,
        fmt="sk", ms=5, elinewidth=1.2, capsize=3,
        label="RSD observations", zorder=5
    )

    if survey_labels:
        for z, fs, fe, lab in zip(z_obs, fs8_obs, fs8_err, survey_labels):
            ax.annotate(lab, (z, fs + fe + 0.015), fontsize=6.5, ha="center", color="gray")

    # Modelos teóricos
    z_fine = np.linspace(max(0.01, z_obs.min() - 0.1), z_obs.max() + 0.2, 200)
    for i, (name, vals) in enumerate(fs8_models.items()):
        c = model_colors[i % len(model_colors)]
        ax.plot(np.sort(z_obs), vals[np.argsort(z_obs)],
                color=c, lw=1.8, label=name, zorder=3)

    ax.set_xlabel(r"$z$", fontsize=11)
    ax.set_ylabel(r"$f\sigma_8(z)$", fontsize=11)
    ax.set_title(r"Tasa de Crecimiento de Estructura $f\sigma_8$",
                 fontsize=11, fontweight="bold")
    ax.legend(fontsize=9)
    ax.set_xlim(left=-0.02)
    ax.set_ylim(bottom=0)

    if output_path:
        os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)
        fig.savefig(output_path, dpi=300, bbox_inches="tight")
        print(f"[plots] Growth rate: {output_path}")

    return fig


# ── 3. Compilación H0 ─────────────────────────────────────────────────────────

def h0_comparison_plot(
    measurements:  Dict[str, tuple],   # {nombre: (H0, sigma, color_opt)}
    planck_H0:     float = 67.27,
    planck_sigma:  float = 0.60,
    output_path:   Optional[str] = None,
) -> plt.Figure:
    """
    Gráfico estilo "tension plot" con todas las mediciones de H0.

    Parameters
    ----------
    measurements : {nombre: (H0_val, sigma)} — dict de mediciones
    planck_H0, planck_sigma : valor CMB de referencia
    """
    _setup_publication_style()

    names  = list(measurements.keys())
    n      = len(names)

    fig, ax = plt.subplots(figsize=(7, 0.6*n + 2))

    # Banda de Planck
    ax.axvspan(planck_H0 - planck_sigma, planck_H0 + planck_sigma,
               alpha=0.12, color=COLORS["secondary"], label="Planck 2018 ±1σ")
    ax.axvspan(planck_H0 - 2*planck_sigma, planck_H0 + 2*planck_sigma,
               alpha=0.06, color=COLORS["secondary"])
    ax.axvline(planck_H0, color=COLORS["secondary"], lw=1.0, ls="--", alpha=0.8)

    # Puntos de datos
    y_pos = np.arange(n)
    for i, (name, val) in enumerate(measurements.items()):
        H0_val, sigma_val = val[0], val[1]
        color = val[2] if len(val) > 2 else COLORS["primary"]
        tension = abs(H0_val - planck_H0) / np.sqrt(sigma_val**2 + planck_sigma**2)
        c = COLORS["secondary"] if tension > 3 else COLORS["primary"]

        ax.errorbar(H0_val, y_pos[i], xerr=sigma_val,
                    fmt="o", ms=6, color=c, elinewidth=2, capsize=4, zorder=5)
        ax.text(planck_H0 - 10, y_pos[i],
                f"{H0_val:.2f}±{sigma_val:.2f}  ({tension:.1f}σ)",
                va="center", ha="right", fontsize=8, color=c)

    ax.set_yticks(y_pos)
    ax.set_yticklabels(names, fontsize=9)
    ax.set_xlabel(r"$H_0$ [km/s/Mpc]", fontsize=11)
    ax.set_title("Compilación de mediciones de $H_0$\n"
                 f"Planck 2018: {planck_H0:.2f} ± {planck_sigma:.2f} km/s/Mpc",
                 fontsize=11, fontweight="bold")
    ax.legend(fontsize=8, loc="lower right")
    ax.set_xlim(planck_H0 - 12, 80)
    ax.invert_yaxis()

    fig.tight_layout()

    if output_path:
        os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)
        fig.savefig(output_path, dpi=300, bbox_inches="tight")
        print(f"[plots] H0 comparison: {output_path}")

    return fig


# ── 4. PPC Plot ───────────────────────────────────────────────────────────────

def ppc_plot(
    z_obs:       np.ndarray,
    data_obs:    np.ndarray,
    ppc_result:  Dict,
    xlabel:      str = r"$z$",
    ylabel:      str = r"Observación",
    title:       str = "Posterior Predictive Check",
    output_path: Optional[str] = None,
) -> plt.Figure:
    """
    Visualización del PPC: datos observados vs distribución predictiva.
    """
    _setup_publication_style()

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 5))

    # Panel izquierdo: datos vs envolvente predictiva
    q2  = ppc_result["ppc_quantiles"].get("q2",  ppc_result["ppc_mean"])
    q16 = ppc_result["ppc_quantiles"].get("q16", ppc_result["ppc_mean"])
    q84 = ppc_result["ppc_quantiles"].get("q84", ppc_result["ppc_mean"])
    q97 = ppc_result["ppc_quantiles"].get("q97", ppc_result["ppc_mean"])

    z_sorted = np.argsort(z_obs)
    z_s = z_obs[z_sorted]

    ax1.fill_between(z_s, q2[z_sorted],  q97[z_sorted], alpha=0.15,
                     color=COLORS["primary"], label="95% predictivo")
    ax1.fill_between(z_s, q16[z_sorted], q84[z_sorted], alpha=0.35,
                     color=COLORS["primary"], label="68% predictivo")
    ax1.plot(z_s, ppc_result["ppc_mean"][z_sorted],
             color=COLORS["primary"], lw=1.5, label="Mediana predictiva")
    ax1.scatter(z_obs, data_obs, s=4, alpha=0.5, color="black",
                label="Observaciones", zorder=5)

    ax1.set_xlabel(xlabel, fontsize=11)
    ax1.set_ylabel(ylabel, fontsize=11)
    ax1.set_title("Envolvente Predictiva", fontsize=10)
    ax1.legend(fontsize=8)

    # Panel derecho: distribución del estadístico T(y)
    t_obs  = ppc_result["t_obs_mean"]
    t_rep  = ppc_result["t_rep_mean"]
    p_val  = ppc_result["p_value_mean"]

    ax2.hist(t_rep, bins=40, density=True, color=COLORS["primary"],
             alpha=0.6, label=r"$T(y_{\rm rep})$")
    ax2.axvline(t_obs, color=COLORS["secondary"], lw=2.0, ls="--",
                label=f"$T(y_{{\\rm obs}})$")
    ax2.fill_betweenx([0, ax2.get_ylim()[1] if ax2.get_ylim()[1] > 0 else 1],
                      t_obs, max(t_rep), alpha=0.15, color=COLORS["secondary"])

    ax2.set_xlabel(r"$T(y) = \bar{y}$", fontsize=11)
    ax2.set_ylabel("Densidad", fontsize=11)
    ax2.set_title(f"PPC — p-value = {p_val:.3f}", fontsize=10)
    ax2.legend(fontsize=9)

    annotation = "✓ Modelo bien calibrado" if 0.05 < p_val < 0.95 else "⚠ Posible mal ajuste"
    ax2.text(0.05, 0.95, annotation, transform=ax2.transAxes,
             fontsize=9, va="top", color=COLORS["primary"] if 0.05 < p_val < 0.95
             else COLORS["secondary"])

    fig.suptitle(title, fontsize=12, fontweight="bold")
    fig.tight_layout()

    if output_path:
        os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)
        fig.savefig(output_path, dpi=300, bbox_inches="tight")
        print(f"[plots] PPC: {output_path}")

    return fig


# ── 5. Evolución de w(z) ──────────────────────────────────────────────────────

def w_evolution_plot(
    flat_samples: np.ndarray,
    param_names:  List[str],
    z_range:      tuple = (0.0, 3.0),
    n_z:          int = 200,
    n_samples:    int = 300,
    output_path:  Optional[str] = None,
) -> plt.Figure:
    """
    Evolución de w(z) para CPL con envolvente del posterior.
    Solo aplica si 'w0' y 'wa' están en param_names.
    """
    _setup_publication_style()

    if "w0" not in param_names or "wa" not in param_names:
        fig, ax = plt.subplots(figsize=(6, 4))
        ax.text(0.5, 0.5, "w0/wa no disponibles en este modelo",
                ha="center", va="center", transform=ax.transAxes)
        return fig

    i_w0 = param_names.index("w0")
    i_wa = param_names.index("wa")

    z_arr = np.linspace(z_range[0], z_range[1], n_z)
    idx   = np.random.choice(len(flat_samples), min(n_samples, len(flat_samples)), replace=False)

    w_matrix = np.zeros((len(idx), n_z))
    for k, i in enumerate(idx):
        w0, wa = flat_samples[i, i_w0], flat_samples[i, i_wa]
        w_matrix[k] = w0 + wa * z_arr / (1.0 + z_arr)

    fig, ax = plt.subplots(figsize=(7, 4.5))

    q16 = np.percentile(w_matrix, 16, axis=0)
    q84 = np.percentile(w_matrix, 84, axis=0)
    q2  = np.percentile(w_matrix, 2.5, axis=0)
    q97 = np.percentile(w_matrix, 97.5, axis=0)
    med = np.median(w_matrix, axis=0)

    ax.fill_between(z_arr, q2,  q97, alpha=0.15, color=COLORS["primary"], label="95% CI")
    ax.fill_between(z_arr, q16, q84, alpha=0.35, color=COLORS["primary"], label="68% CI")
    ax.plot(z_arr, med, color=COLORS["primary"], lw=2.0, label="Mediana")
    ax.axhline(-1.0, color="black", ls="--", lw=0.8, alpha=0.6, label=r"$\Lambda$CDM ($w=-1$)")
    ax.axhline(-1.0/3.0, color="gray", ls=":", lw=0.7, alpha=0.5, label="Límite aceleración")

    ax.set_xlabel(r"$z$", fontsize=11)
    ax.set_ylabel(r"$w(z) = w_0 + w_a \frac{z}{1+z}$", fontsize=11)
    ax.set_title("Ecuación de Estado de la Energía Oscura (CPL)", fontsize=11, fontweight="bold")
    ax.legend(fontsize=9)
    ax.set_xlim(z_range)
    ax.set_ylim(-2.5, 0.5)

    if output_path:
        os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)
        fig.savefig(output_path, dpi=300, bbox_inches="tight")
        print(f"[plots] w(z): {output_path}")

    return fig


# ── 6. Ωm - σ₈ / S₈ ──────────────────────────────────────────────────────────

def omegam_sigma8_plot(
    flat_samples:  np.ndarray,
    param_names:   List[str],
    datasets:      Optional[Dict[str, np.ndarray]] = None,
    planck_om:     float = 0.3111,
    planck_sig8:   float = 0.8102,
    planck_sigma:  float = 0.006,
    output_path:   Optional[str] = None,
) -> plt.Figure:
    """
    Contorno clásico Ωm - σ₈ con líneas de S₈ constante.
    """
    _setup_publication_style()

    if "Om" not in param_names or "sigma8" not in param_names:
        fig, ax = plt.subplots(figsize=(5, 5))
        ax.text(0.5, 0.5, "Om o sigma8 no disponibles", ha="center", va="center",
                transform=ax.transAxes)
        return fig

    i_om  = param_names.index("Om")
    i_s8  = param_names.index("sigma8")
    Om    = flat_samples[:, i_om]
    sig8  = flat_samples[:, i_s8]

    from axon.analysis.posterior import credible_contours_2d

    fig, ax = plt.subplots(figsize=(6, 6))

    # Contornos del análisis principal
    try:
        cd = credible_contours_2d(Om, sig8, n_grid=100)
        ax.contourf(cd["xi"], cd["yi"], cd["zi_norm"],
                    levels=[cd["levels"][1], cd["zi_norm"].max()],
                    colors=[COLORS["primary"]], alpha=0.20)
        ax.contourf(cd["xi"], cd["yi"], cd["zi_norm"],
                    levels=[cd["levels"][0], cd["zi_norm"].max()],
                    colors=[COLORS["primary"]], alpha=0.40)
        ax.contour(cd["xi"], cd["yi"], cd["zi_norm"],
                   levels=[cd["levels"][1]], colors=[COLORS["primary"]], linewidths=[0.7])
    except Exception:
        ax.scatter(Om, sig8, s=0.5, alpha=0.1, color=COLORS["primary"])

    # Otros datasets
    if datasets:
        ds_colors = [COLORS["secondary"], COLORS["tertiary"]]
        for j, (ds_name, ds_samples) in enumerate(datasets.items()):
            c = ds_colors[j % len(ds_colors)]
            try:
                Om_ds   = ds_samples[:, 0]
                sig8_ds = ds_samples[:, 1]
                cd2 = credible_contours_2d(Om_ds, sig8_ds, n_grid=80)
                ax.contour(cd2["xi"], cd2["yi"], cd2["zi_norm"],
                           levels=cd2["levels"], colors=[c], linewidths=[0.8, 1.2],
                           label=ds_name)
            except Exception:
                pass

    # Líneas de S₈ constante
    om_range = np.linspace(0.1, 0.6, 200)
    for S8_val, ls in [(0.75, ":"), (0.80, "--"), (0.85, ":")]:
        sig8_line = S8_val / np.sqrt(om_range / 0.3)
        ax.plot(om_range, sig8_line, color="gray", ls=ls, lw=0.7, alpha=0.6)
        mask = (sig8_line > 0.5) & (sig8_line < 1.2)
        if mask.any():
            ax.text(om_range[mask][-1], sig8_line[mask][-1],
                    f"$S_8={S8_val}$", fontsize=6.5, color="gray", alpha=0.7)

    # Punto Planck 2018
    ax.errorbar(planck_om, planck_sig8, xerr=planck_sigma, yerr=0.006,
                fmt="*", ms=12, color=COLORS["secondary"], label="Planck 2018", zorder=10)

    ax.set_xlabel(r"$\Omega_m$", fontsize=12)
    ax.set_ylabel(r"$\sigma_8$", fontsize=12)
    ax.set_title(r"$\Omega_m$–$\sigma_8$ posterior", fontsize=11, fontweight="bold")
    ax.legend(fontsize=9)
    ax.set_xlim(0.1, 0.6)
    ax.set_ylim(0.5, 1.2)

    if output_path:
        os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)
        fig.savefig(output_path, dpi=300, bbox_inches="tight")

    return fig
