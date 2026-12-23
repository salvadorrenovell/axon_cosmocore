import hashlib
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import numpy as np
import h5py
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
from axon.gui.posterior_data import read_posterior,correlations


class ExplorerTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.path = self.root/'chain.h5'
        x = np.arange(60).reshape(10,3,2).astype(float)
        self.x = x[3::2].reshape(-1,2)
        with h5py.File(self.path,'w') as f:
            f['mcmc/chain'] = x
        self.meta = dict(status='complete',inputs={'bao':{'source':'DESI'}},
            parameters=['H0','Om'],quantiles_16_50_84=np.percentile(self.x,[16,50,84],axis=0).tolist(),
            config=dict(model='LCDM',physics=dict(theory_engine='camb'),datasets=['bao'],
            sampler_type='emcee',sampler=dict(n_walkers=3,n_steps=10,n_thin=2,n_burn=2)),
            artifacts={'chain.h5':hashlib.sha256(self.path.read_bytes()).hexdigest()})
        self.write()

    def write(self):
        (self.root/'run.json').write_text(json.dumps(self.meta))

    def test_thinning(self):
        p = read_posterior(self.root)
        np.testing.assert_array_equal(p.points,self.x)
        self.assertEqual(p.traces.shape,(10,3,2))

    def test_limit(self):
        with patch('axon.gui.posterior_data.LIMIT',4):
            p = read_posterior(self.root)
            self.assertEqual(len(p.points),4)
            np.testing.assert_array_equal(p.points,read_posterior(self.root).points)
            self.assertEqual(p.count,len(self.x))

    def test_constant(self):
        x = np.array([[1.,2.,7.],[2.,1.,7.],[3.,0.,7.]])
        r = correlations(x)
        self.assertTrue(np.isnan(r[2]).all())
        self.assertAlmostEqual(r[0,1],-1.)

    def test_corruption(self):
        with h5py.File(self.path,'a') as f:
            f['mcmc/chain'][0,0,0] = 18
        with self.assertRaisesRegex(ValueError,'huella'):
            read_posterior(self.root)

    def test_bad_summary(self):
        self.meta['quantiles_16_50_84'][1][0] += .001
        self.write()
        with self.assertRaisesRegex(ValueError,'percentiles'):
            read_posterior(self.root)

    def test_nested(self):
        self.meta['config']['sampler_type']='dynesty'
        f = self.root/'samples.csv'
        np.savetxt(f,self.x,delimiter=',',header='H0,Om',comments='')
        self.meta['artifacts']={'samples.csv':hashlib.sha256(f.read_bytes()).hexdigest()}
        self.write()
        result=read_posterior(self.root)
        self.assertIsNone(result.traces)
        np.testing.assert_array_equal(result.points,self.x)
