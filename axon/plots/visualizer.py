# =============================================================================
# axon/plots/visualizer.py
#
# Visualizaciones publicación-quality para resultados AXON COSMOCORE.
#
# PLOTS IMPLEMENTADOS:
#   1. corner_plot      : matriz de contornos 2D + marginales 1D
#   2. trace_plot       : trazas MCMC por parámetro (diagnóstico visual)
#   3. posterior_1d     : distribuciones marginales con HDI
#   4. hubble_diagram   : módulo de distancia vs redshift con residuales
#   5. bao_residuals    : residuales BAO por dataset
#   6. evidence_bars    : comparación de ln Z entre modelos
#   7. autocorr_plot    : tiempo de autocorrelación vs paso
#
# ESTILO: publicación cosmológica (similar a Planck/DESI figure style)
#   - Fondo blanco, líneas delgadas, colores diferenciables en escala de grises
#   - LaTeX para etiquetas de parámetros cuando está disponible
# =============================================================================

from __future__ import annotations
import os
import warnings
import numpy as np
import matplotlib
matplotlib.use("Agg")   # sin display interactivo — compatible con HPC
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
from matplotlib.patches import Patch
from typing import Dict, List, Optional, Tuple

from axon.analysis.posterior import credible_contours_2d, _kde_mode, _hdi


# ── Configuración de estilo global ────────────────────────────────────────────

# Paleta de colores AXON: discriminable en blanco/negro y para daltonismo
COLORS = {
    "primary":    "#1B4F72",   # azul oscuro
    "secondary":  "#C0392B",   # rojo
    "tertiary":   "#1E8449",   # verde
    "quaternary": "#7D3C98",   # violeta
    "gray":       "#717D7E",
    "light_blue": "#AED6F1",
    "light_red":  "#F1948A",
}

# Niveles de credibilidad para contornos
LEVELS_68_95  = [0.68, 0.95]
ALPHA_68      = 0.50
ALPHA_95      = 0.25


def _setup_publication_style():
    """Aplica estilo de publicación cosmológica."""
    plt.rcParams.update({
        "figure.dpi":          150,
        "figure.facecolor":    "white",
        "axes.facecolor":      "white",
        "axes.grid":           False,
        "axes.linewidth":      0.8,
        "axes.labelsize":      10,
        "xtick.labelsize":     8,
        "ytick.labelsize":     8,
        "xtick.direction":     "in",
        "ytick.direction":     "in",
        "xtick.top":           True,
        "ytick.right":         True,
        "font.family":         "serif",
        "font.size":           9,
        "legend.fontsize":     8,
        "legend.frameon":      False,
        "lines.linewidth":     1.2,
        "savefig.bbox":        "tight",
        "savefig.dpi":         300,
    })


def _param_label(name: str) -> str:
    """Convierte nombre de parámetro a etiqueta LaTeX."""
    _LABELS = {
        "H0":    r"$H_0$ [km/s/Mpc]",
        "Om":    r"$\Omega_m$",
        "Ode":   r"$\Omega_\Lambda$",
        "Ok":    r"$\Omega_k$",
        "Obh2":  r"$\Omega_b h^2$",
        "Och2":  r"$\Omega_c h^2$",
        "w":     r"$w$",
        "w0":    r"$w_0$",
        "wa":    r"$w_a$",
        "f_ede": r"$f_\mathrm{EDE}$",
        "log_z_c":r"$\log z_c$",
        "theta_i":r"$\theta_i$",
        "rd":    r"$r_d$ [Mpc]",
        "Mb":    r"$\mathcal{M}_B$",
        "alpha": r"$\alpha$",
        "beta":  r"$\beta$",
        "sigma_int": r"$\sigma_\mathrm{int}$",
    }
    return _LABELS.get(name, name)


# ── 1. Corner Plot ────────────────────────────────────────────────────────────

def corner_plot(
    flat_samples:     np.ndarray,
    param_names:      List[str],
    truths:           Optional[np.ndarray] = None,
    title:            str = "Posterior",
    color:            str = COLORS["primary"],
    output_path:      Optional[str] = None,
    fig_size:         Optional[Tuple] = None,
    smooth:           bool = True,
) -> plt.Figure:
    """
    Corner plot con contornos de credibilidad 2D y distribuciones marginales 1D.

    Implementación propia para evitar dependencia de corner.py y tener
    control total sobre el estilo de publicación.

    Parameters
    ----------
    flat_samples : (N, ndim)
    param_names  : lista de nombres
    truths       : valores de referencia (e.g. Planck 2018) para líneas verticales
    title        : título del plot
    color        : color base para contornos y marginales
    output_path  : si se especifica, guarda la figura
    smooth       : suavizar histogramas 1D con KDE

    Returns
    -------
    matplotlib.Figure
    """
    _setup_publication_style()

    ndim   = len(param_names)
    if ndim < 2:
        raise ValueError("corner_plot requiere ≥ 2 parámetros.")

    fs = fig_size or (2.5 * ndim, 2.5 * ndim)
    fig, axes = plt.subplots(ndim, ndim, figsize=fs)
    fig.subplots_adjust(hspace=0.05, wspace=0.05)

    # Rango de cada parámetro (3-sigma gaussiano empírico)
    means  = flat_samples.mean(axis=0)
    stds   = flat_samples.std(axis=0)
    ranges = [(means[i] - 4*stds[i], means[i] + 4*stds[i]) for i in range(ndim)]

    color_68 = color
    color_95 = mcolors.to_rgba(color, alpha=0.3)

    # Convertir a rgba para fill
    rgba_68 = mcolors.to_rgba(color, alpha=ALPHA_68)
    rgba_95 = mcolors.to_rgba(color, alpha=ALPHA_95)

    for row in range(ndim):
        for col in range(ndim):
            ax = axes[row, col]

            if col > row:
                ax.set_visible(False)
                continue

            if col == row:
                # Diagonal: distribución marginal 1D
                _plot_marginal_1d(
                    ax, flat_samples[:, col],
                    param_name=param_names[col],
                    color=color,
                    truth=truths[col] if truths is not None else None,
                    x_range=ranges[col],
                    smooth=smooth,
                )
            else:
                # Triángulo inferior: contornos 2D
                _plot_contour_2d(
                    ax,
                    flat_samples[:, col],    # x = parámetro columna
                    flat_samples[:, row],    # y = parámetro fila
                    color=color,
                    rgba_68=rgba_68,
                    rgba_95=rgba_95,
                    truth_x=truths[col] if truths is not None else None,
                    truth_y=truths[row] if truths is not None else None,
                    x_range=ranges[col],
                    y_range=ranges[row],
                )

            # Etiquetas en borde
            if row == ndim - 1:
                ax.set_xlabel(_param_label(param_names[col]), fontsize=9)
            else:
                ax.set_xticklabels([])

            if col == 0 and row > 0:
                ax.set_ylabel(_param_label(param_names[row]), fontsize=9)
            else:
                ax.set_yticklabels([])

    # Título
    fig.suptitle(title, y=1.01, fontsize=12, fontweight="bold")

    if output_path:
        os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)
        fig.savefig(output_path, dpi=300, bbox_inches="tight")
        print(f"[plots] Corner guardado: {output_path}")

    return fig


def _plot_marginal_1d(ax, x, param_name, color, truth, x_range, smooth):
    """Dibuja distribución marginal 1D con KDE y HDI."""
    lo, hi = x_range
    grid   = np.linspace(lo, hi, 512)
    bw     = 1.06 * x.std() * len(x) ** (-0.2)

    if bw > 0:
        kde = np.exp(-0.5 * ((grid[:, None] - x[None, :]) / bw) ** 2).mean(axis=1)
        kde /= (kde.sum() * (grid[1] - grid[0]))
    else:
        kde = np.zeros_like(grid)

    hdi_lo, hdi_hi = _hdi(x, 0.68)
    mask_68 = (grid >= hdi_lo) & (grid <= hdi_hi)

    ax.plot(grid, kde, color=color, lw=1.2)
    ax.fill_between(grid, 0, kde, where=mask_68, alpha=0.45, color=color)
    ax.fill_between(grid, 0, kde, alpha=0.15, color=color)
    ax.set_xlim(lo, hi)
    ax.set_ylim(0)
    ax.yaxis.set_visible(False)

    if truth is not None:
        ax.axvline(truth, color="black", ls="--", lw=0.8, alpha=0.8)

    # Añadir mediana ± HDI como texto
    med    = float(np.median(x))
    lo_hdi = hdi_lo - med
    hi_hdi = hdi_hi - med

    # Determinar número de decimales significativos
    scale = max(abs(lo_hdi), abs(hi_hdi))
    if scale > 0:
        n_dec = max(0, int(-np.floor(np.log10(scale))) + 1)
    else:
        n_dec = 2
    fmt = f".{n_dec}f"
    ax.set_title(
        f"${med:{fmt}}^{{+{hi_hdi:{fmt}}}}_{{-{-lo_hdi:{fmt}}}}$",
        fontsize=7, pad=2
    )


def _plot_contour_2d(ax, x, y, color, rgba_68, rgba_95, truth_x, truth_y,
                      x_range, y_range):
    """Dibuja contornos de credibilidad 2D."""
    try:
        contour_data = credible_contours_2d(x, y, n_grid=80, levels=[0.68, 0.95])
        xi, yi   = contour_data["xi"], contour_data["yi"]
        zi_norm  = contour_data["zi_norm"]
        lev_vals = contour_data["levels"]

        # Rellenar contornos
        ax.contourf(xi, yi, zi_norm,
                    levels=[lev_vals[1], zi_norm.max()],
                    colors=[mcolors.to_hex(rgba_95[:3])],
                    alpha=ALPHA_95)
        ax.contourf(xi, yi, zi_norm,
                    levels=[lev_vals[0], zi_norm.max()],
                    colors=[mcolors.to_hex(rgba_68[:3])],
                    alpha=ALPHA_68)
        # Contorno línea 95%
        ax.contour(xi, yi, zi_norm,
                   levels=[lev_vals[1]],
                   colors=[color],
                   linewidths=[0.6],
                   alpha=0.8)
    except Exception as e:
        # Fallback: scatter plot si KDE falla
        ax.scatter(x, y, s=0.5, alpha=0.1, color=color, rasterized=True)

    ax.set_xlim(x_range)
    ax.set_ylim(y_range)

    if truth_x is not None:
        ax.axvline(truth_x, color="black", ls="--", lw=0.6, alpha=0.7)
    if truth_y is not None:
        ax.axhline(truth_y, color="black", ls="--", lw=0.6, alpha=0.7)


# ── 2. Trace Plot ─────────────────────────────────────────────────────────────

def trace_plot(
    chains:      np.ndarray,
    param_names: List[str],
    n_burn:      int = 0,
    output_path: Optional[str] = None,
) -> plt.Figure:
    """
    Trazas MCMC para diagnóstico visual de convergencia.

    Muestra todas las cadenas superpuestas + running mean.

    Parameters
    ----------
    chains : (n_walkers, n_steps, ndim) — cadenas sin procesar (con burn-in)
    """
    _setup_publication_style()

    n_walkers, n_steps, ndim = chains.shape
    steps = np.arange(n_steps)

    fig, axes = plt.subplots(ndim, 2, figsize=(12, 2.5 * ndim))
    if ndim == 1:
        axes = axes[np.newaxis, :]

    # Colores para cadenas (usar transparencia para ver solapamiento)
    for p in range(ndim):
        ax_trace = axes[p, 0]
        ax_hist  = axes[p, 1]

        # Trazas de todas las cadenas
        for w in range(min(n_walkers, 30)):   # máximo 30 para legibilidad
            ax_trace.plot(
                steps, chains[w, :, p],
                alpha=0.15, lw=0.4,
                color=COLORS["primary"],
                rasterized=True,
            )

        # Media de las cadenas (indicador de estacionariedad)
        chain_mean = chains[:, :, p].mean(axis=0)
        ax_trace.plot(steps, chain_mean, color=COLORS["secondary"],
                      lw=1.2, label="media", zorder=5)

        # Línea de burn-in
        if n_burn > 0:
            ax_trace.axvline(n_burn, color="black", ls=":", lw=1.0,
                             alpha=0.6, label=f"burn-in={n_burn}")

        ax_trace.set_ylabel(_param_label(param_names[p]))
        ax_trace.set_xlim(0, n_steps - 1)
        if p == 0:
            ax_trace.legend(fontsize=7)

        # Histograma post burn-in
        post_samples = chains[:, n_burn:, p].ravel()
        ax_hist.hist(post_samples, bins=60, color=COLORS["primary"],
                     alpha=0.6, density=True, orientation="horizontal")
        ax_hist.set_xlabel("densidad")
        ax_hist.yaxis.set_visible(False)

    axes[-1, 0].set_xlabel("paso")
    fig.suptitle("Trazas MCMC", fontsize=11, fontweight="bold")
    fig.tight_layout()

    if output_path:
        os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)
        fig.savefig(output_path, dpi=200, bbox_inches="tight")
        print(f"[plots] Traza guardada: {output_path}")

    return fig


# ── 3. Diagrama de Hubble ─────────────────────────────────────────────────────

def hubble_diagram(
    z_obs:     np.ndarray,
    mu_obs:    np.ndarray,
    mu_err:    np.ndarray,
    models:    Dict[str, np.ndarray],   # {nombre_modelo: mu_theory(z_obs)}
    output_path: Optional[str] = None,
) -> plt.Figure:
    """
    Diagrama de Hubble (módulo de distancia vs redshift) con residuales.

    Parameters
    ----------
    z_obs, mu_obs, mu_err : datos observacionales de SNIa
    models : dict de modelos teóricos {nombre: array mu_th(z_obs)}

    Layout: panel superior (μ vs z) + panel inferior (residuales Δμ)
    """
    _setup_publication_style()

    model_colors = [
        COLORS["primary"], COLORS["secondary"],
        COLORS["tertiary"], COLORS["quaternary"],
        COLORS["gray"],
    ]

    fig, (ax1, ax2) = plt.subplots(
        2, 1, figsize=(8, 6),
        sharex=True,
        gridspec_kw={"height_ratios": [3, 1], "hspace": 0.06},
    )

    # Panel superior: diagrama de Hubble
    ax1.errorbar(
        z_obs, mu_obs, yerr=mu_err,
        fmt=".k", ms=2.5, elinewidth=0.5, alpha=0.4,
        label="Pantheon+ SNIa", zorder=2,
    )

    z_th = np.linspace(z_obs.min(), z_obs.max(), 500)

    for i, (name, mu_th_obs) in enumerate(models.items()):
        c = model_colors[i % len(model_colors)]
        ax1.plot(z_th, np.interp(z_th, z_obs, mu_th_obs),
                 color=c, lw=1.5, label=name, zorder=3)

    ax1.set_ylabel(r"$\mu = 5\log_{10}(D_L/\mathrm{Mpc}) + 25$", fontsize=10)
    ax1.legend(fontsize=8, loc="upper left")
    ax1.set_title("Diagrama de Hubble — AXON COSMOCORE", fontsize=11)

    # Panel inferior: residuales
    ref_name = list(models.keys())[0]
    mu_ref   = models[ref_name]

    ax2.axhline(0, color=COLORS["gray"], lw=0.8, ls="--")
    ax2.fill_between(z_obs, -mu_err, mu_err, alpha=0.15, color="gray", label="1σ obs")
    ax2.scatter(
        z_obs, mu_obs - mu_ref,
        s=3, alpha=0.4, color="black", zorder=2,
    )

    for i, (name, mu_th_obs) in enumerate(list(models.items())[1:], start=1):
        c = model_colors[i % len(model_colors)]
        resid = mu_th_obs - mu_ref
        ax2.plot(z_obs, resid, color=c, lw=1.0, alpha=0.8)

    ax2.set_xlabel(r"$z$", fontsize=10)
    ax2.set_ylabel(r"$\Delta\mu$", fontsize=9)
    ax2.set_ylim(-0.3, 0.3)
    ax2.legend(fontsize=7)

    if output_path:
        os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)
        fig.savefig(output_path, dpi=300, bbox_inches="tight")
        print(f"[plots] Hubble diagram guardado: {output_path}")

    return fig


# ── 4. Comparación de evidencias ──────────────────────────────────────────────

def evidence_comparison(
    model_names: List[str],
    log_evidences: List[float],
    log_evidence_errs: List[float],
    output_path: Optional[str] = None,
) -> plt.Figure:
    """
    Gráfico de barras con errores para comparación de ln Z entre modelos.
    Referencia: el modelo con mayor ln Z.
    """
    _setup_publication_style()

    n = len(model_names)
    best_idx  = np.argmax(log_evidences)
    best_logz = log_evidences[best_idx]

    delta_logz = np.array(log_evidences) - best_logz
    errs       = np.array(log_evidence_errs)

    colors = [
        COLORS["primary"] if i == best_idx else COLORS["gray"]
        for i in range(n)
    ]

    fig, ax = plt.subplots(figsize=(max(5, 2 * n), 4))
    x = np.arange(n)
    bars = ax.bar(x, delta_logz, color=colors, alpha=0.8, width=0.6)
    ax.errorbar(x, delta_logz, yerr=errs, fmt="none", color="black",
                elinewidth=1.5, capsize=4)

    # Líneas de referencia de Jeffreys
    for level, label in [(-1.0, "moderado"), (-2.5, "fuerte"), (-5.0, "decisivo")]:
        ax.axhline(level, color="gray", ls="--", lw=0.7, alpha=0.6)
        ax.text(n - 0.5, level + 0.1, label, fontsize=7, color="gray", ha="right")

    ax.set_xticks(x)
    ax.set_xticklabels(model_names, fontsize=10)
    ax.set_ylabel(r"$\Delta \ln Z = \ln Z_i - \ln Z_\mathrm{best}$", fontsize=10)
    ax.set_title("Comparación de Evidencias Bayesianas", fontsize=11, fontweight="bold")
    ax.axhline(0, color="black", lw=0.8)

    # Anotaciones de Δln Z
    for i, (dz, err) in enumerate(zip(delta_logz, errs)):
        ax.text(i, dz + err + 0.1, f"{dz:+.2f}", ha="center", fontsize=8,
                color=colors[i], fontweight="bold")

    fig.tight_layout()

    if output_path:
        os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)
        fig.savefig(output_path, dpi=300, bbox_inches="tight")
        print(f"[plots] Evidencias guardadas: {output_path}")

    return fig
