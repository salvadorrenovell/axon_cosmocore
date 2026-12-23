import unittest,json,tempfile
from pathlib import Path
import numpy as np
from axon.stats.replication import audit,diagnostic,summarize,group_id
from axon.stats.recovery import prediction
from axon.data.observations import load
from axon.core.dual import solve
from axon.config import AxonConfig,SamplerConfig
from axon.pipeline.batch import Batch,job


class Reliability(unittest.TestCase):
    def test_reference(self):
        for engine in ('camb','class'):
            d=load('bao')
            b=solve(AxonConfig(),dict(H0=67.4,Om=.315),d.z,engine=engine)
            residual=d.y-prediction(d,67.4,.315,engine)
            self.assertAlmostEqual(residual@np.linalg.solve(d.cov,residual),-2*d.loglike(b))

    def test_correlated(self):
        rng=np.random.default_rng(451)
        x=rng.normal(size=(4,4000))
        ok=diagnostic(x)
        self.assertLess(ok['rhat'],1.01)
        self.assertGreater(min(ok['bulk'],ok['tail']),10000)
        ar=x.copy()
        for i in range(1,ar.shape[1]):
            ar[:,i]+=.95*ar[:,i-1]
        self.assertLess(diagnostic(ar)['bulk'],900)
        x[0]*=6
        self.assertGreater(diagnostic(x)['rhat'],1.1)

    def test_degenerate(self):
        self.assertIsNone(diagnostic(np.ones((4,40)))['rhat'])
        with self.assertRaises(ValueError):
            diagnostic(np.ones((3,200)))
        with self.assertRaises(ValueError):
            diagnostic(np.full((4,50),np.nan))
        x=np.random.default_rng(78).normal(size=(4,801,3,1))
        x[2,:,2,0]+=3
        r=summarize(x,20,['H0'])['H0']
        self.assertGreater(r['max_rhat'],1.2)
        self.assertLess(r['walkers'][0]['rhat'],1.01)

    def test_matched_pair(self):
        from axon.config import PhysicsConfig
        with tempfile.TemporaryDirectory() as d:
            jobs=[job(AxonConfig(physics=PhysicsConfig(theory_engine=e),random_seed=s,cross_check=False,
                  sampler=SamplerConfig(n_steps=3,n_burn=1,n_walkers=8))) for e,s in
                  [('camb',47),('class',47),('camb',48)]]
            b=Batch(jobs,d)
            b.run(lambda *a:None)
            pairs=b.reliability['engine_pairs']
            self.assertEqual(len(pairs),1)
            self.assertEqual(pairs[0]['seed'],47)
            self.assertEqual(pairs[0]['class_id'],2)
            v=[np.loadtxt(b.path/r['directory']/'samples.csv',delimiter=',',skiprows=1)[:,0] for r in b.rows[:2]]
            self.assertAlmostEqual(pairs[0]['parameters']['H0']['W1'],np.mean(abs(np.sort(v[0])-np.sort(v[1]))))

    def test_real_batch(self):
        with tempfile.TemporaryDirectory() as d:
            jobs=[job(AxonConfig(datasets=['snia'],random_seed=i,cross_check=False,
                  sampler=SamplerConfig(n_steps=25,n_burn=5,n_walkers=8))) for i in range(4)]
            b=Batch(jobs,d)
            b.run(lambda *a:None)
            report=json.loads((b.path/'reliability.json').read_text('utf8'))
            self.assertEqual(report['groups'][0]['state'],'review')
            self.assertIn('H0',report['groups'][0]['parameters'])
            duplicate=audit(b.path,b.rows+[b.rows[0]])
            self.assertEqual(duplicate['groups'][0]['state'],'insufficient')
            path=b.path/b.rows[0]['directory']/'run.json'
            m=json.loads(path.read_text('utf8'))
            key=group_id(m)
            m['config']['physics']['theory_engine']='class'
            self.assertNotEqual(key,group_id(m))
            m['config']['physics']['theory_engine']='camb'
            m['inputs']['snia']['sha256']={}
            self.assertNotEqual(key,group_id(m))
