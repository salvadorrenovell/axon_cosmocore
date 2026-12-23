# =============================================================================
# axon/export/writer.py
#
# Exportación de resultados AXON en múltiples formatos.
#
# FORMATOS:
#   1. HDF5  : cadenas completas + metadatos (para reanálisis posterior)
#   2. JSON  : resumen de parámetros (para ingestión por pipelines externos)
#   3. LaTeX : tabla publicación con mean ± err en formato Journal
#   4. CSV   : muestras planas completas (para análisis en R/Julia/etc.)
#   5. NumPy : cadenas en formato .npz comprimido
# =============================================================================

from __future__ import annotations
import os
import json
import datetime
import numpy as np
from typing import Dict, List, Optional


# ── HDF5 ───────────────────────────────────────────────────────────────────────

def save_chains_hdf5(
    output_path:    str,
    flat_samples:   np.ndarray,
    log_prob:       np.ndarray,
    param_names:    List[str],
    chain:          Optional[np.ndarray] = None,
    metadata:       Optional[Dict] = None,
) -> None:
    """
    Guarda cadenas MCMC en HDF5 con estructura jerárquica.

    Estructura HDF5:
      /posterior/
        samples         : (N, ndim) — muestras planas post burn-in
        log_probability : (N,)      — log-probabilidad posterior
      /chains/
        full_chain      : (n_walkers, n_steps, ndim) — si se proporciona
      /metadata/
        param_names     : lista de nombres (strings como dataset)
        timestamp       : ISO 8601
        n_samples       : int
        axon_version    : str
        [user metadata como atributos]
    """
    try:
        import h5py
    except ImportError as exc:
        raise ImportError(
            "h5py requerido para guardar en HDF5. "
            "Instalar con: pip install h5py"
        ) from exc

    os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)

    with h5py.File(output_path, "w") as f:
        # Posterior
        post_grp = f.create_group("posterior")
        post_grp.create_dataset("samples",         data=flat_samples, compression="gzip")
        post_grp.create_dataset("log_probability", data=log_prob,     compression="gzip")

        # Cadenas completas
        if chain is not None:
            chain_grp = f.create_group("chains")
            chain_grp.create_dataset("full_chain", data=chain, compression="gzip")

        # Metadatos
        meta_grp = f.create_group("metadata")
        dt = h5py.special_dtype(vlen=str)
        ds_names = meta_grp.create_dataset(
            "param_names", (len(param_names),), dtype=dt
        )
        for i, n in enumerate(param_names):
            ds_names[i] = n

        meta_grp.attrs["timestamp"]    = datetime.datetime.utcnow().isoformat()
        meta_grp.attrs["n_samples"]    = flat_samples.shape[0]
        meta_grp.attrs["n_params"]     = flat_samples.shape[1]
        meta_grp.attrs["axon_version"] = "2.0.0"

        if metadata:
            for k, v in metadata.items():
                try:
                    meta_grp.attrs[k] = v
                except TypeError:
                    meta_grp.attrs[k] = str(v)

    print(f"[export] HDF5 guardado: {output_path} "
          f"({flat_samples.shape[0]:,} muestras)")


def load_chains_hdf5(path: str) -> Dict:
    """Carga cadenas desde HDF5 exportado por AXON."""
    import h5py

    with h5py.File(path, "r") as f:
        flat_samples = f["posterior/samples"][:]
        log_prob     = f["posterior/log_probability"][:]
        param_names  = [n.decode() if isinstance(n, bytes) else n
                        for n in f["metadata/param_names"][:]]

        chain = None
        if "chains/full_chain" in f:
            chain = f["chains/full_chain"][:]

        metadata = dict(f["metadata"].attrs)

    return {
        "flat_samples": flat_samples,
        "log_prob":     log_prob,
        "param_names":  param_names,
        "chain":        chain,
        "metadata":     metadata,
    }


# ── JSON ───────────────────────────────────────────────────────────────────────

def save_summary_json(
    output_path:    str,
    convergence_summary: Dict,
    run_config:     Optional[Dict] = None,
    extra:          Optional[Dict] = None,
) -> None:
    """
    Guarda resumen de convergencia en JSON legible.
    Los arrays numpy se convierten a listas Python para serialización.
    """
    os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)

    def _convert(obj):
        if isinstance(obj, (np.integer,)):
            return int(obj)
        if isinstance(obj, (np.floating,)):
            return float(obj)
        if isinstance(obj, np.ndarray):
            return obj.tolist()
        if isinstance(obj, dict):
            return {k: _convert(v) for k, v in obj.items()}
        if isinstance(obj, (list, tuple)):
            return [_convert(v) for v in obj]
        return obj

    output = {
        "axon_version": "2.0.0",
        "timestamp":    datetime.datetime.utcnow().isoformat(),
        "convergence":  _convert(convergence_summary),
    }
    if run_config:
        output["run_config"] = _convert(run_config)
    if extra:
        output.update(_convert(extra))

    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(output, f, indent=2, ensure_ascii=False)

    print(f"[export] JSON guardado: {output_path}")


# ── LaTeX ──────────────────────────────────────────────────────────────────────

def save_latex_table(
    output_path:  str,
    param_summary: Dict[str, Dict],   # salida de posterior_stats()
    caption:       str = "Constraints from AXON COSMOCORE",
    label:         str = "tab:constraints",
    ci_type:       str = "hdi_95",   # 'hdi_95', 'hdi_68', o 'q'
) -> None:
    """
    Genera tabla LaTeX publicación-ready con parámetros, medias e intervalos.

    Formato: param | mean ± hdi o mean + up - lo

    Detecta automáticamente el número de decimales significativos
    basado en el tamaño del error.
    """
    os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)

    _LABELS_LATEX = {
        "H0":    r"$H_0$ [km\,s$^{-1}$Mpc$^{-1}$]",
        "Om":    r"$\Omega_m$",
        "Ode":   r"$\Omega_\Lambda$",
        "Ok":    r"$\Omega_k$",
        "Obh2":  r"$\Omega_b h^2$",
        "Och2":  r"$\Omega_c h^2$",
        "w":     r"$w$",
        "w0":    r"$w_0$",
        "wa":    r"$w_a$",
        "f_ede": r"$f_\mathrm{EDE}$",
        "log_z_c": r"$\log_{10} z_c$",
        "rd":    r"$r_d$ [Mpc]",
        "Mb":    r"$\mathcal{M}_B$",
    }

    lines = [
        r"\begin{table}[htbp]",
        r"\centering",
        f"\\caption{{{caption}}}",
        f"\\label{{{label}}}",
        r"\begin{tabular}{lcc}",
        r"\hline\hline",
        r"Parameter & Mean & 95\% CI \\",
        r"\hline",
    ]

    for name, s in param_summary.items():
        label_tex = _LABELS_LATEX.get(name, f"\\texttt{{{name}}}")
        mean_val  = s["mean"]
        std_val   = s["std"]

        if ci_type == "hdi_95":
            lo, hi = s["hdi_95"]
        elif ci_type == "hdi_68":
            lo, hi = s["hdi_68"]
        else:
            lo = s.get("q2",  mean_val - std_val)
            hi = s.get("q97", mean_val + std_val)

        err_lo = mean_val - lo
        err_hi = hi - mean_val

        # Número de decimales basado en el menor error
        err_min = min(abs(err_lo), abs(err_hi))
        if err_min > 0 and np.isfinite(err_min):
            n_dec = max(0, int(-np.floor(np.log10(err_min))) + 1)
        else:
            n_dec = 3
        fmt = f".{n_dec}f"

        mean_str = f"{mean_val:{fmt}}"
        hi_str   = f"{err_hi:{fmt}}"
        lo_str   = f"{err_lo:{fmt}}"

        lines.append(
            f"{label_tex} & ${mean_str}$ & "
            f"$+{hi_str}/-{lo_str}$ \\\\"
        )

    lines += [
        r"\hline\hline",
        r"\end{tabular}",
        r"\end{table}",
    ]

    with open(output_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")

    print(f"[export] LaTeX guardado: {output_path}")


# ── CSV ────────────────────────────────────────────────────────────────────────

def save_samples_csv(
    output_path:  str,
    flat_samples: np.ndarray,
    param_names:  List[str],
    log_prob:     Optional[np.ndarray] = None,
    max_rows:     int = 50_000,
) -> None:
    """
    Guarda muestras planas en CSV.

    Si hay más de max_rows muestras, hace thinning aleatorio para mantener
    el archivo manejable (< 50k filas por defecto).
    """
    os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)

    n = flat_samples.shape[0]
    if n > max_rows:
        idx = np.random.choice(n, size=max_rows, replace=False)
        idx = np.sort(idx)
        samples_out = flat_samples[idx]
        logp_out    = log_prob[idx] if log_prob is not None else None
        print(f"[export] CSV: thinning {n:,} → {max_rows:,} muestras")
    else:
        samples_out = flat_samples
        logp_out    = log_prob

    header_cols = list(param_names)
    if logp_out is not None:
        header_cols.append("log_probability")
        data = np.column_stack([samples_out, logp_out])
    else:
        data = samples_out

    header = ",".join(header_cols)
    np.savetxt(
        output_path, data,
        delimiter=",", header=header, comments="",
        fmt="%.8e",
    )
    print(f"[export] CSV guardado: {output_path} "
          f"({samples_out.shape[0]:,} filas × {len(header_cols)} columnas)")


# ── NumPy npz ─────────────────────────────────────────────────────────────────

def save_npz(
    output_path:  str,
    flat_samples: np.ndarray,
    log_prob:     np.ndarray,
    param_names:  List[str],
    **extra_arrays,
) -> None:
    """Guarda en .npz comprimido (formato ligero para intercambio entre scripts)."""
    os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)

    np.savez_compressed(
        output_path,
        flat_samples=flat_samples,
        log_prob=log_prob,
        param_names=np.array(param_names, dtype=object),
        **extra_arrays,
    )
    print(f"[export] NPZ guardado: {output_path}.npz")


# ── Resumen de run ─────────────────────────────────────────────────────────────

def save_run_summary(
    output_dir:   str,
    run_label:    str,
    flat_samples: np.ndarray,
    log_prob:     np.ndarray,
    param_names:  List[str],
    convergence_summary: Dict,
    param_summary:       Dict,
    chain:               Optional[np.ndarray] = None,
    evidence:            Optional[Dict] = None,
    run_config:          Optional[Dict] = None,
) -> Dict[str, str]:
    """
    Guarda todos los formatos de salida para un run completo.
    Llama a todas las funciones de exportación con rutas consistentes.

    Returns
    -------
    dict con rutas de todos los archivos generados.
    """
    paths = {}

    # HDF5
    p = os.path.join(output_dir, f"{run_label}_chains.h5")
    save_chains_hdf5(p, flat_samples, log_prob, param_names, chain,
                     metadata={"run_label": run_label})
    paths["hdf5"] = p

    # JSON
    p = os.path.join(output_dir, f"{run_label}_summary.json")
    extra = {"evidence": evidence} if evidence else {}
    save_summary_json(p, convergence_summary, run_config, extra)
    paths["json"] = p

    # LaTeX
    p = os.path.join(output_dir, f"{run_label}_table.tex")
    save_latex_table(p, param_summary,
                     caption=f"Parameter constraints from {run_label}",
                     label=f"tab:{run_label}")
    paths["latex"] = p

    # CSV
    p = os.path.join(output_dir, f"{run_label}_samples.csv")
    save_samples_csv(p, flat_samples, param_names, log_prob)
    paths["csv"] = p

    # NPZ
    p = os.path.join(output_dir, f"{run_label}_chains")
    save_npz(p, flat_samples, log_prob, param_names)
    paths["npz"] = p + ".npz"

    print(f"\n[export] Run '{run_label}' exportado completo:")
    for fmt, path in paths.items():
        print(f"  {fmt:6s} → {path}")

    return paths
