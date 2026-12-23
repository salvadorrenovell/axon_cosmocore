"""Validated Gaussian data blocks. Observables and covariance share row order."""
from pathlib import Path
from io import BytesIO
import json
import hashlib
import numpy as np
import pandas as pd
from scipy.linalg import solve_triangular

ROOT = Path(__file__).parent
DESI = 'desi_2024_gaussian_bao_ALL_GCcomb_'
TYPES = {'DV/rd', 'DM/rd', 'DH/rd', 'DV_Mpc'}


def bundled(name):
    from .observatory import read
    return BytesIO(read(ROOT,name))


def load(kind, path=None):
    if path:
        raw = Path(path).read_bytes()
        frame = pd.read_csv(BytesIO(raw), comment='#')
        label = Path(path).name
        covariance = None
    elif kind == 'bao':
        z, value, obs = np.loadtxt(bundled(DESI+'mean.txt'), dtype=str, skiprows=1, unpack=True)
        covariance = np.loadtxt(bundled(DESI+'cov.txt'))
        frame = pd.DataFrame(dict(z=z, value=value, sigma=np.sqrt(covariance.diagonal()),
                                  observable=[x.replace('_over_rs','/rd') for x in obs]))
        label = 'DESI DR1'
    else:
        z, mb, dmb = np.loadtxt(bundled('lcparam_DS17f.txt'),usecols=(1,4,5),unpack=True)
        sys = np.loadtxt(bundled('sys_DS17f.txt'))
        if sys[0] != len(z):
            raise ValueError('Pantheon covariance size')
        covariance = np.diag(dmb**2) + sys[1:].reshape(len(z),len(z))
        frame = pd.DataFrame(dict(z=z,mb=mb,dmb=dmb))
        label = 'Pantheon · 40 bins'
    return Block(kind, frame, covariance, label)


class Block:
    def __init__(self, kind, frame, covariance=None, label='CSV'):
        f = frame.copy()
        self.kind, self.label = kind, label
        if kind == 'bao':
            if 'DV_rd' in f and 'DV_rd_err' in f:
                if 'observable' in f and not f.observable.eq('DV/rd').all():
                    raise ValueError('Mixed observables require z,observable,value,sigma')
                f = f.rename(columns={'DV_rd':'value','DV_rd_err':'sigma'})
                f['observable'] = 'DV/rd'
            if 'observable' not in f or not set(f.observable) <= TYPES:
                raise ValueError('BAO: z,observable,value,sigma · DV/rd | DM/rd | DH/rd | DV_Mpc')
            self.obs = f.observable.to_numpy()
            keys = ['z','value','sigma']
        elif kind == 'snia':
            f = f.rename(columns={'zcmb':'z','zHD':'z','MU_SH0ES':'mb','MU_ERR':'dmb'})
            keys = ['z','mb','dmb']
        else:
            raise ValueError(kind)
        if not set(keys) <= set(f) or f.columns.duplicated().any():
            raise ValueError(','.join(keys))
        self.z, self.y, err = f[keys].to_numpy(dtype=float).T
        if len(f) < (2 if kind=='snia' else 1) or not np.isfinite([self.z,self.y,err]).all() or min(self.z)<=0 or min(err)<=0:
            raise ValueError('Invalid data: z > 0, finite values, sigma > 0')
        self.frame = f
        self.cov = np.diag(err**2) if covariance is None else np.asarray(covariance)
        if self.cov.shape!=(len(f),len(f)) or not np.isfinite(self.cov).all() or not np.allclose(self.cov,self.cov.T):
            raise ValueError('Invalid covariance')
        self.L = np.linalg.cholesky(self.cov)
        self.ones = self.white(np.ones(len(f)))

    def white(self, x):
        return solve_triangular(self.L, x, lower=True)

    def loglike(self, provider, theta=None):
        residual=self.residuals(provider,theta)
        return float(-0.5*(residual@residual))

    def residuals(self, provider, theta=None):
        z = self.z
        bg = provider.get_background(z)
        dm = (1+z)*bg['DA']
        if self.kind == 'bao':
            dh = 299792.458/bg['H']
            dv = np.cbrt(z*dm**2*dh)
            rd = provider.get_rs_drag()
            predictions = {'DV/rd':dv/rd,'DM/rd':dm/rd,'DH/rd':dh/rd,'DV_Mpc':dv}
            theory = np.array([predictions[t][i] for i,t in enumerate(self.obs)])
            residual = self.white(self.y-theory)
        else:
            residual = self.white(self.y-5*np.log10(dm*(1+z))-25)
            u = self.ones
            residual -= u*((u@residual)/(u@u))
        if not np.isfinite(residual).all():
            raise ArithmeticError('Non-finite residual')
        return residual
