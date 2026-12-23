import unittest
import numpy as np
from axon.stats.bayes import log_evidence,cpl_volume,information_table

class Selection(unittest.TestCase):
    def test_prior_volume(self):
        self.assertAlmostEqual(cpl_volume([-2.5,-.3],[-4,3]),11.88)
        self.assertAlmostEqual(cpl_volume([-1.5,-.5],[-1.5,1.5]),2.5)
        self.assertAlmostEqual(cpl_volume([-1.2,-.8],[-.5,.5]),.4)
        self.assertAlmostEqual(cpl_volume([-1,1],[-1,1]),2)
        with self.assertRaises(ValueError):cpl_volume([1,2],[0,2])

    def test_known_integral(self):
        # q(x)=2x, prior uniform, L(x)=x on [0,1].
        x=np.sqrt((np.arange(100)+.5)/100)
        self.assertAlmostEqual(log_evidence(np.log(x),log_prior_over_proposal=-np.log(2*x)),np.log(.5))
        self.assertAlmostEqual(log_evidence([0,-np.inf],prior_draws=True),np.log(.5))

    def test_fail_closed(self):
        for v in ([],[np.nan],[-np.inf],[np.inf]):
            with self.assertRaises(ValueError):log_evidence(v,prior_draws=True)
        with self.assertRaises(ValueError):log_evidence([0,1])
        with self.assertRaises(ValueError):log_evidence([0,1],log_prior_over_proposal=[1])

    def test_normalization(self):
        for s in (-10000.,0.,10000.):
            self.assertAlmostEqual(log_evidence([s,s],prior_draws=True),s)

    def test_penalty(self):
        d=information_table(dict(a=-10,b=-8),dict(a=3,b=4),100)
        self.assertAlmostEqual(d['a']['delta_AIC'],2)
        self.assertAlmostEqual(d['b']['delta_BIC'],np.log(100)-4)
        with self.assertRaises(ValueError):information_table({'a':0},{'b':1},100)
