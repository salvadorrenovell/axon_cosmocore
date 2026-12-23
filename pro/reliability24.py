"""Bounded reliability checks for AXON 2.7 dev. No chain submission or resume."""
import os
for k in ('MKL_NUM_THREADS','OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','CLIPY_NOJAX'):
    os.environ[k]='1'
import hashlib, json, math, sys, tempfile, time, platform, shutil
from pathlib import Path
import numpy as np
import pandas as pd
import camb, h5py, emcee, dynesty, scipy
from scipy.optimize import least_squares
from scipy.special import ndtr
from axon.config import AxonConfig, SamplerConfig
from axon.data.observations import Block
from axon.core.dual import solve, compare
from axon.pipeline.runner import AxonRunner

ROOT=Path(__file__).resolve().parent
LIMITS=dict(H0_abs=.10,Om_abs=.001,chi2=.05,gaussian_mean_sd=.20,
            gaussian_sd_ratio_error=.15,logZ_abs=.5,reference_abs=1e-5,
            replay_abs=1e-7,algebra_abs=1e-9)
SEEDS=[2401,2402,2403]
def sha(p):
    with open(p,'rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()
def require(ok,reason):
    if not ok:
        raise ValueError(reason)
def rejects(fn):
    try:
        fn()
    except (ValueError,np.linalg.LinAlgError) as err:
        return type(err).__name__
    raise ValueError('Negative control was accepted')

def physical(h,m):
    cfg=AxonConfig(datasets=['bao'],cross_check=False)
    z=np.array([.03,.15,.38,.7,1.,1.5,2.33])
    values=dict(H0=h,Om=m)
    cross=compare(cfg,values)
    provider=solve(cfg,values,z,engine='class')
    bg=provider.get_background(z)
    truth=np.cbrt(z*(1+z)**2*bg['DA']**2*299792.458/bg['H'])
    s=.01*truth
    cov=np.outer(s,s)*(.3**np.abs(np.subtract.outer(np.arange(len(z)),np.arange(len(z)))))
    block=Block('bao',pd.DataFrame(dict(z=z,value=truth,sigma=s,observable='DV_Mpc')),cov)
    runner=AxonRunner(cfg,{'bao':block})
    runner.load_data()
    def f(x):
        b=solve(cfg,dict(zip(runner.names,x)),z,engine='camb')
        return block.residuals(b)
    fit=least_squares(f,[69.,.30],bounds=runner.bounds.T,diff_step=1e-4,max_nfev=12)
    chi=-2*runner.evaluate(fit.x)
    err=abs(fit.x-[h,m])
    passed=bool(not cross['flags'] and fit.success and err[0]<=LIMITS['H0_abs']
                and err[1]<=LIMITS['Om_abs'] and 0<=chi<=LIMITS['chi2'])
    return dict(passed=passed,truth=[h,m],estimate=fit.x.tolist(),abs_error=err.tolist(),
                chi2=chi,nfev=fit.nfev,cross=cross)

def algebra():
    z=np.array([.08,.38,.95,1.3])
    b=solve(AxonConfig(),dict(H0=67.4,Om=.315),z)
    g=b.get_background(z)
    dm=(1+z)*g['DA']
    dh=299792.458/g['H']
    rd=b.get_rs_drag()
    dv=(z*dh*dm**2)**(1/3)
    values=np.array([dv[0]/rd,dm[1]/rd,dh[2]/rd,dv[3]])
    residual=np.array([.04,-.05,.11,-.18])
    cov=np.array([[.03,.01,0,0],[.01,.04,.01,0],[0,.01,.04,0],[0,0,0,.15]])
    f=pd.DataFrame(dict(z=z,value=values+residual,sigma=np.sqrt(cov.diagonal()),
                        observable=['DV/rd','DM/rd','DH/rd','DV_Mpc']))
    expected=residual@np.linalg.solve(cov,residual)
    errors={}
    for idx in [np.arange(4),np.array([3,1,0,2])]:
        v=-2*Block('bao',f.iloc[idx],cov[np.ix_(idx,idx)]).loglike(b)
        errors['bao_'+''.join(map(str,idx))]=abs(v-expected)
    u=np.ones(4)
    offset=u@np.linalg.solve(cov,residual)/(u@np.linalg.solve(cov,u))
    t=residual-offset
    for shift in [0.,-19.3,5.]:
        sn=pd.DataFrame(dict(z=z,mb=5*np.log10(dm*(1+z))+25+residual+shift,dmb=f.sigma))
        errors['sn_'+str(shift)]=abs(-2*Block('snia',sn,cov).loglike(b)-t@np.linalg.solve(cov,t))
    invalid=dict(zero_sigma=lambda:Block('bao',f.assign(sigma=0)),
        nan=lambda:Block('bao',f.assign(value=np.nan)),
        unknown_unit=lambda:Block('bao',f.assign(observable='H')),
        asymmetric=lambda:Block('bao',f,np.triu(cov)),
        indefinite=lambda:Block('bao',f,-cov),
        duplicate=lambda:AxonRunner(AxonConfig(datasets=['bao','bao'])))
    return dict(passed=bool(max(errors.values())<=LIMITS['algebra_abs']),
                errors=errors,rejected={k:rejects(v) for k,v in invalid.items()})

def sampler(method,seed):
    # Only the target is synthetic. Use AXON's sampler setup, bounds, files and summaries.
    mu=np.array([68.,.32])
    sd=np.array([3.,.03])
    class Gaussian(AxonRunner):
        def evaluate(self,theta):
            if np.any(theta<self.bounds[:,0]) or np.any(theta>self.bounds[:,1]):
                return -np.inf
            return -.5*np.sum(((theta-mu)/sd)**2)
    block=Block('bao',pd.DataFrame(dict(z=[.2],observable=['DM/rd'],value=[1.],sigma=[1.])))
    with tempfile.TemporaryDirectory() as tmp:
        cfg=AxonConfig(datasets=['bao'],sampler_type=method,random_seed=seed,output_dir=tmp,
            cross_check=False,sampler=SamplerConfig(n_walkers=24,n_steps=700,n_burn=200,
                n_live=250,dlogz_target=.1,dynesty_method='unif'))
        r=Gaussian(cfg,{'bao':block})
        result=r.run()
        samples,names=result[:2]
        saved=np.loadtxt(r.path/'samples.csv',delimiter=',',skiprows=1)
        require(names==['H0','Om'] and np.array_equal(samples,saved),'sample export mismatch')
        meta=json.loads((r.path/'run.json').read_text('utf8'))
        require(meta['status']=='complete' and all(sha(r.path/k)==v for k,v in meta['artifacts'].items()),'artifact mismatch')
        lo,hi=r.bounds.T
        logZ=float(np.log(np.sqrt(2*np.pi)*sd*(ndtr((hi-mu)/sd)-ndtr((lo-mu)/sd))/(hi-lo)).sum())
        bias=(samples.mean(0)-mu)/sd
        scale=samples.std(0)/sd
        dz=abs(float(result[2])-logZ) if method=='dynesty' else None
        ok=max(abs(bias))<=LIMITS['gaussian_mean_sd'] and max(abs(scale-1))<=LIMITS['gaussian_sd_ratio_error']
        return dict(passed=bool(ok and (dz is None or dz<=LIMITS['logZ_abs'])),seed=seed,
                    method=method,draws=len(samples),mean_bias_sd=bias.tolist(),sd_ratio=scale.tolist(),
                    expected_logZ=logZ,logZ=meta.get('lnZ'),abs_logZ_error=dz,
                    diagnostics=meta['diagnostics'],warnings=meta['warnings'])

def planck(folder):
    from planck20 import components,SEEDS as ensembles
    from audit_planck20 import audit
    from axon.pipeline.parallel import load_inputs
    from axon.pipeline.joint import prepare,verify_prefix
    from axon.gui.precision_jobs import inspect_run
    report=audit(folder)
    path=folder/str(ensembles[0])
    runs=sorted((inspect_run(f.parent)[1],f) for f in path.glob('part-*/precision-*/chain.h5'))
    end,last=runs[-1]
    require(end>=1516,'Expected the paused data')
    checks,paths=components(ROOT/'.local-data')
    spec=(tuple(map(str,paths)),str(checks),str(path/'design.json'),'LCDM','clipy')
    target,identity,key,_=prepare(*load_inputs(spec))
    errors=[abs(c['obtained']-c['expected']) for c in identity['checks']]
    with h5py.File(last,'r') as src:
        require(src.attrs['fingerprint']==key,'input mismatch')
        for n,old in runs[:-1]:
            with h5py.File(old,'r') as prev:
                require(all(src[str(i)].attrs['sha256']==prev[str(i)].attrs['sha256']
                    for i in range(4,n+1,4)),'resume prefix mismatch')
        x=np.concatenate([src[str(i)]['x'][:] for i in range(4,end+1,4)])
        lp=np.concatenate([src[str(i)]['lp'][:] for i in range(4,end+1,4)])
    require(np.isfinite(x).all() and np.isfinite(lp).all(),'nonfinite chain')
    replay={}
    for step,walker in [(4,0),(1000,3),(1256,7),(1512,12),(1516,15)]:
        replay[f'{step}/{walker}']=abs(float(target(x[step-1,walker])-lp[step-1,walker]))
    with tempfile.TemporaryDirectory() as tmp:
        tmpfile=Path(tmp)/'copy.h5'
        shutil.copyfile(last,tmpfile)
        with h5py.File(tmpfile,'r+') as copy:
            copy['4']['lp'][0,0]+=1.
            negative=rejects(lambda:verify_prefix(copy,4,4,16,7))
    tail=x[1000:]
    a,b=np.array_split(tail,2)
    drift=abs(a.mean((0,1))-b.mean((0,1)))/tail.std((0,1))
    moves=(np.diff(x[999:],axis=0)!=0).any(axis=2).mean(axis=0)
    return dict(passed=bool(len(errors)==3 and max(errors)<=LIMITS['reference_abs'] and
        max(replay.values())<=LIMITS['replay_abs'] and np.isfinite(list(replay.values())).all()),
        steps=[r['committed'] for r in report['replicas']],reference_errors=errors,
        replay_abs=replay,rejected_corruption=negative,previous_ends=[n for n,_ in runs[:-1]],
        trace_sha256=report['replicas'][0]['trace_sha256'],parameters=report['parameters'],
        post_burn_half_shift_sd=drift.tolist(),move_fraction_range=[min(moves),max(moves)],
        convergence='not assessed: incomplete ensembles')

def main():
    out=Path(sys.argv[1])
    if out.exists():
        raise FileExistsError(out)
    folder=Path(sys.argv[2]) if len(sys.argv)>2 else ROOT.parent/'work'/'planck20'
    report=dict(protocol_sha256=sha(__file__),limits=LIMITS,python=platform.python_version(),
        versions={m.__name__:m.__version__ for m in [np,scipy,pd,emcee,dynesty,camb,h5py]},
        sources={s:sha(ROOT/s) for s in ['axon/pipeline/runner.py','axon/core/dual.py',
        'axon/data/observations.py','axon/pipeline/joint.py','axon/pipeline/precision.py']},
        results={})
    tasks=[('algebra',algebra,()),('low',physical,(63.,.26)),('high',physical,(74.,.36)),
           ('planck',planck,(folder,))]
    tasks.extend((f'{m}_{s}',sampler,(m,s)) for m in ['emcee','dynesty'] for s in SEEDS)
    for name,fn,args in tasks:
        start=time.perf_counter()
        try:
            row=fn(*args)
        except Exception as exc:
            import traceback
            traceback.print_exc()
            row=dict(passed=False,error=type(exc).__name__+': '+str(exc))
        row['seconds']=round(time.perf_counter()-start,3)
        report['results'][name]=row
        print(name,row['passed'],row['seconds'],flush=True)
        report['complete']=len(report['results'])==len(tasks)
        out.write_text(json.dumps(report,indent=2,allow_nan=False,ensure_ascii=False),encoding='utf8')
    return int(not all(r['passed'] for r in report['results'].values()))

if __name__=='__main__':
    sys.exit(main())
