"""Visible, conservative run diagnostics. Flags are not convergence proofs."""
import numpy as np


def diagnose(meta,samples,bounds,chain=None,weights=None):
    flags=[]
    d={}
    if chain is not None:
        n=len(chain)
        tau=meta.get('tau_steps')
        if not tau:
            flags.append('τ indeterminado o menos de 50τ')
        else:
            d['steps_per_tau']=(n/np.array(tau)).tolist()
            d['ess_approx']=np.minimum(len(samples),n*chain.shape[1]/np.array(tau)).tolist()
            if min(d['ess_approx'])<400:
                flags.append('ESS estimado < 400')
        if n>=4:
            first,last=chain[:n//2],chain[-(n//2):]
            drift=abs(first.mean((0,1))-last.mean((0,1)))/np.maximum(chain.std((0,1)),1e-14)
            d['split_drift_sd']=drift.tolist()
            if max(drift)>.25:
                flags.append('Deriva entre mitades > 0,25 σ')
        if not .1<=meta['acceptance']<=.8:
            flags.append('Aceptación fuera de 10–80 %')
    else:
        d['weight_ess']=float(weights.sum()**2/(weights@weights))
        if d['weight_ess']<400:
            flags.append('ESS ponderado < 400')
        if meta['lnZerr']>.3:
            flags.append('Error de ln Z* > 0,3')
    lo,hi=bounds.T
    near=np.mean(np.minimum(samples-lo,hi-samples)<.01*(hi-lo),axis=0)
    d['edge_fraction']=near.tolist()
    for name,v in zip(meta['parameters'],near):
        if v>.05:
            flags.append(name+' cerca del límite del prior')
    if 'wa' in meta['parameters']:
        i=meta['parameters'].index('wa')
        if np.mean(samples[:,i]+samples[:,i-1]>-.04)>.05:
            flags.append('CPL cerca de w0 + wa = 0')
    if len(samples)>2 and np.all(samples.std(axis=0)>0):
        corr=np.corrcoef(samples.T)
        d['correlations']=corr.tolist()
        for i,j in zip(*np.where(np.triu(abs(corr),1)>.95)):
            flags.append('Correlación fuerte '+meta['parameters'][i]+' / '+meta['parameters'][j])
    for key,v in meta.get('cross',{}).items():
        if v.get('flags'):
            flags.append('CAMB / CLASS · '+key+' · '+', '.join(v['flags']))
    cfg=meta['config']
    if not cfg['cross_check']:
        flags.append('Contraste desactivado')
    if 'cmb' in cfg['datasets'] and cfg['model'] in ('CPL','w0waCDM','Lab'):
        flags.append('Energía dinámica · compresión Planck de ΛCDM aproximada')
    if 'cmb' in cfg['datasets'] and (abs(cfg['mnu']-.06)>1.e-6 or abs(cfg['Neff']-3.046)>1.e-6):
        flags.append('Planck comprimido fuera de neutrinos de referencia')
    if cfg['datasets']==['snia'] and not meta['inputs']['snia'].get('calibrated'):
        flags.append('SNIa sin ancla absoluta para H0')
    if 'growth' in cfg['datasets']:
        flags.append('Crecimiento · una medición de 6dFGS · ns fijo')
    if np.any(np.ptp(samples,axis=0)==0):
        flags.append('Parámetro sin variación')
    meta.update(diagnostics=d,warnings=flags,assessment='review' if flags else 'screened')
