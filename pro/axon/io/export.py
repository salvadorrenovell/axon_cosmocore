"""Validated, atomic exports for the desktop."""
from pathlib import Path
import tempfile

import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
import numpy as np


def _validated(results):
    names = results.get('param_names')
    x = np.asarray(results.get('samples'),dtype=float)
    if (not isinstance(names,(list,tuple)) or not names
            or not all(isinstance(n,str) and n.strip() and n.isprintable() for n in names)
            or len(set(names)) != len(names) or x.ndim != 2 or not len(x)
            or x.shape[1] != len(names) or not np.isfinite(x).all()):
        raise ValueError('Invalid sample matrix or parameter names')
    if results.get('lnZ') is not None and not np.isfinite(float(results['lnZ'])):
        raise ValueError('Invalid evidence')
    return dict(results, samples=x)


def _publish(results, destination, writer):
    data = _validated(results)
    path = Path(destination)
    with tempfile.TemporaryDirectory(dir=path.parent) as tmp:
        staged = Path(tmp)/path.name
        writer(data,staged)
        staged.replace(path)


def _summary(samples):
    for chain in samples.T:
        values = [np.mean(chain),np.std(chain),*np.percentile(chain,[16,50,84])]
        if not np.isfinite(values).all():
            raise ValueError('Non-finite summary')
        yield tuple(format(value,'.6g') for value in values)


def _label(name):
    known = {'H0':r'$H_0$', 'Om':r'$\Omega_m$', 'w0':r'$w_0$', 'wa':r'$w_a$'}
    escaped = {ch:'\\'+ch for ch in '_$%#&{}'}
    escaped.update({'\\':r'\textbackslash{}','^':r'\textasciicircum{}','~':r'\textasciitilde{}'})
    return known.get(name,''.join(escaped.get(c,c) for c in name))


def generate_latex_table(results, output_tex):
    _publish(results,output_tex,_write_tex)


def _write_tex(results, path):
    with path.open('w',encoding='utf8') as f:
        for warning in results.get('meta',{}).get('warnings',[]):
            for line in str(warning).splitlines():
                print('% AXON: '+line,file=f)
        print(r'\begin{table}[h!]',r'\centering',
              r'\caption{Cosmological parameter constraints}',
              r'\begin{tabular}{l c c c}',r'\hline\hline',
              r'Parameter & Mean $\pm$ Std. Dev. & 68\% Credible Interval & Median \\',
              r'\hline',sep='\n',file=f)
        for name, stats in zip(results['param_names'],_summary(results['samples']),strict=True):
            avg,sd,lo,median,hi = stats
            print(rf'{_label(name)} & {avg} $\pm$ {sd} & [{lo}, {hi}] & {median} \\',file=f)
        print(r'\hline',r'\end{tabular}',r'\label{tab:cosmo_constraints}',r'\end{table}',sep='\n',file=f)


def generate_pdf_report(results, output_pdf):
    existing = set(plt.get_fignums())
    try:
        _publish(results,output_pdf,_write_pdf)
    finally:
        for number in set(plt.get_fignums())-existing:
            plt.close(number)


def _write_pdf(results,output_pdf):
    samples = results['samples']
    params = results['param_names']
    lnZ = results.get('lnZ')

    with PdfPages(output_pdf) as pdf:
        # ── Página 1: Resumen Estadístico ──
        fig, ax = plt.subplots(figsize=(8.5, 11))
        ax.axis('tight')
        ax.axis('off')

        # Título
        ax.text(0.5, 0.95, "AXON COSMOCORE - ANALYSIS REPORT", 
                ha='center', va='top', fontsize=18, weight='bold', transform=ax.transAxes)

        # Info Adicional
        m = results.get("meta", {})
        cfg = m.get("config", {})
        sources = " + ".join(x["source"][:30] for x in m.get("inputs",{}).values())
        info_text = '   /   '.join(filter(None,['AXON 2.7 dev',cfg.get('model'),cfg.get('sampler_type'),sources]))+'\n'
        if lnZ is not None:
            error = m.get('lnZerr')
            suffix = '' if error is None else f' ± {error:.3g}'
            info_text += f"Relative ln Z = {lnZ:.6g}{suffix} · same data only" 
        elif not m.get("tau_steps"):
            info_text += "Exploratory run · autocorrelation time not established"
        else:
            info_text += "Check independent convergence diagnostics before interpretation"

        ax.text(0.5, 0.90, info_text, 
                ha='center', va='top', fontsize=10, style='italic', transform=ax.transAxes)

        # Tabla
        table_data = []
        headers = ["Parameter", "Mean ± Std", "68% CI", "Median"]
        table_data.append(headers)

        for name, row in zip(params,_summary(samples),strict=True):
            avg,sd,lo,median,hi = row
            table_data.append([name, f"{avg} ± {sd}", f"[{lo}, {hi}]",median])

        # Dibujar tabla
        table = ax.table(cellText=table_data, loc='center', cellLoc='center', 
                         colWidths=[0.2, 0.3, 0.3, 0.2], bbox=[0.01, 0.55, 0.98, 0.3])
        table.auto_set_font_size(False)
        table.set_fontsize(8)
        table.scale(1, 1.5)

        # Estilo de tabla
        for (row, col), cell in table.get_celld().items():
            if row == 0:
                cell.set_text_props(weight='bold', color='white')
                cell.set_facecolor('#404040')
            else:
                cell.set_facecolor('#f5f5f5')

        cols = min(3,len(params))
        rows = (len(params)+cols-1)//cols
        grid = fig.add_gridspec(rows,cols,bottom=.085,top=.465,left=.11,right=.89,
                                wspace=.37,hspace=.95)
        ax.set_position([.07,.05,.86,.9])
        for i,name in enumerate(params):
            axis = fig.add_subplot(grid[i//cols,i%cols])
            axis.hist(samples[:,i],bins=32,color="#16746e")
            axis.set_title(name,fontsize=9)
            axis.set_yticks([])
            axis.tick_params(labelsize=7)
            axis.locator_params(axis='x',nbins=3)
        pdf.savefig(fig)
        plt.close(fig)
        if 'diagnostics' in m:
            import textwrap
            lines=[cfg['physics']['theory_engine'].upper()+'   /   '+cfg['model']+'   /   '+cfg['sampler_type'],
                   'Seed '+str(cfg['random_seed']),'']
            lines+=m['warnings'] or ['Sin alertas automáticas. Revisar la convergencia de forma independiente.']
            for key,val in m['diagnostics'].items():
                if key!='correlations':
                    lines.append(key+'  '+str(np.round(val,4)))
            for pos,data in m.get('cross',{}).items():
                lines.extend(['','CAMB / CLASS   ·   '+pos])
                lines.extend(f'{k}   {value:.5g}    umbral {data["thresholds"][k]}' for k,value in data['relative'].items())
                if 'cmb_control' in data:
                    from axon.core.cmb_control import describe
                    lines.extend(describe(data['cmb_control']))
                lines.extend(f'Delta chi2  {k}   {value:.5g}' for k,value in data['chi2']['delta'].items())
            if 'growth_quantiles' in m:
                lines+=['','6dFGS    P16    P50    P84']
                for name,v in zip(['sigma8','S8','fs8(0.067)'],np.array(m['growth_quantiles']).T):
                    lines.append(name+'   '+str(np.round(v,5)))
            wrapped=[part for line in lines for part in (textwrap.wrap(line,width=87) or [''])]
            for offset in range(0,len(wrapped),43):
                fig=plt.figure(figsize=(8.5,11))
                fig.text(.08,.94,'AXON    /    Diagnóstico',fontsize=17,color='#17665f')
                fig.text(.08,.90,'\n'.join(wrapped[offset:offset+43]),fontsize=10,va='top',linespacing=1.42)
                pdf.savefig(fig)
                plt.close(fig)
