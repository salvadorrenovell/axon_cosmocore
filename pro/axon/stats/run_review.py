"""Cross-run review of desktop runs. No pooling of dependent emcee walkers."""
from contextlib import ExitStack
from pathlib import Path
import hashlib
import json
import h5py
import numpy as np
from .replication import diagnostic, group_id
from .models import models


def canonical(obj):
    return json.dumps(obj,sort_keys=True,allow_nan=False)


def describe(folder):
    folder = Path(folder)
    path = folder/'run.json'
    if path.stat().st_size>4*1024**2:
        raise ValueError('Registro demasiado grande.')
    m = json.loads(path.read_bytes())
    from axon.run_integrity import verify_manifest
    verify_manifest(m)
    if m['status']!='complete':
        raise ValueError('Selecciona únicamente trabajos finalizados.')
    if 'identity' in m:
        identity = m['identity']
        if hashlib.sha256(canonical(identity).encode()).hexdigest()!=m['fingerprint']:
            raise ValueError('Identidad Precision alterada.')
        job = identity['job'].copy()
        seed = job.pop('seed')
        names = list(job['bounds'])
        if names!=identity['parameters']:
            raise ValueError('Orden de parámetros incorrecto.')
        key = canonical(dict(identity,job=job))
        mode,model = 'Precision',identity['model']
        steps,walkers,burn = job['steps'],job['walkers'],job['burn']
    else:
        cfg = m['config']
        if cfg['sampler_type']!='emcee':
            raise ValueError('Se requieren cadenas emcee. Para dynesty consulta el ESS ponderado individual.')
        s = cfg['sampler']
        steps,walkers,burn = s['n_steps'],s['n_walkers'],s['n_burn']
        seed,names = cfg['random_seed'],m['parameters']
        mode,model = 'Lite',cfg['model']
        key = canonical([group_id(m),m['convention'],m['prior'],m['camb'],m['emcee'],m['numpy'],m['class_version']])
    if not names or len(set(names))!=len(names) or not (0<=burn<steps and walkers>=1):
        raise ValueError('Diseño de cadena inválido.')
    return dict(folder=folder,meta=m,mode=mode,model=model,key=key,seed=seed,
                names=names,steps=steps,walkers=walkers,burn=burn)


def verify(run,stack):
    m = run['meta']
    raw = stack.enter_context((run['folder']/'chain.h5').open('rb'))
    checksum = hashlib.file_digest(raw,'sha256').hexdigest()
    raw.seek(0)
    f = stack.enter_context(h5py.File(raw,'r'))
    n,w,d = run['steps'],run['walkers'],len(run['names'])
    if run['mode']=='Lite':
        if checksum!=m['artifacts']['chain.h5']:
            raise ValueError('Huella de cadena Lite incorrecta.')
        if f['mcmc/log_prob'].shape!=(n,w):
            raise ValueError('Faltan logprobabilidades.')
        blocks = [(0,n,f['mcmc/chain'])]
    else:
        from axon.pipeline.joint import block_digest
        if f.attrs['fingerprint']!=m['fingerprint'] or f.attrs['committed']!=n:
            raise ValueError('Cadena Precision incompleta.')
        block = m['identity']['job']['block']
        blocks = []
        for i in range(0,n,block):
            end = min(i+block,n)
            g = f[str(end)]
            if (g['lp'].shape!=(end-i,w) or g['keys'].shape!=(624,) or
                    g.attrs['sha256']!=block_digest(g)):
                raise ValueError('Bloque de Precision alterado.')
            blocks.append((i,end,g['x']))
    if any(t.shape!=(b-a,w,d) for a,b,t in blocks):
        raise ValueError('Dimensiones de cadena incompatibles.')
    run.update(blocks=blocks,checksum=checksum)


def inspect_samples(run):
    """Streaming centred covariance and duplicate check after burn-in."""
    d = len(run['names'])
    total = 0
    mean = np.zeros(d)
    cov = np.zeros((d,d))
    digest = hashlib.sha256()
    for a,b,t in run['blocks']:
        for start in range(max(a,run['burn']),b,256):
            x = t[start-a:min(start+256,b)-a].reshape(-1,d).astype('<f8',copy=False)
            if not np.isfinite(x).all():
                raise ValueError('Coordenadas no finitas.')
            digest.update(x.tobytes())
            mu = x.mean(axis=0)
            delta = mu-mean
            centered = x-mu
            cov += centered.T@centered + np.outer(delta,delta)*total*len(x)/(total+len(x))
            total += len(x)
            mean += delta*len(x)/total
    sd = np.sqrt(cov.diagonal())
    norm = np.outer(sd,sd)
    corr = np.divide(cov,norm,out=np.zeros_like(cov),where=norm>0)
    pairs = []
    for i,j in zip(*np.where(np.triu(abs(corr)>=.95,1))):
        pairs.append(dict(x=run['names'][i],y=run['names'][j],r=float(np.clip(corr[i,j],-1,1))))
    return dict(id=run['folder'].name,seed=run['seed'],sha256=run['checksum'],
                coordinates=digest.hexdigest(),strong_pairs=pairs,
                constant=[k for k,s in zip(run['names'],sd) if not s],
                warnings=run['meta'].get('warnings',[]))


def trace(run,walker,param):
    return np.concatenate([t[max(run['burn']-a,0):,walker,param]
                           for a,b,t in run['blocks'] if b>run['burn']])


def compare_models(runs):
    if any(r['mode']!='Lite' for r in runs):
        raise ValueError('AIC exploratorio disponible solo entre modelos Lite.')
    entries = []
    for r in runs:
        m = r['meta']
        cfg = m['config']
        if cfg['use_gaussian_priors'] or not m['prior'].startswith('uniform'):
            raise ValueError('La comparación requiere priors uniformes.')
        entries.append((dict(id=r['folder'].name),r['folder'],m))
    def signature(r):
        m = r['meta']
        cfg = m['config']
        return canonical([m['version'],m['inputs'],m['convention'],cfg['physics'],
                          cfg['datasets'],m['camb'],m['class_version'],cfg['sampler']])
    if len(set(map(signature,runs)))!=1:
        raise ValueError('Se requieren datos, motor, versiones, muestreo y convención comunes.')
    tables = models({'selection':entries})
    if len(tables)!=1 or len(tables[0])!=len(runs):
        raise ValueError('Selecciona un único ajuste finalizado por hipótesis.')
    return tables[0]


def review(folders):
    if not 2<=len(folders)<=6:
        raise ValueError('Selecciona entre dos y seis trabajos.')
    runs = [describe(p) for p in folders]
    first = runs[0]
    if len({r['mode'] for r in runs})!=1:
        raise ValueError('Analiza Lite y Precision por separado.')
    hypotheses = {(r['model'],canonical(r['meta'].get('config',{}).get('lab_nodes',[]))) for r in runs}
    replicas = len(hypotheses)==1
    if replicas:
        if len({r['key'] for r in runs})!=1:
            raise ValueError('Las réplicas requieren el mismo diseño, datos y versiones.')
        if len(runs)<4 or first['steps']-first['burn']<20:
            raise ValueError('Se necesitan al menos cuatro réplicas con 20 pasos útiles cada una.')
        seeds = [r['seed'] for r in runs]
        if any(type(s)!=int for s in seeds) or len(set(seeds))!=len(seeds):
            raise ValueError('Semillas ausentes o repetidas. Genera réplicas con semillas distintas.')
    with ExitStack() as stack:
        for run in runs:
            verify(run,stack)
        sources = [inspect_samples(r) for r in runs]
        if len({s['coordinates'] for s in sources})!=len(runs):
            raise ValueError('Se han detectado muestras duplicadas después del descarte.')
        if not replicas:
            return dict(kind='models',sources=sources,table=compare_models(runs))
        metrics = {}
        for j,key in enumerate(first['names']):
            values = [diagnostic([trace(r,i,j) for r in runs]) for i in range(first['walkers'])]
            ratios = [v['rhat'] for v in values]
            rh = None if None in ratios else max(ratios)
            bulk,tail = (min(v[k] for v in values) for k in ('bulk','tail'))
            metrics[key] = dict(max_rhat=rh,min_bulk=bulk,min_tail=tail,walkers=values,
                                within_limits=rh is not None and rh<1.01 and min(bulk,tail)>=400)
        return dict(kind='replicas',model=first['model'],mode=first['mode'],sources=sources,
                    retained=first['steps']-first['burn'],walkers=first['walkers'],parameters=metrics,
                    thresholds=dict(rhat_exclusive=1.01,ess_min=400))
