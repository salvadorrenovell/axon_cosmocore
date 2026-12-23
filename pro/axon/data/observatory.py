# SPDX-License-Identifier: GPL-3.0-only
"""Offline observation pairs. Validate the original bytes before use."""
from pathlib import Path
import hashlib,json,os,tempfile

def manifest(root):
    return json.loads((root/'sources.json').read_text('utf8'))

def store():
    return Path.home()/'AXON'/'observations'

def verify(raw,name,meta):
    if hashlib.sha1(f'blob {len(raw)}\0'.encode()+raw).hexdigest()!=meta['sha']:
        raise ValueError(f'Invalid source file: {name}')
    return raw

def read(root,name):
    meta=manifest(root)[name]
    local=store()/meta['sha']/Path(name).name
    path=local if local.is_file() else root/name
    return verify(path.read_bytes(),name,meta)

def groups(root):
    names=manifest(root)
    return {key:[n for n in names if group(n)==key] for key in ('snia','bao','plus')}

def group(name):
    if name.startswith('pantheon_plus/'):
        return 'plus'
    return 'bao' if name.startswith('desi_') else 'snia'

def install(root,folder):
    """Accept nested source layout or a flat directory. Reject partial pairs."""
    records=manifest(root)
    pending={}
    selected=[]
    for group_id,names in groups(root).items():
        paths=[folder/name if (folder/name).is_file() else folder/Path(name).name for name in names]
        if not any(path.is_file() for path in paths):
            continue
        selected.append(group_id)
        for name,path in zip(names,paths):
            if not path.is_file():
                raise FileNotFoundError(Path(name).name)
            with path.open('rb') as f:
                raw=f.read(40*1024*1024+1)
            pending[name]=verify(raw,name,records[name])
    if not pending:
        raise FileNotFoundError(' / '.join(Path(n).name for n in records))
    for name,raw in pending.items():
        dest=store()/records[name]['sha']/Path(name).name
        dest.parent.mkdir(parents=True,exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=dest.parent,delete=False) as f:
            tmp=Path(f.name)
        try:
            tmp.write_bytes(raw)
            os.replace(tmp,dest)
        finally:
            tmp.unlink(missing_ok=True)
    return selected
