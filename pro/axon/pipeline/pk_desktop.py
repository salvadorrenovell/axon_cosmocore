"""Paired CAMB predictions for the interactive primordial spectrum panel."""
from pathlib import Path
import tempfile,hashlib,json
import numpy as np
import camb
from axon.core.primordial import configure,validate
from axon.core.boltzmann import BoltzmannSolver
from axon.core.lab import apply_table
from axon.pipeline.runner import MODELS


def design(cfg,feature):
    if set(feature)!={'pk_amp','pk_k','pk_width'}:
        raise ValueError('Incomplete P(k) parameters')
    validate(feature)
    p={k:float(getattr(cfg,k)) for k in ('H0','Om','Obh2','As','ns','mnu','Neff',*MODELS[cfg.model])}
    return dict(model=cfg.model,params=p,feature=dict(feature),lab_nodes=cfg.lab_nodes if cfg.model=='Lab' else (),
                tau=.054,lmax=2000,lens_potential_accuracy=0,camb=camb.__version__,
                scope='Theoretical CAMB comparison only. No observations or inference.',
                units=dict(k='1/Mpc',primordial='dimensionless',Dl='microK^2'))


def preview(job):
    p=camb.CAMBparams()
    k=np.geomspace(.0001,.5,1601)
    configure(p,job['params'])
    base=p.scalar_power(k)
    configure(p,{**job['params'],**job['feature']})
    return np.column_stack((k,base,p.scalar_power(k)))


def compute(job,cancel=lambda:False,progress=lambda i:None):
    p=job['params']
    if p.get('w0',-1)+p.get('wa',0)>=0:
        raise ValueError('w0 + wa < 0')
    out=[]
    for i,extra in enumerate(({},job['feature'])):
        if cancel():
            raise InterruptedError()
        progress(i)
        b=BoltzmannSolver()
        b.setup_model({**p,**extra},job['model'].lower())
        if job['model']=='Lab':
            apply_table(b.pars,job['lab_nodes'],{})
        b.pars.Reion.set_tau(job['tau'])
        b.pars.set_for_lmax(job['lmax'],lens_potential_accuracy=job['lens_potential_accuracy'])
        r=camb.get_results(b.pars)
        dl=r.get_lensed_scalar_cls(lmax=job['lmax'],CMB_unit='muK',raw_cl=False)[2:,[0,1,3]]
        if not np.isfinite(dl).all():
            raise ValueError('Non-finite CAMB output')
        out.append(dl)
    if cancel():
        raise InterruptedError()
    return np.column_stack((np.arange(2,job['lmax']+1),*out))


def export(parent,job,pk,dl,figure,view):
    if dl is None or dl.shape!=(job['lmax']-1,7) or not np.isfinite(dl).all():
        raise ValueError('Incomplete spectra')
    np.testing.assert_array_equal(pk,preview(job))
    folder=Path(tempfile.mkdtemp(prefix='AXON-Pk-',dir=parent))
    np.savetxt(folder/'primordial.csv',pk,delimiter=',',header='k_Mpc_inv,P_base,P_feature',comments='')
    np.savetxt(folder/'cmb.csv',dl,delimiter=',',
               header='ell,TT_base,EE_base,TE_base,TT_feature,EE_feature,TE_feature',comments='')
    figure.savefig(folder/'plot.png',dpi=180,bbox_inches='tight')
    hashes={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in folder.iterdir()}
    (folder/'run.json').write_text(json.dumps(dict(job,view=view,sha256=hashes),allow_nan=False,indent=2),'utf8')
    return folder