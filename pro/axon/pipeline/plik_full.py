"""Planck 2018 Plik HM v22b TTTEEE. Conditional importance integration."""
from pathlib import Path
import numpy as np
from scipy.special import logsumexp
from .precision import specification, pack

def config(root):
    import yaml
    path=Path(root)/'planck_2018_highl_plik'
    spec={}
    for file in [root/'base_classes/planck_calib.yaml',*[path/f'params_{k}.yaml' for k in ('TT','TE','EE','calib_temp','calib_pol')]]:
        for k,r in yaml.safe_load(file.read_text('utf8')).items():
            if k in spec:raise ValueError(k)
            spec[k]=r.get('prior',r.get('value')) if isinstance(r,dict) else r
    sz=yaml.safe_load((path/'prior_SZ.yaml').read_text('utf8'))['SZ']
    if sz!='lambda ksz_norm, A_sz: stats.norm.logpdf(ksz_norm+1.6*A_sz, loc=9.5, scale=3.0)':
        raise ValueError('Unknown SZ constraint')
    return spec

class Plik:
    def __init__(self,lkl,spec):
        self.lkl=lkl
        limits,names=specification(lkl)
        if set(names)!=set(spec) or tuple(limits)!=(2508,2508,-1,2508,-1,-1):
            raise ValueError(set(names)^set(spec))
        self.fixed={k:float(v) for k,v in spec.items() if not isinstance(v,dict)}
        self.priors={k:spec[k] for k in names if k not in self.fixed and k!='A_planck'}
        self.free=list(self.priors)
        if self.free[-2:]!=['calib_100T','calib_217T'] or len(self.free)!=20:raise ValueError(names)
        self.uniform={}
        rows=[]
        for i,k in enumerate(self.free):
            v=spec[k]
            if v['dist']=='uniform':self.uniform[i]=(v['min'],v['max'])
            elif v['dist']=='norm':rows.append(np.r_[np.eye(20)[i],-v['loc']]/v['scale'])
            else:raise ValueError(k)
        sz=np.zeros(21)
        sz[self.free.index('A_sz')]=1.6
        sz[self.free.index('ksz_norm')]=1
        sz[-1]=-9.5
        self.R=np.array([*rows,sz/3.])
        self.s=lkl._internal
        s=self.s
        if s.free_calib is not None or s.m!=6:raise ValueError('Unexpected calibration')
        self.chan,group=np.unique(s.oo%36,return_inverse=True)
        self.group=group
        self.ical=s.cmp[-3]
        np.testing.assert_array_equal(self.ical.im,[0,2,3,4,5])
        self.base=dict(self.fixed,A_planck=1.,**dict.fromkeys(self.free,0.))
        self.base.update(calib_100T=1.,calib_217T=1.)
        self.zero=np.zeros((6,2509))
        def template(**kw):
            return s.get_model_rq(self.zero,self.base|kw).ravel()[s.oo]
        fg=template()
        cols=[]
        for k in self.free[:-2]:
            if k=='xi_sz_cib':
                t=template(A_cib_217=1.,A_sz=1.,xi_sz_cib=1.)-template(A_cib_217=1.,A_sz=1.)
            else:t=template(**{k:1.})-fg
            cols.append(t)
        self.fg=fg
        # The exact mixed amplitude is xi * sqrt(A_sz * A_cib_217).
        self.ci,self.xi,self.ti=[self.free.index(k) for k in ('A_cib_217','xi_sz_cib','A_sz')]
        tags=[]; static=[-s.rqh_f]
        for j,t in enumerate(cols):
            for g in range(len(self.chan)):
                col=t*(group==g)
                if np.any(col):
                    static.append(col)
                    tags.append((g,j))
        self.g,self.j=np.array(tags).T
        self.S=np.array(static).T
        self.PS=s.siginv@self.S
        self.SS=self.S.T@self.PS
        self.mask=group[:,None]==np.arange(len(self.chan))
        self.Unit=self.gain(np.ones((1,2)))
        self.center=np.zeros(20)
        self.center[-2:]=[1.0002,.99805]
        self.center[self.ci]=47.
        self.center[self.ti]=5.
        for k,v in self.priors.items():
            i=self.free.index(k)
            if v['dist']=='norm':self.center[i]=v['loc']
        self.center[-2:]=[1.0002,.99805]
        for k,v in zip(['ps_A_100_100','ps_A_143_143','ps_A_143_217','ps_A_217_217','ksz_norm'],[250,50,45,115,2]):
            self.center[self.free.index(k)]=v

    def gain(self,c):
        a=self.ical
        t=np.ones((len(c),6))
        t[:,[0,2]]=1/np.sqrt(c)
        t[:,3:]=1/np.sqrt([self.fixed['calib_100P'],self.fixed['calib_143P'],self.fixed['calib_217P']])
        u,v=np.divmod(self.chan,6)
        o,p=a.other[u,v].T
        return a.w[u,v,0]*t[:,u]*t[:,v]+a.w[u,v,1]*t[:,o]*t[:,p]

    def coeff(self,y,ap):
        h=self.gain(y[:,-2:])/self.Unit/ap**2
        return np.column_stack((np.ones(len(y)),y[:,self.j]*h[:,self.g],h))

    def gram(self,cl):
        z=self.zero.copy()
        z[[0,1,3]]=cl
        bg=self.s.get_model_rq(z,self.base).ravel()[self.s.oo]
        D=bg[:,None]*self.mask
        ds=D.T@self.PS
        H=np.block([[self.SS,ds.T],[ds,D.T@(self.s.siginv@D)]])
        return (H+H.T)*.5

    def proposal(self,H,ap):
        c=self.center
        step=np.eye(20)*np.r_[np.ones(18),1.e-5,1.e-5]
        J=(self.coeff(c+step,ap)-self.coeff(c-step,ap))/(2*np.diag(step)[:,None])
        b=self.coeff(c[None],ap)[0]-c@J
        A=np.vstack([J,b])
        Q=A@H@A.T+self.R.T@self.R
        P=Q[:-1,:-1]
        mu=np.linalg.solve(P,-Q[:-1,-1])
        L=np.linalg.cholesky(np.linalg.inv(P))
        return mu,L

    def integrate(self,cl,ap,normal):
        H=self.gram(cl)
        mu,L=self.proposal(H,ap)
        y=mu+normal@L.T
        ok=np.all(y[:,-2:]>0,axis=1)
        for i,(lo,hi) in self.uniform.items():
            if i!=self.xi:ok&=(y[:,i]>lo)&(y[:,i]<hi)
        ok&=(y[:,self.xi]>0)&(y[:,self.xi]**2<y[:,self.ci]*y[:,self.ti])
        y=y[ok]
        if len(y)==0:raise ValueError('No valid samples')
        t=self.coeff(y,ap)
        ll=-.5*np.sum((t@H)*t,axis=1)
        lp=-.5*np.sum((y@self.R[:,:-1].T+self.R[:,-1])**2,axis=1)
        jac=np.sqrt(y[:,self.ci]*y[:,self.ti])
        lw=ll+lp-np.log(jac)+np.log(np.diag(L)).sum()+.5*np.sum(normal[ok]**2,axis=1)
        y[:,self.xi]/=jac
        return y,ll,lw,logsumexp(lw)-np.log(len(normal))

    def direct(self,cl,ap,y):
        nuisance=self.fixed|dict(zip(self.free,y))|{'A_planck':ap}
        vector=pack(self.lkl,dict(zip(('TT','EE','TE'),cl)),nuisance)
        return float(np.asarray(self.lkl(vector)).item())
