"""Read bounded previews from completed, checked local runs."""
from dataclasses import dataclass
import hashlib
from pathlib import Path
import numpy as np
from .catalog import load_record

LIMIT = 24000


@dataclass
class Posterior:
    folder: Path
    mode: str
    model: str
    method: str
    names: list
    points: np.ndarray
    quantiles: np.ndarray
    count: int
    steps: np.ndarray
    traces: np.ndarray
    burn: int
    notes: list
    diagnostics: dict
    reference: str
    data: str
    settings: str


def verify(stream,expected):
    if not expected or hashlib.file_digest(stream,'sha256').hexdigest()!=expected:
        raise ValueError('El archivo de muestras no coincide con su huella.')
    stream.seek(0)


def read_posterior(folder):
    folder = Path(folder)
    path = folder/'run.json'
    entry,doc = load_record(path)
    if entry.state!='complete':
        raise ValueError('Solo se pueden explorar cadenas finalizadas.')
    names = list(entry.intervals)
    q = np.array(list(entry.intervals.values())).T
    dims = len(names)
    notes = list(entry.warnings)
    diagnostics = doc.get('diagnostics',{})
    if entry.mode=='Precision':
        from .precision_jobs import inspect_run
        meta,end,traces,stride,_ = inspect_run(folder)
        if meta!=doc:
            raise ValueError('La ejecución ha cambiado durante la lectura.')
        job = meta['identity']['job']
        burn = job['burn']
        steps = np.arange(1,end+1,stride)
        ref = doc['fingerprint']
        count = (end-burn)*job['walkers']
        source = 'precision'
        settings = f"{job['walkers']} caminantes    /    {end} pasos    /    semilla {job['seed']}"
        datasets = 'Planck 2018 + '+ ' + '.join(str(v) for v in job['datasets'].values())
    else:
        sampler = doc['config']['sampler']
        burn = sampler['n_burn']
        datasets = ' + '.join(str(v.get('source',k)) for k,v in doc['inputs'].items())
        settings = f"Semilla {doc['config'].get('random_seed','?')}" 
        source = doc['config']['sampler_type']
        if source=='nested':
            source='dynesty'
        if source=='emcee':
            end,w,thin = (sampler[k] for k in ('n_steps','n_walkers','n_thin'))
            if (not all(type(n) is int for n in (end,w,thin,burn)) or w<1 or burn<0
                    or not 1<=thin<=end-burn):
                raise ValueError('Invalid chain dimensions or thinning')
            count = ((end-burn)//thin)*w
            settings += f"    /    {w} caminantes    /    {end} pasos    /    intervalo {thin}"
            if 'acceptance' in doc:
                settings += f"    /    aceptación {doc['acceptance']:.1%}" 
            ref = doc['artifacts']['chain.h5']
        elif source=='dynesty':
            import pandas as pd
            settings += f"    /    {sampler.get('n_live','?')} puntos vivos" 
            ref = doc['artifacts']['samples.csv']
            burn = 0
            steps,traces = np.empty(0),None
            count = 0
            rng = np.random.default_rng(42)
            keys = np.empty(0)
            points = np.empty((0,dims))
            with (folder/'samples.csv').open('rb') as f:
                verify(f,ref)
                for frame in pd.read_csv(f,chunksize=4096,float_precision='round_trip'):
                    if list(frame.columns)!=names:
                        raise ValueError('Parámetros incompatibles.')
                    x = frame.to_numpy(dtype=float)
                    if not np.isfinite(x).all():
                        raise ValueError('Muestras no finitas.')
                    count += len(x)
                    points = np.concatenate((points,x))
                    keys = np.concatenate((keys,rng.random(len(x))))
                    if len(keys)>LIMIT:
                        keep = np.argpartition(keys,LIMIT-1)[:LIMIT]
                        keys,points = keys[keep],points[keep]
        else:
            raise ValueError('Método no reconocido.')
    if source!='dynesty' and end-burn<50:
        notes.insert(0,f'Cadena corta · {end-burn} pasos tras el descarte. Uso exploratorio.')
    if count<=0:
        raise ValueError('No quedan muestras tras el descarte.')
    if source!='dynesty':
        import h5py
        rng = np.random.default_rng(42)
        picks = np.sort(rng.choice(count,LIMIT,replace=False)) if count>LIMIT else np.arange(count)
        points = np.empty((len(picks),dims))
        with (folder/'chain.h5').open('rb') as stream:
            if source=='emcee':
                verify(stream,ref)
            with h5py.File(stream,'r') as f:
                if source=='emcee':
                    chain = f['mcmc/chain']
                    if chain.shape!=(end,w,dims):
                        raise ValueError('Tamaño de cadena inesperado.')
                    stride = max(1,(end+999)//1000)
                    steps = np.arange(1,end+1,stride)
                    traces = chain[::stride,:8,:]
                    for i in range(0,(end-burn)//thin,256):
                        j = min(i+256,(end-burn)//thin)
                        a,b = np.searchsorted(picks,[i*w,j*w])
                        if a<b:
                            chunk = chain[burn+(i+1)*thin-1:burn+j*thin:thin]
                            points[a:b] = chunk.reshape(-1,dims)[picks[a:b]-i*w]
                else:
                    if f.attrs['fingerprint']!=ref or f.attrs['committed']!=end:
                        raise ValueError('La cadena ha cambiado.')
                    w = job['walkers']
                    for i in range(0,end,job['block']):
                        j = min(i+job['block'],end)
                        a,b = np.searchsorted(picks,[(i-burn)*w,(j-burn)*w])
                        if a<b:
                            segment = f[str(j)]['x'][:]
                            points[a:b] = segment.reshape(-1,dims)[picks[a:b]-(i-burn)*w]
        if not np.isfinite(traces).all():
            raise ValueError('Traza no finita.')
    if not np.isfinite(points).all():
        raise ValueError('Muestras no finitas.')
    if count<=LIMIT and not np.allclose(np.percentile(points,[16,50,84],axis=0),q,rtol=1e-10,atol=0):
        raise ValueError('Los percentiles no coinciden con la cadena.')
    if count>LIMIT:
        notes.append('Gráficos y correlaciones sobre una submuestra. Percentiles del registro completo.')
    return Posterior(folder,entry.mode,entry.model,entry.method,names,points,q,count,steps,traces,
                     burn,notes,diagnostics,ref,datasets,settings)


def correlations(points):
    values = points-points.mean(axis=0)
    norm = np.linalg.norm(values,axis=0)
    valid = (norm>0) & (np.ptp(points,axis=0)>0)
    scaled = np.divide(values,norm,out=np.zeros_like(values),where=valid)
    return np.where(np.outer(valid,valid),np.clip(scaled.T@scaled,-1,1),np.nan)
