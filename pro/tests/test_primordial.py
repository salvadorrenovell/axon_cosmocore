import json,unittest,os
from pathlib import Path
import numpy as np
from axon.core.primordial import validate
from axon.core.boltzmann import BoltzmannSolver
from axon.core.dual import solve
from axon.config import AxonConfig
from axon.pipeline.joint import validate_design
from axon.pipeline.precision import point

JOB=json.loads((Path(__file__).resolve().parents[1]/'joint_primordial_example.json').read_text())
P=JOB['params']
BASE={k:v for k,v in P.items() if not k.startswith('pk_')}


class Features(unittest.TestCase):
    def test_domain(self):
        validate_design(JOB)
        for k,v in [('pk_amp',-1),('pk_width',0),('pk_k',float('nan')),('pk_amp',True),('pk_other',.1)]:
            with self.assertRaises(ValueError):
                validate({**P,k:v})
        with self.assertRaises(ValueError):
            validate(dict(pk_amp=.1))
        with self.assertRaises(ValueError):
            validate(P,dict(pk_width=[.1,.2]))
        with self.assertRaises(ValueError):
            validate_design(dict(JOB,bounds=dict(JOB['bounds'],pk_amp=[-1,1])))
        with self.assertRaises(ValueError):
            solve(AxonConfig(),P,engine='class')

    def test_roundtrip(self):
        b=BoltzmannSolver()
        k=np.geomspace(1.e-6,1.,3000)
        b.setup_model(BASE)
        base=b.pars.scalar_power(k)
        for center in [.001,.04,.15]:
            for amp in [.8,-.8]:
                b.setup_model(dict(P,pk_amp=amp,pk_k=center,pk_width=.05))
                ratio=b.pars.scalar_power(k)/base
                expected=1+amp*np.exp(-.5*((np.log(k)-np.log(center))/.05)**2)
                np.testing.assert_allclose(ratio,expected,rtol=2e-6)
        for p in (P,BASE):
            b.setup_model(p)
            np.testing.assert_array_equal(b.pars.scalar_power(k),base)

    @unittest.skipUnless(os.getenv('AXON_SLOW'),'requires CAMB')
    def test_spectra(self):
        class Receiver:
            def get_lmax(self):return (800,800,-1,800,-1,-1)
            def get_extra_parameter_names(self):return []
            def __call__(self,v):
                self.vector=v.copy()
                return np.array([-1.])
        r=Receiver()
        def run(p):
            info=point([r],'LCDM',p,{})
            return info['rdrag_Mpc'],r.vector
        rd,x=run(BASE)
        rd0,x0=run(P)
        self.assertEqual(rd,rd0)
        np.testing.assert_array_equal(x0,x)
        rd1,y=run(dict(P,pk_amp=.2))
        self.assertAlmostEqual(rd1,rd,places=7)
        for a,b in zip(x.reshape(3,-1),y.reshape(3,-1)):
            self.assertGreater(np.linalg.norm((a-b)[300:])/np.linalg.norm(a[300:]),.01)