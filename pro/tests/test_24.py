import unittest
import numpy as np
from axon.config import AxonConfig
from axon.core.dual import compare
from axon.core.cmb_control import describe
from axon.data.probes import Probe


class Thermodynamics(unittest.TestCase):
    def test_factorial(self):
        for model,x in [('LCDM',{}),('wCDM',dict(w0=-.87)),('oLCDM',dict(Ok=.035))]:
            block=Probe('cmb',model)
            out=compare(AxonConfig(model=model),dict(H0=67.4,Om=.315,**x),blocks=[block])
            diag=out['cmb_control']
            self.assertEqual(len(list(describe(diag))),6)
            a=diag['camb']
            self.assertAlmostEqual(a['chi2'],out['chi2']['camb']['cmb'])
            self.assertEqual(len(diag['CLASS']),4)
            for k,b in diag['CLASS'].items():
                vector=np.subtract(b['prediction'],a['prediction'])
                self.assertAlmostEqual(b['shift_norm']**2,vector@np.linalg.solve(block.cov,vector))
                self.assertAlmostEqual(sum(b['signed_terms']),b['chi2']-a['chi2'],places=7)
            rows=diag['CLASS']
            self.assertAlmostEqual(rows['native']['chi2'],out['chi2']['CLASS']['cmb'])
            if model=='LCDM':
                self.assertIn('Δχ² cmb',out['flags'])
                self.assertGreater(out['chi2']['delta']['cmb'],.7)
                self.assertLess(abs(rows['shared_helium_recfast']['signed_delta_chi2']),.05)

    def test_no_cmb(self):
        self.assertNotIn('cmb_control',compare(AxonConfig(),dict(H0=67.4,Om=.315)))
