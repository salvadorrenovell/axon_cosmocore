import tempfile,unittest,json,os
from unittest.mock import patch
from pathlib import Path
import numpy as np
import h5py
from axon.pipeline.joint import verify_component,run,blocks_for,checked
from axon.pipeline.precision import point
from axon.core.dual import solve
from axon.config import AxonConfig


class Receiver:
    def get_lmax(self):return (30,25,-1,26,-1,-1)
    def get_extra_parameter_names(self):return [b'A_planck']
    def __call__(self,v):return np.array([-v[-1]**2])


P=dict(H0=67.4,Om=.315,Obh2=.0224,ns=.965,As=2.1e-9,tau=.054,mnu=.06,Neff=3.046)
N=dict(A_planck=1.)
JOB=dict(params=P,nuisance=N,datasets=dict(bao='desi',snia='binned'),walkers=8,
         bounds=dict(H0=[50,90],Om=[.1,.5],A_planck=[.98,1.02]),gaussian=dict(A_planck=[1.,.003]),
         steps=12,burn=2,seed=13,block=3)


class Precision(unittest.TestCase):
    def test_invalid_prior(self):
        from axon.pipeline.joint import initialize
        for bad in [-1.e100,-np.inf,np.nan]:
            with self.assertRaises(ValueError):
                initialize([[0],[1]],lambda x:bad if x[0] else -1.)
        np.testing.assert_array_equal(initialize([[0],[1]],lambda x:-float(x[0])),[0.,-1.])

    def test_control(self):
        r=Receiver()
        self.assertEqual(verify_component(r,np.ones(85),-1.)['size'],85)
        with self.assertRaises(ValueError):verify_component(r,np.ones(85),-2.)
        with self.assertRaises(ValueError):verify_component(r,np.ones(86),-1.)
        with self.assertRaises(ValueError):verify_component(r,np.ones(85),np.nan)
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            f=root/'data'
            f.write_bytes(b'local-control')
            np.savetxt(Path(d)/'ref.txt',np.ones(85))
            checks=[dict(vector='ref.txt',expected=-1.)]
            self.assertEqual(checked([f],[r],checks,Path(d))[0]['obtained'],-1.)
            with self.assertRaises(ValueError):checked([f],[r],[dict(checks[0],sha256='wrong')],root)
            with self.assertRaises(ValueError):checked([f],[r],[dict(checks[0],expected=None)],root)
            with self.assertRaises(ValueError):checked([f,f],[r,r],checks*2,Path(d))

    def test_shared_provider(self):
        blocks=blocks_for(JOB['datasets'])
        m=point([Receiver()],'LCDM',P,N,blocks=blocks)
        ref=solve(AxonConfig(),dict(H0=P['H0'],Om=P['Om']))
        self.assertAlmostEqual(m['rdrag_Mpc'],ref.get_rs_drag(),places=3)
        for b in blocks:
            self.assertAlmostEqual(m['geometry'][b.kind],b.loglike(ref),places=3)
        self.assertAlmostEqual(m['loglike'],sum(m['geometry'].values())-1.)
        with self.assertRaises(ValueError):point([Receiver()],'LCDM',dict(P,Om=.04),N)
        with self.assertRaises(ValueError):point([Receiver()],'LCDM',P,N,blocks=blocks*2)

    @unittest.skipUnless(os.getenv('AXON_SLOW'),'AXON_SLOW=1')
    def test_real_camb_chain(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            f=root/'fixture'
            f.write_bytes(b'Interface test, not Planck')
            np.savetxt(root/'ref.txt',np.ones(85))
            likelihoods=[Receiver()]
            checks=checked([f],likelihoods,[dict(vector='ref.txt',expected=-1.)],root)
            job=dict(JOB,walkers=4,steps=2,burn=0,block=1,bounds=dict(H0=[60,75]),gaussian={})
            folder=run(job,'LCDM',likelihoods,checks,d)
            m=json.loads((folder/'run.json').read_text('utf8'))
            self.assertEqual(m['status'],'complete')
            self.assertEqual(set(m['initial']['geometry']),{'bao','snia'})
            with h5py.File(folder/'chain.h5') as h:
                self.assertEqual(h.attrs['committed'],2)
                self.assertTrue(np.isfinite(h['2/lp'][:]).all())

    def test_hdf_resume(self):
        def target(lk,model,p,q,blocks):
            return dict(loglike=-.5*((p['H0']-68)**2+((p['Om']-.31)/.03)**2))
        with tempfile.TemporaryDirectory() as d,patch('axon.pipeline.joint.point',target):
            def go(job,**kw):
                return run(job,'LCDM',[Receiver()],[dict(expected=-1.,obtained=-1.)],d,**kw)
            with self.assertRaises(InterruptedError):
                go(JOB,stop=lambda n:n==6)
            f=next(Path(d).rglob('chain.h5'))
            original=f.read_bytes()
            with self.assertRaises(ValueError):
                go(dict(JOB,seed=19),resume=f)
            res=go(JOB,resume=f)
            full=go(JOB)
            self.assertEqual(original,f.read_bytes())
            with h5py.File(res/'chain.h5') as a,h5py.File(full/'chain.h5') as b:
                self.assertEqual(a.attrs['committed'],12)
                for k in b:
                    for col in ['x','lp','keys']:
                        np.testing.assert_array_equal(a[k][col][:],b[k][col][:])
            self.assertEqual(json.loads((res/'run.json').read_text())['continued_from'],6)
