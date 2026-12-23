"""Observational constraints used by the desktop and batch runners."""
import numpy as np
import pandas as pd
from functools import lru_cache
from .observations import Block,bundled

@lru_cache(maxsize=2)
def pantheon(calibrated=False):
    base='pantheon_plus/Pantheon+SH0ES'
    f=pd.read_csv(bundled(base+'.dat'),sep=r'\s+')
    raw=np.fromstring(bundled(base+'_STAT+SYS.cov').read(),sep=' ')
    if len(f)!=1701 or raw[0]!=len(f):
        raise ValueError('Pantheon+ shape')
    cov=raw[1:].reshape(len(f),len(f))
    if np.max(abs(cov-cov.T))>5e-8:
        raise ValueError('Asymmetric covariance')
    cov=(cov+cov.T)/2
    keep=((f.zHD>.01)|((f.IS_CALIBRATOR==1)&calibrated)).to_numpy()
    f=f.loc[keep].reset_index(drop=True)
    cov=cov[np.ix_(keep,keep)]
    f['z']=f.zHD
    f['mb']=f.m_b_corr
    f['dmb']=np.sqrt(cov.diagonal())
    return Plus('snia',f,cov,'Pantheon+ & SH0ES' if calibrated else 'Pantheon+',calibrated)


class Plus(Block):
    def __init__(self,kind,frame,cov,label,calibrated):
        super().__init__(kind,frame[['z','mb','dmb']],cov,label)
        self.frame=frame
        self.calibrated=calibrated
        self.cal=(frame.IS_CALIBRATOR.to_numpy()==1)&calibrated
        self.zhel=frame.zHEL.to_numpy()
        self.ceph=frame.CEPH_DIST.to_numpy()
        if np.any(self.ceph[self.cal]<=0):
            raise ValueError('Missing Cepheid distance')

    def residuals(self,provider,theta=None):
        da=provider.get_background(self.z)['DA']
        mu=5*np.log10(da*(1+self.z)*(1+self.zhel))+25
        mu[self.cal]=self.ceph[self.cal]
        d=self.white(self.y-mu)
        d-=self.ones*((d@self.ones)/(self.ones@self.ones))
        return d


# Chen, Huang & Wang, arXiv:1808.05724, table I. Asymmetric errors averaged.
PLANCK={
 'LCDM':([1.7502,301.471,.02236],[.0046,.0895,.00015],[.46,-.66,-.33]),
 'wCDM':([1.7493,301.462,.02239],[.00465,.0895,.00015],[.47,-.66,-.34]),
 'oLCDM':([1.7429,301.409,.02260],[.0051,.091,.00017],[.54,-.75,-.42])}


class Probe:
    def __init__(self,kind,model):
        self.kind=kind
        if kind=='cmb':
            name=model if model in PLANCK else 'LCDM'
            y,s,(a,b,c)=PLANCK[name]
            self.label='Planck 2018 · R, ℓA, ωb · '+name
            self.cov=np.outer(s,s)*np.array([[1,a,b],[a,1,c],[b,c,1]])
            self.frame=pd.DataFrame(dict(observable=['R','lA','Obh2'],value=y,sigma=s))
        elif kind=='growth':
            self.label='6dFGS · fσ₈(0.067)'
            self.frame=pd.DataFrame(dict(z=[.067],value=[.423],sigma=[.055]))
            self.cov=np.array([[.055**2]])
        else:
            raise ValueError(kind)
        self.y=self.frame.value.to_numpy()
        self.W=np.linalg.inv(self.cov)

    def residuals(self,provider,theta=None):
        delta=self.y-(provider.cmb if self.kind=='cmb' else provider.fs)
        return np.linalg.solve(np.linalg.cholesky(self.cov),delta)

    def loglike(self,provider,theta=None):
        delta=self.y-(provider.cmb if self.kind=='cmb' else provider.fs)
        return float(-.5*(delta@self.W@delta))


def select(c,k):
    from .observations import load
    if k in ('growth','cmb'):
        return Probe(k,c.model)
    if k=='snia' and not c.snia_path and c.sn_sample!='binned':
        if c.sn_sample not in ('plus','shoes'):
            raise ValueError(c.sn_sample)
        return pantheon(c.sn_sample=='shoes')
    return load(k,getattr(c,k+'_path'))
