"""Experimental Planck + geometry inference. Only verified components."""
from pathlib import Path
import tempfile,hashlib,json,sys
import os,shutil
from contextlib import contextmanager
import camb,emcee,h5py,numpy as np
from axon.config import AxonConfig
from axon.data.probes import select
from .precision import point,specification,pack


def digest(path):
    p=Path(path).expanduser().resolve(strict=True)
    h=hashlib.sha256()
    for f in sorted(p.rglob('*')) if p.is_dir() else [p]:
        if not f.is_file():
            continue
        h.update(f.relative_to(p).as_posix().encode())
        with f.open('rb') as stream:
            h.update(hashlib.file_digest(stream,'sha256').digest())
    return h.hexdigest()


def verify_component(lkl,vector,expected):
    limits,names=specification(lkl)
    raw=np.asarray(vector,dtype=float).reshape(-1)
    if len(raw)!=sum(k+1 for k in limits)+len(names):
        raise ValueError('Longitud del control clik incorrecta')
    spectra={}
    offset=0
    for name,k in zip(('TT','EE','BB','TE','TB','EB'),limits):
        if k>=0:
            spectra[name]=raw[offset:offset+k+1]
            offset+=k+1
    test=pack(lkl,spectra,dict(zip(names,raw[offset:],strict=True)))
    if not np.array_equal(test,raw):
        raise ValueError('Orden de parÃ¡metros incorrecto')
    value=float(np.asarray(lkl(test)).item())
    if not np.isfinite(value) or value<=-1.e29 or not np.isfinite(expected) or abs(value-expected)>1.e-5:
        raise ValueError(f'Autocontrol clik discrepante Â· {value} frente a {expected}')
    return dict(expected=expected,obtained=value,size=len(test))


def blocks_for(data):
    if set(data)=={'archive_root'}:
        from axon.data.archived import archived
        return archived(data['archive_root'])
    if not data or not set(data)<={'bao','snia'} or data.get('bao','desi')!='desi' or data.get('snia','plus') not in ('binned','plus','shoes'):
        raise ValueError('Se requiere DESI y/o una muestra SN de AXON')
    c=AxonConfig(sn_sample=data.get('snia','plus'))
    return [select(c,k) for k in sorted(data)]


def checked(paths,likelihoods,checks,base):
    if not len(paths)==len(likelihoods)==len(checks) or not paths:
        raise ValueError('Un control independiente por componente')
    hashes=[digest(p) for p in paths]
    if len(set(hashes))!=len(hashes):
        raise ValueError('Contenido clik duplicado')
    results=[]
    for h,lkl,v in zip(hashes,likelihoods,checks):
        if 'sha256' in v and v['sha256']!=h:
            raise ValueError('Componente clik distinto al utilizado al exportar el control')
        if v.get('expected') is None:
            raise ValueError('Falta el valor de referencia externo de clik')
        vector=base/v['vector']
        item=verify_component(lkl,np.loadtxt(vector),float(v['expected']))
        item.update(component=h,vector=digest(vector),implementation=type(lkl).__module__)
        if type(lkl).__module__.split('.')[0]=='clipy':
            from importlib.metadata import version
            item.update(clipy=version('clipy-like'),astropy=version('astropy'))
        results.append(item)
    return results


def physical(params):
    if 'Ob' not in params:
        return params
    if 'Obh2' in params:
        raise ValueError('Ob / Obh2')
    p=params.copy()
    p['Obh2']=p.pop('Ob')*(p['H0']/100)**2
    return p


def validate_design(job):
    params,nuisance=job['params'],job['nuisance']
    if ('M' in params)!=('archive_root' in job['datasets']):
        raise ValueError('M solo para el archivo historico')
    from axon.core.primordial import validate
    validate(params,job['bounds'])
    physical(params)
    names=list(job['bounds'])
    if set(job)-{'params','nuisance','bounds','gaussian','datasets','walkers','steps','burn','seed','block'}:
        raise ValueError('Opciones de Precision desconocidas')
    if not names or set(params)&set(nuisance) or set(names)-set(params)-set(nuisance):
        raise ValueError('ParÃ¡metros libres vacÃ­os, ambiguos o desconocidos')
    if set(job.get('gaussian',{}))-set(names):
        raise ValueError('Prior sobre parÃ¡metro no muestreado')
    for mean,sd in job.get('gaussian',{}).values():
        if not np.isfinite([mean,sd]).all() or sd<=0:
            raise ValueError('Prior no vÃ¡lido')
    lo,hi=np.asarray(list(job['bounds'].values()),float).T
    center=np.array([{**params,**nuisance}[k] for k in names],float)
    if not np.isfinite([lo,hi,center]).all() or np.any(center<=lo) or np.any(center>=hi):
        raise ValueError('El punto inicial debe ser interior a los lÃ­mites')
    w,n,burn,block=[job[k] for k in ('walkers','steps','burn','block')]
    if any(type(k)!=int for k in (w,n,burn,block,job['seed'])) or w<2*len(names) or not 0<=burn<n or block<1:
        raise ValueError('Caminantes, semilla, descarte o bloque no vÃ¡lidos')
    return names,lo,hi,center


def initialize(positions,target,pool=None):
    lp=np.array(list((pool.map if pool is not None else map)(target,positions)))
    if not np.isfinite(lp).all() or np.any(lp<=-1.e29):
        raise ValueError('Inicio con propuestas invÃ¡lidas. Aleja el centro de los lÃ­mites.')
    return lp


def prepare(job,model,likelihoods,checks):
    names,lo,hi,center=validate_design(job)
    if len(checks)!=len(likelihoods) or not checks or any(
            not np.isfinite([c['obtained'],c['expected']]).all() or abs(c['obtained']-c['expected'])>1.e-5
            for c in checks):
        raise ValueError('Sin controles de referencia')
    blocks=blocks_for(job['datasets'])
    params,nuisance=job['params'],job['nuisance']
    def target(x):
        if not np.isfinite(x).all() or np.any(x<lo) or np.any(x>hi):
            return -np.inf
        p=params.copy()
        q=nuisance.copy()
        for name,value in zip(names,x):
            (p if name in p else q)[name]=float(value)
        original={**p,**q}
        p=physical(p)
        if 'archive_root' in job['datasets'] and p['Obh2']>.033:
            return -np.inf
        if min(p[k] for k in ('H0','Om','Obh2','As','ns','Neff'))<=0 or p['mnu']<0 or p['tau']<0:
            return -np.inf
        if p['Om']*(p['H0']/100)**2<=p['Obh2']+p['mnu']/93.14 or p.get('w0',-1)+p.get('wa',0)>=0:
            return -np.inf
        v=point(likelihoods,model,p,q,blocks=blocks)['loglike']
        for k,(mean,sd) in job.get('gaussian',{}).items():
            v-=.5*((original[k]-mean)/sd)**2
        return v if np.isfinite(v) and v>-1.e29 else -np.inf
    initial_params=physical(params)
    if 'archive_root' in job['datasets'] and initial_params['Obh2']>.033:
        raise ValueError('Obh2 > 0.033')
    initial=point(likelihoods,model,initial_params,nuisance,blocks=blocks)
    identity=dict(job=job,parameters=names,model=model,checks=checks,camb=camb.__version__,
                  emcee=emcee.__version__,numpy=np.__version__,python=sys.version,code=digest(__file__),
                  physics={name:digest(Path(__file__).parent/name) for name in
                           ('precision.py','parallel.py','../core/boltzmann.py','../core/primordial.py','../data/probes.py','../data/archived.py','../data/observations.py')},
                  data={v.kind:hashlib.sha256(v.frame.to_csv(index=False).encode()+v.cov.tobytes()).hexdigest() for v in blocks})
    fingerprint=hashlib.sha256(json.dumps(identity,sort_keys=True,allow_nan=False).encode()).hexdigest()
    return target,identity,fingerprint,initial


def block_digest(group):
    h=hashlib.sha256()
    for name in ('x','lp','keys'):
        h.update(group[name][:].tobytes())
    for name in ('pos','has','cached'):
        h.update(np.asarray(group.attrs[name]).tobytes())
    return h.hexdigest()


def verify_prefix(src,start,block,w,d):
    for end in range(block,start+1,block):
        if str(end) not in src:
            raise ValueError('Falta un bloque confirmado')
        g=src[str(end)]
        if (g['x'].shape!=(block,w,d) or g['lp'].shape!=(block,w) or
                g['keys'].shape!=(624,) or not 0<=g.attrs['pos']<=624 or
                g.attrs['has'] not in (0,1) or g.attrs.get('sha256')!=block_digest(g)):
            raise ValueError('Bloque HDF5 alterado o incompleto')


@contextmanager
def staging(path):
    """Keep the last closed HDF5 snapshot immutable until replacement."""
    tmp = path.with_suffix('.pending')
    try:
        if path.exists():
            shutil.copyfile(path,tmp)
        with h5py.File(tmp,'a') as handle:
            yield handle
        with tmp.open('rb+') as stream:
            os.fsync(stream.fileno())
        os.replace(tmp,path)
    finally:
        tmp.unlink(missing_ok=True)


def run(job,model,likelihoods,checks,out,resume=None,stop=None,*,pool=None):
    target,identity,fingerprint,initial=prepare(job,model,likelihoods,checks)
    names,lo,hi,center=validate_design(job)
    if pool is not None:
        pool.bind(fingerprint)
    out=Path(out)
    out.mkdir(exist_ok=True,parents=True)
    folder=Path(tempfile.mkdtemp(prefix='precision-',dir=out))
    path=folder/'chain.h5'
    n,w,d=job['steps'],job['walkers'],len(names)
    sampler=emcee.EnsembleSampler(w,d,target,pool=pool)
    start=0
    if resume:
        with h5py.File(resume,'r') as src:
            if src.attrs['fingerprint']!=fingerprint:
                raise ValueError('ConfiguraciÃ³n o componentes distintos')
            start=int(src.attrs['committed'])
            if not 0<start<n or start%job['block']:
                raise ValueError('Sin bloque reanudable')
            verify_prefix(src,start,job['block'],w,d)
            group=src[str(start)]
            state=emcee.State(group['x'][-1],log_prob=group['lp'][-1],random_state=(
                'MT19937',group['keys'][:],int(group.attrs['pos']),int(group.attrs['has']),float(group.attrs['cached'])))
            if not np.isfinite(state.log_prob).all() or not np.allclose(initialize(state.coords,target,pool),
                         state.log_prob,rtol=0,atol=1.e-7):
                raise ValueError('El estado final no reproduce la verosimilitud')
            with staging(path) as dest:
                dest.attrs.update(fingerprint=fingerprint,committed=start)
                for k in src:
                    if int(k)<=start:
                        src.copy(k,dest)
    else:
        rng=np.random.default_rng(job['seed'])
        coords=center+rng.normal(size=(w,d))*(hi-lo)*.001
        lp=initialize(coords,target,pool)
        state=emcee.State(coords,log_prob=lp,random_state=np.random.RandomState(job['seed']).get_state())
    meta=dict(identity=identity,fingerprint=fingerprint,initial=initial,status='running',continued_from=start)
    meta['execution']=pool.info if pool is not None else dict(mode='serial',workers=0)
    def write():
        tmp=folder/'run.tmp'
        tmp.write_text(json.dumps(meta,indent=2,allow_nan=False),encoding='utf8')
        tmp.replace(folder/'run.json')
    write()
    print(folder,flush=True)
    try:
        while start<n:
            end=min(start+job['block'],n)
            states=list(sampler.sample(state,iterations=end-start,store=False))
            state=states[-1]
            with staging(path) as f:
                if not start:
                    f.attrs.update(fingerprint=fingerprint,committed=0)
                elif f.attrs['fingerprint']!=fingerprint or f.attrs['committed']!=start:
                    raise ValueError('Checkpoint changed before commit')
                g=f.create_group(str(end))
                g.create_dataset('x',data=np.stack([s.coords for s in states]),fletcher32=True)
                g.create_dataset('lp',data=np.stack([s.log_prob for s in states]),fletcher32=True)
                _,keys,pos,has,cached=state.random_state
                g.create_dataset('keys',data=keys,fletcher32=True)
                g.attrs.update(pos=pos,has=has,cached=cached)
                g.attrs['sha256']=block_digest(g)
                f.flush()
                f.attrs.modify('committed',end)
            start=end
            print(f'{end}/{n}',flush=True)
            if end<n and stop and stop(end):
                raise InterruptedError(str(path))
        with h5py.File(path,'r') as f:
            x=np.concatenate([f[k]['x'][:] for k in sorted(f,key=int)])[job['burn']:]
        meta.update(status='complete',quantiles=np.percentile(x,[16,50,84],axis=(0,1)).tolist(),
                    convergence='not assessed')
        write()
        return folder
    except BaseException as e:
        meta.update(status='interrupted' if isinstance(e,(KeyboardInterrupt,InterruptedError)) else 'failed',error=str(e))
        write()
        raise
