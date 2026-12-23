"""One inference path for both desktop clients and batch runs."""
from dataclasses import asdict
from pathlib import Path
from axon.run_integrity import save_manifest
import hashlib
import tempfile
import platform
import threading
import time
from axon.core.lab import free_bounds
from .lite_pool import OrderedPool
import numpy as np
import camb
from axon.core.dual import solve,compare
from axon.data.probes import select
from axon.stats.quality import diagnose

BOUNDS = dict(H0=(50.,90.), Om=(.1,.5), w0=(-2.,0.), wa=(-2.,2.), Ok=(-.15,.15),Obh2=(.019,.025),lnAs=(2.4,3.7))
MODELS = {'LCDM':(), 'oLCDM':('Ok',), 'wCDM':('w0',), 'CPL':('w0','wa'), 'w0waCDM':('w0','wa'),'Lab':()}
CAMB_LOCK = threading.RLock()


def background(cfg, values,z=()):
    return solve(cfg,values,z)


def names_for(c):
    names=['H0','Om',*MODELS[c.model]]
    if c.model=='Lab':
        names.extend(free_bounds(c.lab_nodes))
    if 'cmb' in c.datasets:
        names.append('Obh2')
    if 'growth' in c.datasets:
        names.append('lnAs')
    return names

def retained_samples(sampler, settings):
    """Match emcee's discard + thin - 1 convention, with a single HDF5 read."""
    chain = sampler.get_chain(discard=settings.n_burn)
    thin = settings.n_thin
    return chain, chain[thin-1::thin].reshape(-1, chain.shape[-1])


class AxonRunner:
    def __init__(self, config, blocks=None):
        self.cfg = c = config
        if c.model not in MODELS or c.physics.theory_engine not in ('camb','class') or c.free_rd or c.use_gaussian_priors:
            raise ValueError('Unsupported inference configuration')
        if not c.datasets or len(set(c.datasets))!=len(c.datasets) or not set(c.datasets)<={'bao','snia','cmb','growth'}:
            raise ValueError('Selecciona al menos una muestra')
        if c.model=='Lab' and (c.cross_check or c.physics.theory_engine!='camb'):
            raise ValueError('Lab usa CAMB. El contraste con CLASS no está disponible.')
        if not 1<=c.sampler.n_threads<=8:
            raise ValueError('Procesos fuera del intervalo 1–8')
        if c.sampler.use_mpi:
            raise ValueError('Lite does not use MPI. Use the Precision MPI runner.')
        if c.sampler_type == 'dynesty' and c.sampler.n_threads != 1:
            raise ValueError('Lite dynesty uses a single process')
        self.names = names_for(c)
        self.grow='growth' in c.datasets
        self.derived={}
        self.z=np.array([])
        bounds=BOUNDS.copy()
        if c.model=='Lab':
            bounds.update(free_bounds(c.lab_nodes))
        self.bounds = np.array([bounds[n] for n in self.names])
        self.blocks = blocks
        self.stop = threading.Event()
        self.path = None

    def load_data(self):
        self.likelihoods = [self.blocks[k] if self.blocks is not None else select(self.cfg,k)
                            for k in self.cfg.datasets]
        self.z=np.unique(np.concatenate([getattr(b,'z',np.empty(0)) for b in self.likelihoods]))
        if [b.kind for b in self.likelihoods]!=list(self.cfg.datasets):
            raise ValueError('Data mismatch')

    def transform(self,u):
        lo,hi = self.bounds.T
        x = lo+u*(hi-lo)
        if 'wa' in self.names:
            # Uniform density over w0 + wa < 0 inside the rectangular bounds.
            x[2] = 2-np.sqrt(16-12*u[2])
            x[3] = -2+(2-x[2])*u[3]
        return x

    def evaluate(self,theta):
        if self.stop.is_set():
            raise InterruptedError('Cancelled')
        if not np.isfinite(theta).all() or np.any(theta<self.bounds[:,0]) or np.any(theta>self.bounds[:,1]):
            return -np.inf
        p = dict(zip(self.names,theta,strict=True))
        if p.get('w0',-1)+p.get('wa',0)>=0:
            return -np.inf
        if p['Om']*(p['H0']/100)**2<=p.get('Obh2',self.cfg.Obh2)+self.cfg.mnu/93.14:
            return -np.inf
        with CAMB_LOCK:
            try:
                b=solve(self.cfg,p,self.z,self.grow,geometry_only=list(self.cfg.datasets)==['snia'])
                value=sum(block.loglike(b) for block in self.likelihoods)
                if self.grow:
                    self.derived[tuple(theta)]=(b.s8,b.S8,b.fs)
                if not np.isfinite(value):
                    raise ArithmeticError('Non-finite likelihood')
                return value
            except camb.baseconfig.CAMBError:
                return -np.inf

    def run(self,progress_callback=None):
        import emcee, dynesty
        self.load_data()
        c = self.cfg
        s = c.sampler
        ndim = len(self.names)
        rng = np.random.default_rng(c.random_seed)
        notify = progress_callback or (lambda *args:None)
        if c.sampler_type=='emcee':
            c.n_walkers_check(ndim)
        if not 1<=s.n_thin<=s.n_steps-s.n_burn or s.n_burn<0 or s.dlogz_target<=0:
            raise ValueError('Check burn-in, thinning and dlogz')
        started=time.perf_counter()
        fixed={f'w_node{i+1}':r[1] for i,r in enumerate(c.lab_nodes)}
        trial=np.array([fixed[k] if k in fixed else getattr(c,k) for k in self.names])
        if not np.isfinite(self.evaluate(trial)):
            raise ValueError('Invalid reference point or CAMB failure')
        root = Path(c.output_dir)
        root.mkdir(exist_ok=True,parents=True)
        self.path = out = Path(tempfile.mkdtemp(prefix=c.model+'-',dir=root))
        meta = dict(version='2.7.0.dev1',processes=s.n_threads if c.sampler_type=='emcee' else 1,class_version='3.3.4-axon',cross={},prior='uniform; CPL restricted to w0 + wa < 0',config=asdict(c),parameters=self.names,bounds=self.bounds.tolist(),
                    python=platform.python_version(),camb=camb.__version__,emcee=emcee.__version__,
                    dynesty=dynesty.__version__,numpy=np.__version__,inputs={},status='running',
                    convention='-chi2/2; SNIa offset profiled; relative lnZ only for identical data and convention')
        for b in self.likelihoods:
            f = out/(b.kind+'.csv')
            b.frame.to_csv(f,index=False)
            cov=out/(b.kind+'.cov.npy')
            np.save(cov,b.cov)
            meta['inputs'][b.kind] = dict(source=b.label,rows=len(b.frame),calibrated=bool(getattr(b,'calibrated',False)),
                sha256={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in (f,cov)})
        def save(status):
            meta['status']=status
            save_manifest(out/'run.json',meta)
        def check(label,x):
            if self.stop.is_set():
                raise InterruptedError('Cancelled')
            if c.cross_check:
                with CAMB_LOCK:
                    meta['cross'][label]=compare(c,dict(zip(self.names,x)),self.grow,self.likelihoods)
        pool=None
        save('running')
        try:
            notify(0,'CAMB / CLASS · referencia' if c.cross_check else 'Inicio')
            check('reference',trial)
            chain=weights=None
            if c.sampler_type=='emcee':
                initial=[]
                initial_lp=[]
                for _ in range(100*s.n_walkers):
                    x=self.transform(rng.random(ndim))
                    logp=self.evaluate(x)
                    if np.isfinite(logp):
                        initial.append(x)
                        initial_lp.append(logp)
                        notify(0,f'Inicio · {len(initial)}/{s.n_walkers}')
                    if len(initial)==s.n_walkers:
                        break
                if len(initial)<s.n_walkers:
                    raise RuntimeError('No valid ensemble')
                backend=emcee.backends.HDFBackend(str(out/'chain.h5'))
                backend.reset(s.n_walkers,ndim)
                move={'stretch':emcee.moves.StretchMove,'de':emcee.moves.DEMove,'kde':emcee.moves.KDEMove}[s.moves]()
                if s.n_threads>1:
                    pool=OrderedPool(self)
                sampler=emcee.EnsembleSampler(s.n_walkers,ndim,self.evaluate,backend=backend,moves=move,pool=pool)
                sampler.random_state=np.random.RandomState(c.random_seed).get_state()
                sampling_started=last_update=time.perf_counter()
                for i,_ in enumerate(sampler.sample(emcee.State(np.asarray(initial),log_prob=np.asarray(initial_lp)),iterations=s.n_steps),1):
                    now=time.perf_counter()
                    if i==1 or i==s.n_steps or now-last_update>=.25:
                        last_update=now
                        eta=(now-sampling_started)*(s.n_steps-i)/i
                        notify(99*i/s.n_steps,f'MCMC · {i}/{s.n_steps}   ·   {now-started:.1f} s   ·   ≈ {eta:.0f} s')
                args=dict(discard=s.n_burn,thin=s.n_thin,flat=True)
                chain,samples=retained_samples(sampler,s)
                self.log_probs=sampler.get_log_prob(**args)
                meta['acceptance']=float(np.mean(sampler.acceptance_fraction))
                try:
                    with np.errstate(divide='ignore',invalid='ignore'):
                        meta['tau_steps']=emcee.autocorr.integrated_time(chain).tolist()
                    if not np.isfinite(meta['tau_steps']).all() or min(meta['tau_steps'])<=0:
                        meta['tau_steps']=None
                except emcee.autocorr.AutocorrError:
                    meta['tau_steps']=None
                result=(samples,self.names)
            else:
                sampler=dynesty.NestedSampler(self.evaluate,self.transform,ndim,nlive=s.n_live,
                    sample=s.dynesty_method,bound=s.dynesty_bound,rstate=rng)
                def progress(res,i,ncall,*args,**kwargs):
                    if i%5==0:
                        notify(0,f'Dynesty · {i} · N = {ncall}')
                sampler.run_nested(dlogz=s.dlogz_target,print_progress=True,print_func=progress)
                r=sampler.results
                np.savez(out/'nested.npz',samples=r.samples,logwt=r.logwt,logl=r.logl,logz=r.logz,logzerr=r.logzerr)
                weights=np.exp(r.logwt-r.logz[-1])
                samples=dynesty.utils.resample_equal(r.samples,weights,rstate=rng)
                meta.update(lnZ=float(r.logz[-1]),lnZerr=float(r.logzerr[-1]))
                result=(samples,self.names,meta['lnZ'])
            np.savetxt(out/'samples.csv',samples,delimiter=',',header=','.join(self.names),comments='')
            meta['quantiles_16_50_84']=np.percentile(samples,[16,50,84],axis=0).tolist()
            if self.stop.is_set():
                raise InterruptedError('Cancelled')
            if self.grow:
                v=np.array([self.derived[tuple(row)] for row in samples])
                np.savetxt(out/'growth.csv',v,delimiter=',',header='sigma8,S8,fs8_0067',comments='')
                meta['growth_quantiles']=np.percentile(v,[16,50,84],axis=0).tolist()
                self.derived.clear()
            check('median',np.median(samples,axis=0))
            if self.stop.is_set():
                raise InterruptedError('Cancelled')
            diagnose(meta,samples,self.bounds,chain,weights)
            meta['elapsed_s']=time.perf_counter()-started
            self.summary=meta
            meta['artifacts']={}
            for filename in ['samples.csv','growth.csv','chain.h5','nested.npz']:
                artifact=out/filename
                if artifact.exists():
                    with artifact.open('rb') as stream:
                        meta['artifacts'][filename]=hashlib.file_digest(stream,'sha256').hexdigest()
            save('complete')
            notify(100,str(out.resolve()))
            return result
        except Exception as exc:
            meta['error']=str(exc)
            save('cancelled' if self.stop.is_set() else 'failed')
            raise
        finally:
            if pool is not None:
                pool.close()
