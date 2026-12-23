"""Frozen February observations for diagnostics. Never auto-select these data."""
from io import BytesIO
from pathlib import Path
import hashlib
import numpy as np
import pandas as pd
from .observations import Block

FILES = {
    'pantheon_plus/pantheon_plus.csv': '4b0ff0f933e92122b9f3a6f94701eed67e921eadc5ba1eceb8f73114797f5640',
    'pantheon_plus/pantheon_plus_cov.npz': '6b28aad10bea4f153fff0bfc088008c08d18ad1023f2156df86817aa710041f0',
    'bao_sdss/bao_sdss_combined.csv': '9665fd9980474ac00a7c7f36fc3fbfb439a4eac8c5580b2cb46ef74d067ed6c6',
    'bao_sdss/bao_sdss_combined_cov.csv': '7674737cfacc5e935246be8e44a1f86915deb5342e38115f738a2d50569a1a8c',
}


def verified(root, name, expected):
    raw = (Path(root)/name).read_bytes()
    if hashlib.sha256(raw).hexdigest() != expected:
        raise ValueError(f'Archivo historico alterado: {name}')
    return BytesIO(raw)


class ArchivedSN(Block):
    def residuals(self, provider, theta=None):
        if not theta or not np.isfinite(theta['M']):
            raise ValueError('M')
        dl = provider.get_background(self.z)['DA']*(1+self.z)**2
        r = self.white(self.y-5*np.log10(dl)-25-theta['M'])
        return r


def archived(root, *, original=False):
    sn, cov, bao, bcov = [verified(root, k, v) for k,v in FILES.items()]
    f = pd.read_csv(sn).rename(columns={'mu':'mb','sigma':'dmb'})
    with np.load(cov, allow_pickle=False) as archive:
        c = archive['cov']
    g = pd.read_csv(bao)
    values = g[['dv','dm_over_rs','dh_over_rs']].to_numpy()
    if not (np.isfinite(values).sum(axis=1)==1).all():
        raise ValueError('BAO ambiguo')
    v = np.loadtxt(bcov)
    b = pd.DataFrame(dict(z=g.z, value=np.nansum(values,axis=1),
        sigma=np.sqrt(v.diagonal()), observable=np.array(['DV_Mpc','DM/rd','DH/rd'])[np.isfinite(values).argmax(axis=1)]))
    if original:
        return f,c,b,v
    if np.max(abs(c-c.T))>5e-8:
        raise ValueError('SN covariance asymmetry')
    return [Block('bao',b,v,'SDSS archive'),ArchivedSN('snia',f,(c+c.T)/2,'Pantheon+ archive')]