"""Optional point-level Planck temperature and polarization adapter. No fallback."""
from pathlib import Path
import numpy as np
import camb
from axon.core.boltzmann import BoltzmannCode

ORDER=('TT','EE','BB','TE','TB','EB')


def load_clik(paths,backend='clik'):
    if not paths:
        raise ValueError('El modo full requiere al menos un --clik-file')
    files=[Path(p).expanduser().resolve(strict=True) for p in paths]
    if len(set(files))!=len(files):
        raise ValueError('Bloque clik duplicado')
    if backend=='clipy':
        from contextlib import redirect_stdout
        import sys
        import clipy
        with redirect_stdout(sys.stderr):
            return [clipy.clik(str(p)) for p in files]
    if backend!='clik':
        raise ValueError(backend)
    try:
        import clik
    except ImportError as exc:
        raise RuntimeError('No se puede importar clik en este entorno') from exc
    return [clik.clik(str(p)) for p in files]


def specification(lkl):
    limits=tuple(map(int,lkl.get_lmax()))
    used=tuple(map(bool,lkl.get_has_cl())) if hasattr(lkl,"get_has_cl") else tuple(k>=0 for k in limits)
    if len(limits)!=6 or len(used)!=6 or not any(used) or any(b!=(k>=0) for k,b in zip(limits,used)):
        raise ValueError('Se requiere clik TT/EE/BB/TE sin lente independiente')
    if any(used[4:]) or max(limits)>6000:
        raise ValueError('Espectros o multipolos sin soporte')
    names=[v.decode() if isinstance(v,bytes) else str(v) for v in lkl.get_extra_parameter_names()]
    return limits,names


def pack(lkl,spectra,nuisance):
    limits,names=specification(lkl)
    values=[]
    for name,lmax in zip(ORDER,limits):
        if lmax<0:
            continue
        if name not in spectra or np.shape(spectra[name])!=(len(spectra[name]),) or len(spectra[name])<=lmax:
            raise ValueError('Espectro ausente o incompleto '+name)
        values.extend(spectra[name][:lmax+1])
    for name in names:
        if name not in nuisance:
            raise ValueError('Falta el parámetro de clik '+name)
        values.append(nuisance[name])
    vector=np.asarray(values,dtype=np.float64)
    if not np.isfinite(vector).all():
        raise ValueError('Vector clik no finito')
    return vector


def point(likelihoods,model,params,nuisance,*,blocks=(),accuracy='standard'):
    if model not in ('LCDM','wCDM','oLCDM','CPL'):
        raise ValueError('Modelo sin soporte para espectros')
    from axon.data.archived import ArchivedSN
    archived=any(isinstance(v,ArchivedSN) for v in blocks)
    if archived!=('M' in params) or (archived and not np.isfinite(params['M'])):
        raise ValueError('M solo para el archivo historico')
    original=params
    if archived:
        params={k:v for k,v in params.items() if k!='M'}
    fields={'H0','Om','Obh2','As','ns','tau','mnu','Neff'}|set(
        dict(LCDM=[],wCDM=['w0'],oLCDM=['Ok'],CPL=['w0','wa'])[model])
    from axon.core.primordial import validate,LIMITS
    if validate(params):
        fields.update(LIMITS)
    if set(params)!=fields or not np.isfinite(list(params.values())).all():
        raise ValueError('Especifica exactamente '+', '.join(sorted(fields)))
    if not likelihoods:
        raise ValueError('Faltan componentes Planck')
    kinds=[b.kind for b in blocks]
    if len(set(kinds))!=len(kinds) or not set(kinds)<={'bao','snia'}:
        raise ValueError('Bloque incompatible con Planck')
    if min(params[k] for k in ('H0','Om','Obh2','As','ns','Neff'))<=0 or params['mnu']<0 or params['tau']<0:
        raise ValueError('Parámetros físicos inválidos')
    if params['Om']*(params['H0']/100)**2<=params['Obh2']+params['mnu']/93.14:
        raise ValueError('Materia fría no positiva')
    if params.get('w0',-1)+params.get('wa',0)>=0:
        raise ValueError('Energía oscura temprana no admitida')
    specs=[specification(lkl) for lkl in likelihoods]
    names={k for _,extra in specs for k in extra}
    if set(nuisance)!=names:
        raise ValueError('Parámetros auxiliares requeridos '+', '.join(sorted(names)))
    lmax=max(max(l) for l,_ in specs)
    b=BoltzmannCode(model)
    b.solver.setup_model(params,model.lower())
    p=b.solver.pars
    p.Reion.set_tau(params['tau'])
    if accuracy=='standard':
        p.set_for_lmax(max(100,lmax),lens_potential_accuracy=1)
    elif accuracy=='reference':
        p.set_accuracy(AccuracyBoost=1.5,lAccuracyBoost=1.5,lSampleBoost=1.5)
        p.set_for_lmax(max(3000,lmax),lens_potential_accuracy=2)
    else:
        raise ValueError('Unknown CAMB accuracy profile')
    b.results=camb.get_results(p)
    cls=b.results.get_lensed_scalar_cls(lmax=lmax,CMB_unit='muK',raw_cl=True)
    spectra=dict(zip(ORDER[:4],cls.T))
    terms=[]
    for lkl in likelihoods:
        value=float(np.asarray(lkl(pack(lkl,spectra,nuisance))).item())
        if not np.isfinite(value) or value<=-1.e29:
            raise ValueError('clik rechazó el punto')
        terms.append(value)
    geometry={v.kind:float(v.loglike(b,original) if isinstance(v,ArchivedSN) else v.loglike(b)) for v in blocks}
    rd=float(b.get_rs_drag())
    total=sum(terms)+sum(geometry.values())
    if not np.isfinite(total) or not np.isfinite(rd) or rd<=0:
        raise ValueError('Fondo o verosimilitud no válidos')
    return dict(model=model,params=original,nuisance=nuisance,accuracy=accuracy,raw_cl=True,units='microK^2',
                loglike_by_file=terms,geometry=geometry,rdrag_Mpc=rd,loglike=total,
                scope='Planck + geometría' if blocks else 'Planck point only')
