# =============================================================================
# axon/plots/pro_plots.py
#
# Generador de plots "Pro" usando GetDist.
# Estándar de publicación en cosmología (Triangle Plots, Trace Plots).
#
# REQUISITOS:
#   - getdist (pip install getdist)
# =============================================================================

from __future__ import annotations
import os
import numpy as np
import matplotlib.pyplot as plt

try:
    from getdist import plots, MCSamples
    GETDIST_AVAILABLE = True
except ImportError:
    GETDIST_AVAILABLE = False


def check_getdist():
    if not GETDIST_AVAILABLE:
        raise ImportError(
            "GetDist no está instalado. Instálalo para generar plots profesionales:\n"
            "   pip install getdist"
        )


def make_triangle_plot(
    chain: np.ndarray,
    param_names: list[str],
    param_labels: list[str] = None,
    output_path: str = "triangle_plot.png",
    settings: dict = None
):
    """
    Genera un Triangle Plot (Corner Plot) usando GetDist.
    
    Parameters
    ----------
    chain : (N, D) array
        Cadena MCMC o Nested Sampling (puntos, parámetros).
        Si es ponderado, incluir pesos como última columna? No, GetDist usa MCSamples.
        Para dynesty, usar pesos explícitos.
    param_names : list
        Nombres internos ['Om', 'H0', 'w'].
    param_labels : list
        Etiquetas LaTeX [r'\Omega_m', r'H_0', 'w'].
    """
    check_getdist()
    
    # Configuración por defecto
    if param_labels is None:
        param_labels = param_names
        
    # Crear objeto MCSamples
    # Asumimos cadenas sin pesos (MCMC simple) o manejamos pesos aparte
    # Para simplificar, asumimos chain flat samples (ya re-muestreados o con pesos 1)
    
    samples = MCSamples(
        samples=chain,
        names=param_names,
        labels=param_labels,
        settings=settings or {'ignore_rows': 0.1}
    )
    
    g = plots.get_subplot_plotter()
    g.triangle_plot(samples, filled=True, title_limit=1)
    
    # Guardar
    if output_path:
        g.export(output_path)
    
    return g


def make_comparison_plot(
    chains_dict: dict,
    param_names: list[str],
    output_path: str = "comparison_plot.png"
):
    """
    Compara múltiples cadenas en un mismo triangle plot.
    
    chains_dict : {'LCDM': chain1, 'wCDM': chain2}
    """
    check_getdist()
    
    samples_list = []
    names_list = []
    
    for name, chain in chains_dict.items():
        # Crear MCSamples para cada uno
        s = MCSamples(samples=chain, names=param_names, label=name)
        samples_list.append(s)
        names_list.append(name)
        
    g = plots.get_subplot_plotter()
    g.triangle_plot(samples_list, filled=True)
    
    if output_path:
        g.export(output_path)
        
    return g
