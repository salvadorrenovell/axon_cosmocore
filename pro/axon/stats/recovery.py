"""Two-dimensional LCDM calibration on DESI DR1, with exact covariance."""
import numpy as np
from scipy.interpolate import RectBivariateSpline
from scipy.special import softmax
from scipy.stats import wasserstein_distance
from axon.config import AxonConfig
from axon.core.dual import solve
from axon.data.observations import load


def prediction(data,h,om,engine):
    b=solve(AxonConfig(),dict(H0=h,Om=om),data.z,engine=engine)
    bg=b.get_background(data.z)
    dm=(1+data.z)*bg['DA']
    dh=299792.458/bg['H']
    rd=b.get_rs_drag()
    v={'DM/rd':dm/rd,'DH/rd':dh/rd,'DV/rd':np.cbrt(dm*dm*data.z*dh)/rd}
    return np.array([v[k][i] for i,k in enumerate(data.obs)])


def calibrate(seed=2026,count=200,progress=print):
    data=load('bao')
    truth=[67.4,.315]
    mean=prediction(data,*truth,'camb')
    rng=np.random.default_rng(seed)
    simulated=mean+rng.normal(size=(count,len(mean)))@data.L.T
    observations=np.vstack([data.y,mean,simulated])
    result=dict(mesh=401,seed=seed,count=count,truth=truth,prior=[[50,90],[.1,.5]],engines={})
    axes=[np.linspace(a,b,401) for a,b in result['prior']]
    raw=[a[::20] for a in axes]
    probes=np.random.default_rng(92).uniform([55,.15],[85,.45],(12,2))
    marginals={}
    for engine in ('camb','class'):
        rows=[]
        for i,h in enumerate(raw[0]):
            progress(f'{engine} {i+1}/{len(raw[0])}')
            rows.append([prediction(data,h,om,engine) for om in raw[1]])
        cube=np.array(rows)
        controls=np.array([prediction(data,*x,engine) for x in probes])
        fields=[RectBivariateSpline(*raw,v) for v in cube.transpose(2,0,1)]
        errors=np.column_stack([f.ev(*probes.T) for f in fields])-controls
        max_error=float(np.linalg.norm(np.linalg.solve(data.L,errors.T),axis=0).max())
        if max_error>.05:
            raise ValueError(f'Interpolación insuficiente {engine} {max_error}')
        model=np.column_stack([f(*axes).ravel() for f in fields])
        x=np.linalg.solve(data.L,(model-mean).T).T
        y=np.linalg.solve(data.L,(observations-mean).T).T
        area=np.ones(401)
        area[[0,-1]]=.5
        logbase=np.log(np.outer(area,area).ravel())-.5*(x*x).sum(1)
        pieces=[[],[]]
        for offset in range(0,len(y),12):
            w=softmax(y[offset:offset+12]@x.T+logbase,axis=1).reshape(-1,401,401)
            for j in range(2):
                pieces[j].append(w.sum(axis=2-j))
        d=dict(max_interpolation_norm=max_error,parameters={})
        result['engines'][engine]=d
        marginals[engine]=[]
        for j,key in enumerate(['H0','Om']):
            axis=axes[j]
            mass=np.vstack(pieces[j])
            marginals[engine].append(mass[0])
            qs=np.array([np.interp([.025,.16,.5,.84,.975],p.cumsum()-.5*p,axis) for p in mass])
            if not np.isfinite(qs).all():
                raise ValueError('Non-finite posterior')
            low,l,m,u,high=qs[2:].T
            t=truth[j]
            d['parameters'][key]=dict(observed=qs[0].tolist(),noiseless=qs[1].tolist(),
                bias=float(np.mean(m-t)),rmse=float(np.sqrt(np.mean((m-t)**2))),
                bias_mcse=float(m.std(ddof=1)/np.sqrt(count)),
                coverage68=float(np.mean((l<=t)&(t<=u))),coverage95=float(np.mean((low<=t)&(t<=high))),
                max_outer_mass=float((mass[:,:2]+mass[:,-2:]).sum(axis=1).max()))
        del w,mass
    result['observed_W1']={k:float(wasserstein_distance(a,a,marginals['camb'][i],marginals['class'][i]))
                           for i,(k,a) in enumerate(zip(['H0','Om'],axes))}
    return result
