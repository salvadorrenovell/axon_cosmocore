"""Lightweight metadata index. Never follows data paths inside run manifests."""
from dataclasses import dataclass
import hashlib
import json
import math
from axon.run_integrity import verify_manifest
from pathlib import Path


@dataclass
class Entry:
    folder: Path
    modified: float
    mode: str
    model: str
    state: str
    data: str
    signature: str
    intervals: dict
    warnings: list
    method: str


def load_entry(path):
    return load_record(path)[0]


def load_record(path):
    stat = path.stat()
    if stat.st_size > 4*1024*1024:
        raise ValueError('Metadatos mayores de 4 MiB')
    doc = json.loads(path.read_bytes())
    verify_manifest(doc)
    state = doc['status']
    if state not in ('running','complete','failed','cancelled','interrupted','paused','pending'):
        raise ValueError('Estado incorrecto')
    if 'identity' in doc:
        identity = doc['identity']
        raw = json.dumps(identity,sort_keys=True,allow_nan=False).encode()
        if hashlib.sha256(raw).hexdigest()!=doc['fingerprint']:
            raise ValueError('Identidad alterada')
        model = identity['model']
        job = identity['job']
        names = list(job['bounds'])
        if identity.get('parameters',names) != names:
            raise ValueError('Orden de parámetros incompatible con la cadena')
        mode = 'Precision'
        data = 'Planck + ' + ' + '.join(str(v) for v in job['datasets'].values())
        signature = [mode,identity['data'],identity['checks'],job['datasets']]
        q = doc.get('quantiles')
        warnings = ['Convergencia sin evaluar']
        if names==['H0']:
            warnings.insert(0,'Solo H₀ libre')
        method = 'emcee · '+doc.get('execution',{}).get('mode','—')
    else:
        cfg = doc['config']
        model = cfg['model']
        if model=='Lab':
            model = cfg.get('lab_title') or model
        names = doc['parameters']
        mode = 'Lite'
        data = ' + '.join({'snia':'SN Ia','bao':'BAO','cmb':'CMB','growth':'Crecimiento'}.get(k,k)
                         for k in cfg['datasets'])
        signature = [mode,doc['inputs'],cfg.get('sn_sample') if 'snia' in cfg['datasets'] else None]
        q = doc.get('quantiles_16_50_84')
        warnings = doc.get('warnings',['Sin diagnóstico guardado'])
        method = ('dynesty' if cfg['sampler_type']=='nested' else cfg['sampler_type'])+' · '+cfg['physics']['theory_engine'].upper()
    if not isinstance(model,str) or not isinstance(warnings,list) or not all(isinstance(s,str) for s in warnings):
        raise ValueError('Metadatos incorrectos')
    if state=='running':
        warnings = ['Estado pendiente de comprobar en la carpeta de origen']
    if state in ('failed','cancelled','interrupted'):
        warnings = [str(doc.get('error') or state)]
    intervals = {}
    if state=='complete':
        if (not isinstance(names,list) or not names or not all(isinstance(k,str) for k in names)
                or len(set(names))!=len(names) or len(q)!=3 or any(len(row)!=len(names) for row in q)):
            raise ValueError('Formato de percentiles incorrecto')
        for k,values in zip(names,zip(*q)):
            if not all(type(v) in (int,float) and math.isfinite(v) for v in values) or not values[0]<=values[1]<=values[2]:
                raise ValueError('Percentiles no válidos')
            intervals[k] = values
    entry = Entry(path.parent,stat.st_mtime,mode,model,state,data,
                 json.dumps(signature,sort_keys=True),intervals,warnings,method)
    return entry,doc


def scan(root,stop=lambda:False):
    rows,errors = [],[]
    for pattern in ('run.json','*/run.json','*/*/run.json','*/*/*/run.json'):
        for path in root.glob(pattern):
            if stop():
                return [],[]
            try:
                rows.append(load_entry(path))
            except (OSError,ValueError,TypeError,KeyError,AttributeError,OverflowError,RecursionError) as exc:
                errors.append(f'{path.parent.name} · {exc}')
    return sorted(rows,key=lambda r:r.modified,reverse=True),errors


def common(entries):
    if not entries:
        return []
    return [k for k in entries[0].intervals if all(k in e.intervals for e in entries)]
