"""Paired local fits to compressed CMB, DESI DR1 and Pantheon+. No clik."""
import hashlib
import camb
import numpy as np
from scipy.optimize import least_squares
from axon.config import AxonConfig
from axon.core.dual import CLASS, solve, parameters, BoltzmannCode
from axon.data.probes import select

MODES=('camb','class','class_shared')
STARTS=[[67.4,.315,.0224,-1.],[71.,.28,.0226,-1.1]]
BOUND=np.array([[50,.1,.019,-2],[90,.5,.025,-.3]])
KEYS=('H0','Om','Obh2','w0')


class Paired:
    def __init__(self,model):
        if model not in ('LCDM','wCDM'):
            raise ValueError(model)
        self.cfg=AxonConfig(model=model,sn_sample='plus')
        self.keys=KEYS[:3 if model=='LCDM' else 4]
        self.blocks=[select(self.cfg,k) for k in ('snia','bao','cmb')]
        self.z=np.concatenate([b.z for b in self.blocks[:2]])
        self.bounds=BOUND[:,:len(self.keys)]

    def provider(self,x,mode):
        if mode not in MODES:
            raise ValueError(mode)
        p=dict(zip(self.keys,map(float,x),strict=True))
        if mode=='class_shared':
            b=BoltzmannCode(self.cfg.model)
            b.solver.setup_model(parameters(self.cfg,p),self.cfg.model.lower())
            return solve(self.cfg,p,self.z,engine='class',helium=float(b.solver.pars.YHe),
                         recombination='recfast')
        return solve(self.cfg,p,self.z,engine=mode)

    def evaluate(self,x,mode):
        b=self.provider(x,mode)
        parts={block.kind:float(-2*block.loglike(b)) for block in self.blocks}
        return dict(chi2=sum(parts.values()),parts=parts,rd=float(b.get_rs_drag()),cmb=b.cmb.tolist())

    def fit(self,mode,start):
        def residual(x):
            b=self.provider(x,mode)
            return np.concatenate([block.residuals(b) for block in self.blocks])
        fit=least_squares(residual,start,bounds=self.bounds,x_scale='jac',diff_step=2e-5,
                          ftol=1.e-10,xtol=1.e-9,gtol=1.e-8,max_nfev=60)
        if not fit.success or not np.isfinite(fit.x).all():
            raise RuntimeError(fit.message)
        result=self.evaluate(fit.x,mode)
        if abs(2*fit.cost-result['chi2'])>1e-6:
            raise ValueError('Residuals and likelihood disagree')
        lo,hi=self.bounds
        edge=np.minimum(fit.x-lo,hi-fit.x)/(hi-lo)
        return dict(result,x=fit.x.tolist(),start=start,nfev=fit.nfev,
                    near_boundary=bool(min(edge)<.001),optimality=float(fit.optimality))

    def run(self):
        runs={}
        for mode in MODES:
            runs[mode]=[self.fit(mode,start[:len(self.keys)]) for start in STARTS]
            print(self.cfg.model,mode,[(r['x'],r['chi2']) for r in runs[mode]],flush=True)
        best={m:min(rr,key=lambda v:v['chi2']) for m,rr in runs.items()}
        grid={m:{other:self.evaluate(r['x'],other) for other in MODES} for m,r in best.items()}
        flags=[]
        for m,(a,b) in runs.items():
            if a['near_boundary'] or b['near_boundary']:
                flags.append(m+' boundary')
            if abs(a['chi2']-b['chi2'])>.05 or abs(a['x'][0]-b['x'][0])>.01:
                flags.append(m+' starts')
            if min(row[m]['chi2'] for row in grid.values())<best[m]['chi2']-1e-5:
                flags.append(m+' better cross-fit')
        return dict(model=self.cfg.model,keys=self.keys,bounds=self.bounds.tolist(),
            scope='local optima, compressed CMB + Pantheon+ + DESI DR1',flags=flags,
            fixed={k:v for k,v in parameters(self.cfg,dict(zip(self.keys,STARTS[0]))).items() if k not in self.keys},
            observations={b.kind:dict(label=b.label,n=len(b.y),sha256=hashlib.sha256(
                b.frame.to_csv(index=False).encode()+b.cov.tobytes()).hexdigest()) for b in self.blocks},
            camb_version=camb.__version__,class_sha256=hashlib.sha256((CLASS/'axon_class.exe').read_bytes()).hexdigest(),
            reference={m:self.evaluate(STARTS[0][:len(self.keys)],m) for m in MODES},
            runs=runs,cross_at_best=grid)
