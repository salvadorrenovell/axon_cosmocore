
# =============================================================================
# axon/io/export.py
#
# Módulo de exportación de resultados científicos.
# Genera tablas LaTeX y reportes PDF listos para publicación.
# =============================================================================

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from typing import Dict, Any, List

def generate_latex_table(results: Dict[str, Any], output_tex: str):
    """
    Genera una tabla LaTeX a partir del diccionario de resultados.
    """
    try:
        # Extraer datos
        samples = results.get('samples')
        params = results.get('param_names')
        
        if samples is None or params is None:
            raise ValueError("Invalid results dictionary")

        with open(output_tex, "w", encoding="utf-8") as f:
            f.write("\\begin{table}[h!]\n\\centering\n")
            f.write("\\caption{Cosmological Parameter Constraints (Mean $\\pm$ 1$\\sigma$)}\n")
            f.write("\\begin{tabular}{l c c c}\n")
            f.write("\\hline\\hline\n")
            f.write("Parameter & Mean $\\pm$ Std. Dev. & 68\\% Credible Interval & Median \\\\\n")
            f.write("\\hline\n")
            
            for i, name in enumerate(params):
                chain = samples[:, i]
                mean = np.mean(chain)
                std = np.std(chain)
                p16 = np.percentile(chain, 16)
                p50 = np.median(chain)
                p84 = np.percentile(chain, 84)
                
                # LaTeX formatting
                param_tex = name.replace("_", "\\_")
                if "H0" in name: param_tex = "$H_0$"
                elif "Om" in name: param_tex = "$\\Omega_m$"
                elif "w0" in name: param_tex = "$w_0$"
                elif "wa" in name: param_tex = "$w_a$"
                
                val_str = f"{mean:.4f} \\pm {std:.4f}"
                ci_str = f"[{p16:.4f}, {p84:.4f}]"
                median_str = f"{p50:.4f}"
                
                f.write(f"{param_tex} & ${val_str}$ & ${ci_str}$ & ${median_str}$ \\\\\n")
                
            f.write("\\hline\n")
            f.write("\\end{tabular}\n")
            f.write("\\label{tab:cosmo_constraints}\n")
            f.write("\\end{table}\n")
            
        print(f"LaTeX table exported to {output_tex}")
        
    except Exception as e:
        print(f"Error generating LaTeX table: {e}")

def generate_pdf_report(results: Dict[str, Any], output_pdf: str):
    """
    Genera un reporte PDF con la tabla de resultados y (opcionalmente) gráficos.
    """
    try:
        samples = results.get('samples')
        params = results.get('param_names')
        lnZ = results.get('lnZ')
        
        if samples is None or params is None:
            raise ValueError("Invalid results dictionary")

        with PdfPages(output_pdf) as pdf:
            # ── Página 1: Resumen Estadístico ──
            fig, ax = plt.subplots(figsize=(8.5, 11))
            ax.axis('tight')
            ax.axis('off')
            
            # Título
            ax.text(0.5, 0.95, "AXON COSMOCORE - ANALYSIS REPORT", 
                    ha='center', va='top', fontsize=18, weight='bold', transform=ax.transAxes)
            
            # Info Adicional
            info_text = "Generated automatically by Axon Cosmocore V2\n"
            if lnZ:
                info_text += f"Bayesian Evidence ln(Z): {lnZ:.2f}\n"
            
            ax.text(0.5, 0.90, info_text, 
                    ha='center', va='top', fontsize=10, style='italic', transform=ax.transAxes)
            
            # Tabla
            table_data = []
            headers = ["Parameter", "Mean ± Std", "68% CI", "Median"]
            table_data.append(headers)
            
            for i, name in enumerate(params):
                chain = samples[:, i]
                mean = np.mean(chain)
                std = np.std(chain)
                p16 = np.percentile(chain, 16)
                p50 = np.median(chain)
                p84 = np.percentile(chain, 84)
                
                val_str = f"{mean:.4f} ± {std:.4f}"
                ci_str = f"[{p16:.4f}, {p84:.4f}]"
                med_str = f"{p50:.4f}"
                
                table_data.append([name, val_str, ci_str, med_str])
            
            # Dibujar tabla
            table = ax.table(cellText=table_data, loc='center', cellLoc='center', 
                             colWidths=[0.2, 0.3, 0.3, 0.2], bbox=[0.1, 0.6, 0.8, 0.25])
            table.auto_set_font_size(False)
            table.set_fontsize(10)
            table.scale(1, 1.5)
            
            # Estilo de tabla
            for (row, col), cell in table.get_celld().items():
                if row == 0:
                    cell.set_text_props(weight='bold', color='white')
                    cell.set_facecolor('#404040')
                else:
                    cell.set_facecolor('#f5f5f5')
            
            pdf.savefig(fig)
            plt.close()
            
            # ── Página 2: Posterior Plots (Placeholder) ──
            # Aquí idealmente pondríamos el triangle plot si tuviéramos acceso a la figura
            # Como corner genera su propia figura, podríamos pasarla como argumento si quisiéramos.
            
        print(f"PDF report exported to {output_pdf}")
            
    except Exception as e:
        print(f"Error generating PDF report: {e}")
        import traceback
        traceback.print_exc()
