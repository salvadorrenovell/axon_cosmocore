"""Cross-run diagnostics for independent emcee ensembles at fixed walker index."""
from contextlib import ExitStack
from pathlib import Path
import json
import h5py
import numpy as np
from scipy.stats import rankdata
from scipy.special import ndtri
from scipy.fft import rfft,irfft,next_fast_len


def rank(x):
    return ndtri((rankdata(x).reshape(x.shape)-.375)/(x.size+.25))


def variance(x):
    n=x.shape[1]
    within=x.var(axis=1,ddof=1).mean()
    return within,(1-1/n)*within+x.mean(axis=1).var(ddof=1)


def rhat(x):
    w,v=variance(x)
    return float(np.sqrt(v/w)) if w>0 else np.inf


def ess(x):
    n=x.shape[1]
    w,v=variance(x)
    if w<=0 or v<=0:
        return 0.
    size=next_fast_len(2*n)
    ft=rfft(x-x.mean(axis=1,keepdims=True),n=size,axis=1)
    ac=irfft((abs(ft)**2).mean(axis=0),n=size)[:n]/n
    rho=1-(w-ac)/v
    rho[0]=1.
    pairs=rho[:n//2*2].reshape(-1,2).sum(axis=1)
    # Truncate before the final tested pair. Its even lag
    # contributes once, in addition to the monotone sequence of full pairs.
    stop=np.flatnonzero(pairs<=0)
    end=min(int(stop[0]) if stop.size else len(pairs),(n-3)//2)
    edge=rho[2*end] if pairs[end]>=0 else max(0.,rho[2*end])
    integrated=2*np.minimum.accumulate(pairs[:end]).sum()-1+edge
    return float(x.size/max(1/np.log10(x.size),integrated))


def diagnostic(chains):
    x=np.asarray(chains,float)
    if x.ndim!=2 or len(x)<4 or x.shape[1]<20 or not np.isfinite(x).all():
        raise ValueError('Se necesitan cuatro réplicas finitas y al menos 20 pasos útiles.')
    a,b=np.quantile(x,[.05,.95])
    n=x.shape[1]//2
    x=np.concatenate([x[:,:n],x[:,-n:]])
    z=rank(x)
    ratio=max(rhat(z),rhat(rank(abs(x-np.median(x)))))
    return dict(rhat=ratio if np.isfinite(ratio) else None,bulk=ess(z),
                tail=min(ess((x<=a).astype(float)),ess((x<=b).astype(float))))


def summarize(files,burn,names):
    shape=files[0].shape
    if len(shape)!=3 or shape[-1]!=len(names) or any(t.shape!=shape for t in files):
        raise ValueError('Cadenas incompatibles')
    result={}
    for j,key in enumerate(names):
        stats=[diagnostic([t[burn:,i,j] for t in files]) for i in range(shape[1])]
        ratios=[r['rhat'] for r in stats]
        result[key]=dict(max_rhat=None if None in ratios else max(ratios),
                         min_bulk=min(r['bulk'] for r in stats),min_tail=min(r['tail'] for r in stats),
                         walkers=stats)
    return result


def group_id(m):
    c=m['config'].copy()
    for k in ('output_dir','random_seed','run_id'):
        c.pop(k,None)
    return json.dumps([c,m['inputs'],m['parameters'],m['bounds'],m['version']],sort_keys=True)


def compare_pairs(groups):
    from scipy.stats import wasserstein_distance
    pairs={}
    for entries in groups.values():
        for r,path,m in entries:
            c=m['config']
            if c['random_seed'] is None:
                continue
            signature=json.loads(group_id(m))
            engine=signature[0]['physics'].pop('theory_engine')
            key=(json.dumps(signature,sort_keys=True),c['random_seed'])
            pairs.setdefault(key,{}).setdefault(engine,[]).append((r,path,m))
    comparisons=[]
    for (_,seed),pair in pairs.items():
        if any(len(pair.get(k,[]))!=1 for k in ('camb','class')):
            continue
        a,b=[pair[k][0] for k in ('camb','class')]
        d=dict(seed=seed,camb_id=a[0]['id'],class_id=b[0]['id'],parameters={})
        for i,k in enumerate(a[2]['parameters']):
            x,y=[np.loadtxt(e[1]/'samples.csv',delimiter=',',skiprows=1,usecols=i,ndmin=1) for e in (a,b)]
            if not np.isfinite(x).all() or not np.isfinite(y).all():
                raise ValueError('Muestras no finitas en la comparación')
            d['parameters'][k]=dict(W1=float(wasserstein_distance(x,y)),
                                    median_shift=float(np.median(y)-np.median(x)))
        comparisons.append(d)
    return comparisons


def audit(folder,rows):
    root=Path(folder)
    groups={}
    for r in rows:
        if r['state']!='complete':
            continue
        path=root/r['directory']
        if path.resolve().parent!=root.resolve():
            raise ValueError('Ruta de ejecución no válida')
        m=json.loads((path/'run.json').read_text('utf8'))
        from axon.run_integrity import verify_manifest
        verify_manifest(m)
        from hashlib import file_digest
        if m['status']!='complete':
            raise ValueError('Registro incompleto')
        files=['samples.csv','chain.h5' if m['config']['sampler_type']=='emcee' else 'nested.npz']
        if 'growth' in m['config']['datasets']:
            files.append('growth.csv')
        for filename in files:
            with (path/filename).open('rb') as stream:
                if file_digest(stream,'sha256').hexdigest()!=m.get('artifacts',{}).get(filename):
                    raise ValueError('Huella de archivo incorrecta: '+filename)
        groups.setdefault(group_id(m),[]).append((r,path,m))
    report=dict(total=len(rows),incomplete=sum(r['state']!='complete' for r in rows),groups=[])
    lines=['AXON 2.7 · Fiabilidad estadística',f"Trabajos incompletos {report['incomplete']} / {len(rows)}",
           'Criterios por posición de caminante · R̂ < 1,01 · ESS central y de colas ≥ 400',
           'Los criterios son diagnósticos. No garantizan convergencia.']
    for entries in groups.values():
        m=entries[0][2]
        c=m['config']
        seeds=[e[2]['config']['random_seed'] for e in entries]
        g=dict(ids=[e[0]['id'] for e in entries],model=c['model'],engine=c['physics']['theory_engine'],
               seeds=seeds,warnings=sorted({w for _,_,meta in entries for w in meta['warnings']}))
        report['groups'].append(g)
        lines.append(f"\n{g['model']} · {g['engine']} · filas {g['ids']} · semillas {seeds}")
        if c['sampler_type']!='emcee':
            reason='Dynesty · consultar ESS ponderado individual'
        elif None in seeds or len(set(seeds))!=len(seeds):
            reason='Semillas repetidas o ausentes'
        elif len(entries)<4 or c['sampler']['n_steps']-c['sampler']['n_burn']<20:
            reason='Mínimo de cuatro réplicas y 20 pasos tras el descarte'
        else:
            reason=''
        if reason:
            g.update(state='insufficient',reason=reason)
            lines.append('Sin diagnóstico conjunto · '+reason)
        else:
            with ExitStack() as stack:
                files=[stack.enter_context(h5py.File(p/'chain.h5','r'))['mcmc/chain'] for _,p,_ in entries]
                g['parameters']=summarize(files,c['sampler']['n_burn'],m['parameters'])
            ok=not g['warnings'] and not report['incomplete']
            for name,d in g['parameters'].items():
                rh=d['max_rhat']
                ok=ok and rh is not None and rh<1.01 and min(d['min_bulk'],d['min_tail'])>=400
                label='indeterminado' if rh is None else f'{rh:.5f}'
                lines.append(f"{name} · R̂ máx. {label} · ESS mín. central {d['min_bulk']:.1f} · colas {d['min_tail']:.1f}")
            g['state']='within_limits' if ok else 'review'
            lines.append('Dentro de los criterios' if ok else 'Revisar antes de interpretar')
        lines.extend('• '+w for w in g['warnings'])
    from .models import models
    report['models']=models(groups)
    for table in report['models']:
        lines.append('\nModelos · AIC aproximado con el mejor punto muestreado')
        lines.append('Descriptivo. Revisar convergencia y diferencias de presupuesto.')
        for v in table:
            lines.append(f"#{v['id']} {v['model']} · k {v['k']} · χ² {v['chi2_sample']:.4f} · ΔAIC aprox. {v['delta']:.4f}")
    report['engine_pairs']=compare_pairs(groups)
    if report['engine_pairs']:
        lines.append('\nCAMB y CLASS · comparación descriptiva de marginales por semilla')
        lines.append('W1 en unidades del parámetro. Revisar la convergencia antes de interpretar.')
        for pair in report['engine_pairs']:
            lines.append(f"CAMB #{pair['camb_id']} · CLASS #{pair['class_id']} · semilla {pair['seed']}")
            for name,d in pair['parameters'].items():
                lines.append(f"{name} · W1 {d['W1']:.6g} · mediana CLASS menos CAMB {d['median_shift']:+.6g}")
    if not groups:
        lines.append('Sin ejecuciones completas.')
    (root/'reliability.json').write_text(json.dumps(report,indent=2,ensure_ascii=False,allow_nan=False),encoding='utf8')
    (root/'reliability.txt').write_text('\n'.join(lines),encoding='utf8')
    return report
