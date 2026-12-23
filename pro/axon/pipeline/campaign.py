"""Blockwise independent Metropolis chains with replayable local checkpoints."""
from pathlib import Path
import tempfile,threading,time,json,hashlib
import numpy as np
from scipy.interpolate import RectBivariateSpline
from axon.stats.replication import diagnostic
from .batch import job,decode
from .runner import AxonRunner


def save(path,meta,arrays):
    tmp=path.with_suffix('.tmp')
    with tmp.open('wb') as f:
        np.savez(f,meta=json.dumps(meta,allow_nan=False),**arrays)
    tmp.replace(path)


def key(runner):
    digest=hashlib.sha256()
    for b in runner.likelihoods:
        digest.update(b.frame.to_csv(index=False).encode())
        digest.update(b.cov.tobytes())
    for name in ('runner.py','campaign.py','fit.py','../core/dual.py','../core/boltzmann.py',
                 '../data/probes.py','../data/observations.py','../core/lab.py'):
        digest.update((Path(__file__).parent/name).read_bytes())
    import camb,scipy
    digest.update(str((np.__version__,camb.__version__,scipy.__version__)).encode())
    if runner.cfg.physics.theory_engine=='class':
        from axon.core.dual import CLASS
        digest.update((CLASS/'axon_class.exe').read_bytes())
    return digest.hexdigest()


def passes(stats):
    return all(v['rhat'] is not None and v['rhat']<1.01 and min(v['bulk'],v['tail'])>=400
               for v in stats.values())


class Campaign:
    def __init__(self,cfg,fast=False,block=500,resume=None):
        self.stop=threading.Event()
        self.path=None
        self.resume=Path(resume) if resume else None
        self.cfg=cfg
        self.fast=fast
        self.block=block

    def prepare(self):
        if self.resume:
            with np.load(self.resume,allow_pickle=False) as archive:
                self.meta=json.loads(str(archive['meta']))
                self.data={k:archive[k] for k in archive.files if k!='meta'}
            self.cfg=decode(self.meta['job'],self.cfg.output_dir)
            self.fast=self.meta['fast']
            self.block=self.meta['block']
        c=self.cfg
        self.r=AxonRunner(c)
        self.r.load_data()
        self.r.stop=self.stop
        self.lo,self.hi=self.r.bounds.T
        self.names=self.r.names
        if c.random_seed is None or self.block<1 or c.sampler.n_burn<0:
            raise ValueError('Semilla, bloque o descarte no válidos')
        self.screen=self.fast and c.model in ('wCDM','oLCDM','CPL','w0waCDM')
        if self.fast and (not (self.screen or c.model=='LCDM') or c.physics.theory_engine!='camb' or
                          set(c.datasets)!={'bao','snia'} or c.sn_sample!='binned' or c.snia_path or c.bao_path):
            raise ValueError('Aceleración para LCDM, wCDM, oLCDM y CPL con CAMB, Pantheon agrupado y DESI sin CSV.')
        if self.resume:
            if self.meta['key']!=key(self.r) or self.meta['job']!=json.loads(json.dumps(job(c))):
                raise ValueError('Han cambiado el código, las dependencias, los datos o la configuración.')
            if self.meta['state']!='running':
                raise ValueError('La campaña ya terminó.')
            if self.data['chain'].shape!=(6,self.meta['steps'],len(self.names)):
                raise ValueError('Punto de control incompleto')
        else:
            self.data={'chain':np.empty((6,0,len(self.names))),'accepted':np.zeros(6,dtype=int)}
            self.meta=dict(job=json.loads(json.dumps(job(c))),key=key(self.r),fast=self.fast,block=self.block,
                parameters=self.names,steps=0,state='running',history=[],method='Metropolis, 6 cadenas',
                seeds=[c.random_seed+i for i in range(6)],burn=c.sampler.n_burn,limit=c.sampler.n_steps)
        self.scale=np.diag([dict(H0=1.,Om=.014,Obh2=.00012,lnAs=.04,Ok=.007,wa=.1).get(k,.06)
                            for k in self.names])
        self.scale[1,0]=-.012

    def direct(self,x):
        v=self.r.evaluate(x)
        self.r.derived.clear()
        return v

    def estimate(self):
        if self.resume:
            raise ValueError('Estima antes de lanzar una campaña nueva.')
        self.prepare()
        t=time.perf_counter()
        rng=np.random.default_rng(92)
        for i in range(8):
            self.direct(self.r.transform(rng.random(len(self.names))))
        seconds=(time.perf_counter()-t)/8
        upper=self.cfg.sampler.n_steps*6
        return dict(seconds_per_eval=seconds,direct_seconds=seconds*upper,
                    grid_seconds=seconds*1881 if self.fast and not self.screen else None,proposals=upper)

    def mesh(self,notify):
        axes=np.linspace(self.lo,self.hi,41).T
        if 'grid' not in self.data:
            self.data['grid']=np.empty((0,41))
        for i in range(len(self.data['grid']),41):
            row=[self.direct([axes[0][i],o]) for o in axes[1]]
            self.data['grid']=np.vstack((self.data['grid'],row))
            self.checkpoint()
            notify(0,f'Malla CAMB · {i+1}/41')
        spline=RectBivariateSpline(*axes,self.data['grid'])
        if 'errors' not in self.meta:
            err=[]
            for seed,a,b in [(814,self.lo,self.hi),(117,[66,.26],[73,.35])]:
                pts=np.random.default_rng(seed).uniform(a,b,(100,2))
                err.append(float(np.max(abs(spline.ev(*pts.T)-[self.direct(x) for x in pts]))))
            if not np.isfinite(err).all() or err[0]>.5 or err[1]>.01:
                raise ValueError(f'Malla rechazada · errores log L {err}')
            self.meta['errors']=err
            self.checkpoint()
        return lambda x:float(spline.ev(*x)) if np.all((x>=self.lo)&(x<=self.hi)) else -np.inf

    def checkpoint(self):
        save(self.path/'checkpoint.npz',self.meta,self.data)

    def run(self,notify=lambda *a:None):
        self.prepare()
        root=Path(self.cfg.output_dir)
        root.mkdir(exist_ok=True,parents=True)
        self.path=Path(tempfile.mkdtemp(prefix='campaign-',dir=root))
        m,d=self.meta,self.data
        self.checkpoint()
        if self.screen:
            from .fit import pilot,cheap
            if 'screen' not in m:
                notify(0,'Ajuste piloto y curvatura')
                m['screen']=pilot(self.r)
                self.checkpoint()
            screening=m['screen']
        score=self.mesh(notify) if self.fast and not self.screen else self.direct
        rng=[np.random.default_rng(s) for s in m['seeds']]
        if 'rng' in m:
            for g,state in zip(rng,m['rng']):
                g.bit_generator.state=state
        else:
            joint=self.names==['H0','Om'] and set(self.cfg.datasets)=={'snia','bao'} and self.cfg.model=='LCDM'
            d['x']=np.stack([g.uniform([64.,.24],[74.,.38]) if joint else
                              self.r.transform(g.random(len(self.names))) for g in rng])
            d['lp']=np.array([score(x) for x in d['x']])
            if not np.isfinite(d['lp']).all():
                raise ValueError('Inicio no finito. Revisa los límites o cambia la semilla.')
        while m['steps']<m['limit']:
            n=min(self.block,m['limit']-m['steps'])
            buf=np.empty((6,n,len(self.names)))
            for i in range(n):
                if self.stop.is_set():
                    raise InterruptedError('Detenida. Se conserva el último bloque completo.')
                for j,g in enumerate(rng):
                    y=d['x'][j]+self.scale@g.standard_normal(len(self.names))
                    delta=0.
                    if self.screen:
                        screening['proposed']+=1
                        delta=cheap(screening,y)-cheap(screening,d['x'][j])
                        if np.log(g.random())>=delta:
                            buf[j,i]=d['x'][j]
                            continue
                        screening['checked']+=1
                    new=score(y)
                    if np.log(g.random())<new-d['lp'][j]-delta:
                        d['x'][j]=y
                        d['lp'][j]=new
                        d['accepted'][j]+=1
                buf[:,i]=d['x']
                if i%20==0:
                    notify(100*(m['steps']+i)/m['limit'],f"Paso {m['steps']+i} de {m['limit']}")
            d['chain']=np.concatenate((d['chain'],buf),axis=1)
            m['steps']+=n
            m['rng']=[g.bit_generator.state for g in rng]
            x=d['chain'][:,m['burn']:]
            if x.shape[1]>=20:
                stats={k:diagnostic(x[:,:,j]) for j,k in enumerate(self.names)}
                good=passes(stats) and x.shape[1]>=1000
                m['history'].append(dict(step=m['steps'],stats=stats,passed=good))
                if good and len(m['history'])>=2 and m['history'][-2]['passed']:
                    m['state']='criteria_met'
                    break
            if m['steps']<m['limit']:
                self.checkpoint()
                notify(100*m['steps']/m['limit'],f"Bloque guardado · {m['steps']}")
        if m['state']=='running':
            m['state']='limit'
        m['acceptance']=(d['accepted']/m['steps']).tolist()
        samples=x.reshape(-1,len(self.names))
        q=np.percentile(samples,[16,50,84],axis=0)
        m['intervals']=dict(zip(self.names,q.T.tolist()))
        if self.fast and not self.screen:
            pts=samples[np.linspace(0,len(samples)-1,64,dtype=int)]
            errors=np.array([abs(self.direct(p)-score(p)) for p in pts])
            if not np.all(np.isfinite(errors)):
                raise ValueError('Evaluación directa no finita en las muestras de control.')
            m['posterior_max_error']=float(max(errors))
            if m['posterior_max_error']>.01:
                m['state']='invalid_grid'
        if self.cfg.cross_check:
            from axon.core.dual import compare
            m['cross']=compare(self.cfg,dict(zip(self.names,q[1])),self.r.grow,self.r.likelihoods)
        m['warnings']=list(m.get('cross',{}).get('flags',[]))
        if not self.cfg.cross_check:
            m['warnings'].append('Contraste desactivado')
        if 'cmb' in self.cfg.datasets and self.cfg.model in ('Lab','CPL','w0waCDM'):
            m['warnings'].append('Compresión Planck aproximada para energía oscura dinámica')
        if 'growth' in self.cfg.datasets:
            m['warnings'].append('Crecimiento con una sola medición de 6dFGS')
        if min(m['acceptance'])<.1 or max(m['acceptance'])>.8:
            m['warnings'].append('Aceptación fuera de 10–80 %')
        if m['state']!='criteria_met':
            m['warnings'].append('Revisar el límite de pasos o la malla')
        (self.path/'campaign.json').write_text(json.dumps(m,indent=2,ensure_ascii=False,allow_nan=False),encoding='utf8')
        np.savetxt(self.path/'samples.csv',samples,header=','.join(self.names),comments='',delimiter=',')
        self.checkpoint()
        notify(100,m['state'])
        return m
