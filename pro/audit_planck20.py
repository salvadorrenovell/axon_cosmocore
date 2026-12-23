"""Validate AXON Precision snapshots before resuming or reporting convergence."""
import os,sys,json,hashlib
from pathlib import Path
import numpy as np
import h5py
from planck20 import SEEDS,job
from axon.gui.precision_jobs import inspect_run
from axon.stats.run_review import review

def audit(root):
    root=Path(root)
    records=[]
    identities=set()
    snapshots=set()
    nodes=set()
    folders=[]
    for seed in SEEDS:
        candidates=[]
        for path in (root/str(seed)).glob('part-*/precision-*/chain.h5'):
            m,end,*_=inspect_run(path.parent)
            if m['identity']['job']!=job(seed):
                raise ValueError('Unexpected design or seed')
            candidates.append((end,path,m))
        if not candidates:
            raise ValueError(f'No committed block for {seed}')
        end,path,m=max(candidates,key=lambda x:x[0])
        folders.append(path.parent)
        identity=json.loads(json.dumps(m['identity']))
        design=identity['job']
        design.pop('seed')
        identities.add(json.dumps(identity,sort_keys=True))
        if len(identities)!=1:
            raise ValueError('Nonmatching scientific inputs')
        checks=identity['checks']
        errors=[abs(c['obtained']-c['expected']) for c in checks]
        if len(checks)!=3 or not np.isfinite(errors).all() or max(errors)>1.e-5:
            raise ValueError('Planck controls failed')
        trace=hashlib.sha256()
        with h5py.File(path,'r') as src:
            for k in sorted(src,key=int):
                if int(k)>end:continue
                x,lp=src[k]['x'][:],src[k]['lp'][:]
                if not np.isfinite(x).all() or not np.isfinite(lp).all():
                    raise ValueError('Non-finite samples')
                trace.update(x.tobytes())
        if trace.hexdigest() in snapshots:
            raise ValueError('Repeated trajectory')
        snapshots.add(trace.hexdigest())
        if end==design['steps'] and m['status']!='complete':
            raise ValueError('Missing terminal record')
        active=m['execution'].get('active',[])
        nodes.update(h for h,pid in active)
        timing=path.parents[1]/'result.json'
        elapsed=json.loads(timing.read_bytes())['seconds'] if timing.exists() else None
        records.append(dict(seed=seed,committed=end,retained=max(0,end-design['burn']),
                            state=m['status'],workers=len(active),mode=m['execution']['mode'],
                            latest_segment_seconds=elapsed,trace_sha256=trace.hexdigest(),
                            fingerprint=m['fingerprint'],initial_loglike=m['initial']['loglike']))
    done=all(r['state']=='complete' for r in records)
    metrics=review(folders) if done else None
    outcome='incomplete'
    if done:
        outcome='within_limits' if all(m['within_limits'] for m in metrics['parameters'].values()) else 'outside_limits'
    return dict(model=identity['model'],parameters=identity['parameters'],design_without_seed=design,
                checks=checks,absolute_errors=errors,observed_hosts=len(nodes),versions={
                    k:identity[k] for k in ('camb','emcee','numpy')},
                data=identity['data'],replicas=records,outcome=outcome,diagnostics=metrics)

if __name__=='__main__':
    print(json.dumps(audit(sys.argv[1]),allow_nan=False,indent=2))
