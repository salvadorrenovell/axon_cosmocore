"""Precision desktop adapter. All sampling stays in the existing CLI."""
import hashlib
import json
import sys
import tempfile
from pathlib import Path
from importlib.util import find_spec

import h5py
import numpy as np
from axon.pipeline.joint import validate_design, verify_prefix, block_digest

ROOT = Path(__file__).resolve().parents[2]
MODELS = {'LCDM':{}, 'wCDM':{'w0':-1.}, 'oLCDM':{'Ok':0.}, 'CPL':{'w0':-1.,'wa':0.}}
RANGES = {'w0':[-2.5,-.3], 'wa':[-4,3], 'Ok':[-.1,.1]}


def read(path):
    return path.read_text(encoding='utf-8-sig')


def design(model, joint, settings):
    file = 'joint_example.json' if joint else 'joint_mpi_smoke.json'
    job = json.loads(read(ROOT/file))
    for section in ('bounds','params'):
        job[section].pop('w0',None)
    job['params'].update(MODELS[model])
    if joint:
        job['bounds'].update({k:RANGES[k] for k in MODELS[model]})
        job['gaussian']['A_planck'] = [1.,.0025]
    job.update(settings)
    validate_design(job)
    return job


def components(root):
    if not find_spec('clipy'):
        raise ValueError('Falta clipy-like en el entorno de Python.')
    config = root/'science.json'
    if not config.is_file():
        raise ValueError('Selecciona la carpeta que contiene science.json y controls.')
    sources = json.loads(read(config))['inputs']
    paths = [(root/sources[k]['path']).resolve() for k in ('lite','commander','simall')]
    checks = root/'controls/checks.json'
    for p in [*paths, checks]:
        if not p.exists():
            raise FileNotFoundError(p)
    references = json.loads(read(checks))
    if len(references)!=3:
        raise ValueError('Se requieren tres controles de Planck.')
    for item in references:
        if not (checks.parent/item['vector']).is_file():
            raise FileNotFoundError(item['vector'])
    return checks, paths


def launch_spec(data, output, job, model, workers, resume=None):
    checks, paths = components(data)
    validate_design(job)
    output.mkdir(parents=True,exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix='job-',dir=output))
    config = folder/'design.json'
    config.write_text(json.dumps(job,indent=2,allow_nan=False),encoding='utf8')
    args = ['-u',str(ROOT/'axon_cli.py'),'--precision','full','--model',model,
            '--planck-backend','clipy','--checks',str(checks),'--joint',str(config),
            '--out',str(folder),'--stop-file',str(folder/'pause')]
    for path in paths:
        args += ['--clik-file',str(path)]
    if workers:
        args += ['--workers',str(workers)]
    if resume:
        args += ['--resume',str(resume)]
    return folder, sys.executable, args


def inspect_run(folder):
    meta = json.loads(read(folder/'run.json'))
    canonical = json.dumps(meta['identity'],sort_keys=True,allow_nan=False).encode()
    if hashlib.sha256(canonical).hexdigest()!=meta['fingerprint']:
        raise ValueError('Los metadatos de la cadena han cambiado.')
    job = meta['identity']['job']
    names, _, _, _ = validate_design(job)
    if meta['identity'].get('parameters',names) != names:
        raise ValueError('Orden de parámetros incompatible con la cadena')
    path = folder/'chain.h5'
    with h5py.File(path,'r') as f:
        end = int(f.attrs['committed'])
        if f.attrs['fingerprint']!=meta['fingerprint'] or not 0<end<=job['steps']:
            raise ValueError('Estado de cadena incompatible.')
        block = job['block']
        w,d = job['walkers'],len(names)
        verify_prefix(f,end,block,w,d)
        if end%block:
            g = f[str(end)]
            if (end!=job['steps'] or g['x'].shape!=(end%block,w,d) or
                    g['lp'].shape!=(end%block,w) or g['keys'].shape!=(624,) or
                    g.attrs['sha256']!=block_digest(g)):
                raise ValueError('Bloque final incompatible.')
        if meta['status']=='complete' and end!=job['steps']:
            raise ValueError('Faltan bloques.')
        # Read up to eight walker traces per parameter for the overview, bounded in size.
        stride = max(1,(end+999)//1000)
        trace = []
        for i in range(0,end,block):
            offset = (-i)%stride
            if i+offset<min(i+block,end):
                trace.append(f[str(min(i+block,end))]['x'][offset::stride,:8,:])
        samples = np.concatenate(trace)
    quantiles = None
    if meta['status']=='complete':
        quantiles = np.array(meta['quantiles'],float)
        if quantiles.shape!=(3,d) or not np.isfinite(quantiles).all():
            raise ValueError('Cuantiles inválidos.')
    return meta, end, samples, stride, quantiles
