"""Descriptive AIC proxy based on the best *sampled* likelihood in compatible runs."""
import json
import h5py
import numpy as np


def models(groups):
    buckets={}
    for entries in groups.values():
        for row,path,m in entries:
            c=m['config']
            identity=[m['version'],m['inputs'],m['convention'],c['physics'],c['datasets']]
            target=json.dumps(identity,sort_keys=True)
            model=json.dumps([c['model'],c['lab_nodes'],m['parameters'],m['bounds'],
                {k:c[k] for k in ('mnu','Neff','ns','Obh2','As') if k not in m['parameters']}],sort_keys=True)
            k=len(m['parameters'])+int('snia' in c['datasets'])
            if c['sampler_type']=='emcee':
                with h5py.File(path/'chain.h5','r') as f:
                    lp=f['mcmc/log_prob'][c['sampler']['n_burn']:]
            else:
                with np.load(path/'nested.npz',allow_pickle=False) as f:
                    lp=f['logl']
            best=float(np.max(lp))
            if not np.isfinite(best):
                continue
            label=c['lab_title'] if c['model']=='Lab' else c['model']
            table=buckets.setdefault(target,{})
            score=2*k-2*best
            if model not in table or table[model]['AIC_sample']>score:
                table[model]=dict(model=label,id=row['id'],k=k,chi2_sample=-2*best,
                                  AIC_sample=score,warnings=m['warnings'])
    results=[]
    for table in buckets.values():
        if len(table)<2:
            continue
        rows=sorted(table.values(),key=lambda d:d['AIC_sample'])
        for d in rows:
            d['delta']=d['AIC_sample']-rows[0]['AIC_sample']
        results.append(rows)
    return results
