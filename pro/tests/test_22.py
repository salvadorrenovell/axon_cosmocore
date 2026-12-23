import os
os.environ.setdefault('OMP_NUM_THREADS','1')
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
from pathlib import Path
import tempfile,unittest,json
import numpy as np
from axon.config import AxonConfig,SamplerConfig,PhysicsConfig
from axon.pipeline.runner import AxonRunner
from axon.core.dual import solve,compare
from axon.data.probes import pantheon,Probe
from axon.stats.quality import diagnose

class Dual(unittest.TestCase):
    def test_engines(self):
        for model,x in [('LCDM',{}),('wCDM',dict(w0=-.87)),('CPL',dict(w0=-.92,wa=-.2)),('oLCDM',dict(Ok=.035))]:
            result=compare(AxonConfig(model=model),dict(H0=67.4,Om=.315,**x),grow=model=='LCDM')
            self.assertEqual(result['flags'],[],result)
            if model=='LCDM':
                self.assertAlmostEqual(result['camb']['sigma8'],.811,places=3)
                self.assertAlmostEqual(result['CLASS']['fs8'],.443,places=3)

    def test_pantheon(self):
        for mode,size,anchors in [(False,1590,0),(True,1657,77)]:
            block=pantheon(mode)
            self.assertEqual(len(block.z),size)
            self.assertEqual(block.cal.sum(),anchors)
            b=solve(AxonConfig(),dict(H0=67.4,Om=.315),block.z)
            y=block.y.copy()
            y-=np.where(block.cal,block.ceph,25+5*np.log10(b.results.luminosity_distance(block.z)*(1+block.zhel)/(1+block.z)))
            v=np.linalg.solve(block.cov,np.column_stack([y,np.ones(len(y))]))
            chi=y@v[:,0]-(y@v[:,1])**2/v[:,1].sum()
            self.assertAlmostEqual(chi,-2*block.loglike(b),places=5)

    def test_cmb(self):
        for model in ['LCDM','oLCDM','wCDM','CPL']:
            p=Probe('cmb',model)
            np.linalg.cholesky(p.cov)
            if model=='LCDM':
                self.assertAlmostEqual(p.cov[0,1]/.0046/.0895,.46)
            class Perfect:
                cmb=p.y
            self.assertEqual(p.loglike(Perfect()),0.)

    def test_warning(self):
        m=dict(tau_steps=None,acceptance=0.,parameters=['H0'],config=dict(cross_check=True,datasets=['bao']),
               cross=dict(reference=dict(flags=['rd'])))
        diagnose(m,np.ones((8,1)),np.array([[0,1]]),np.ones((4,2,1)))
        self.assertGreaterEqual(len(m['warnings']),4)
        self.assertEqual(m['assessment'],'review')

    def test_joint(self):
        for engine in ['camb','class']:
            with tempfile.TemporaryDirectory() as d:
                c=AxonConfig(physics=PhysicsConfig(theory_engine=engine),datasets=['snia','bao','cmb','growth'],
                             sn_sample='shoes',output_dir=d,sampler=SamplerConfig(n_steps=2,n_burn=0,n_walkers=8))
                r=AxonRunner(c)
                s,n=r.run()[:2]
                self.assertEqual(n,['H0','Om','Obh2','lnAs'])
                self.assertEqual(s.shape,(16,4))
                self.assertTrue(np.isfinite(s).all())
                g=np.loadtxt(r.path/'growth.csv',skiprows=1,delimiter=',')
                np.testing.assert_allclose(g[:,1],g[:,0]*np.sqrt(s[:,1]/.3))
                m=json.loads((r.path/'run.json').read_text())
                self.assertEqual(len(m['cross']),2)
                self.assertEqual(set(m['cross']['median']['chi2']['delta']),set(c.datasets))
                self.assertIn('Δχ² cmb',m['cross']['reference']['flags'])
                self.assertEqual(m['assessment'],'review')
                self.assertEqual(m['inputs']['snia']['rows'],1657)
                print(engine,m['growth_quantiles'][1],m['warnings'],flush=True)
