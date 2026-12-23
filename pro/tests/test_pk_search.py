import unittest
import numpy as np
from axon.pipeline.pk_search import residualize


class Search(unittest.TestCase):
    def test_smooth_shift(self):
        ell=np.arange(30,200.)
        tilt=np.log(ell/100)
        t=np.exp(-((ell-110)/15)**2)[None,:]
        p=residualize(ell,t,tilt)
        w=(2*ell+1)/2
        y=.012*t+.03-.02*tilt
        self.assertAlmostEqual(float(np.sum(y*p*w)/np.sum(p*p*w)),.012,places=11)
        np.testing.assert_allclose(residualize(ell,p,tilt),p,atol=1.e-12)

    def test_degenerate(self):
        ell=np.arange(30,80.)
        for t in (np.ones_like(ell),ell,ell+1):
            with self.assertRaises(ValueError):
                residualize(ell,t[None,:],ell)
        with self.assertRaises(ValueError):
            residualize(ell,(ell**2)[None,:],np.ones_like(ell))