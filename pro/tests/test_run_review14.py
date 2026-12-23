import hashlib
import json
from pathlib import Path
import tempfile
import unittest
import h5py
import numpy as np
from axon.stats.run_review import review,canonical
from axon.pipeline.joint import block_digest


class Review(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.paths=[Path(tmp.name)/str(i) for i in range(4)]
        for i,path in enumerate(self.paths):
            path.mkdir()
            self.make(i)

    def make(self,i,seed=None,model='LCDM',data='same',precision=False):
        folder=self.paths[i]
        n,w=26,4
        if seed is None:
            seed=i
        x=np.random.default_rng(i).normal(size=(n,w,2))
        x[:,:,1]=x[:,:,0]*2
        path=folder/'chain.h5'
        if precision:
            job=dict(steps=n,walkers=w,burn=4,seed=seed,block=10,bounds={'a':[-5,5],'b':[-10,10]})
            identity=dict(parameters=['a','b'],job=job,model=model,data=data)
            ref=hashlib.sha256(canonical(identity).encode()).hexdigest()
            meta=dict(identity=identity,status='complete',fingerprint=ref)
            with h5py.File(path,'w') as f:
                f.attrs.update(committed=n,fingerprint=ref)
                for k in range(0,n,10):
                    stop=min(k+10,n)
                    g=f.create_group(str(stop))
                    g['x']=x[k:stop]
                    g['keys']=np.zeros(624)
                    g['lp']=np.zeros((stop-k,w))
                    g.attrs.update(pos=2,has=0,cached=0.)
                    g.attrs['sha256']=block_digest(g)
        else:
            with h5py.File(path,'w') as f:
                f['mcmc/chain']=x
                f['mcmc/log_prob']=-x[:,:,0]**2
            cfg=dict(random_seed=seed,sampler_type='emcee',model=model,sampler=dict(n_steps=n,n_walkers=w,n_burn=4),
                     physics={},datasets=['bao'],lab_nodes=[],use_gaussian_priors=False,mnu=.06,Neff=3.046,ns=.96,Obh2=.022,As=2e-9)
            meta=dict(status='complete',config=cfg,inputs=data,parameters=['a','b'],bounds=[[-5,5],[-10,10]],
                      version='v',camb='v',emcee='v',class_version='v',numpy='v',convention='test',prior='uniform',
                      warnings=[],artifacts={'chain.h5':hashlib.sha256(path.read_bytes()).hexdigest()})
        (folder/'run.json').write_text(json.dumps(meta))

    def test_review(self):
        r=review(self.paths)
        self.assertEqual(len(r['parameters']['a']['walkers']),4)
        self.assertFalse(r['parameters']['a']['within_limits'])
        self.assertAlmostEqual(r['sources'][0]['strong_pairs'][0]['r'],1)
        json.dumps(r,allow_nan=False)

    def test_precision_blocks(self):
        for i in range(4):
            self.make(i,precision=True)
        self.assertEqual(review(self.paths)['retained'],22)
        with h5py.File(self.paths[2]/'chain.h5','a') as f:
            f['26/x'][0,0,1]=99
        with self.assertRaisesRegex(ValueError,'alterado'):
            review(self.paths)

    def test_short_selection(self):
        with self.assertRaisesRegex(ValueError,'cuatro'):
            review(self.paths[:3])

    def test_seeds(self):
        self.make(2,seed=1)
        with self.assertRaisesRegex(ValueError,'Semillas'):
            review(self.paths)

    def test_clone(self):
        import shutil
        a,b=self.paths[:2]
        shutil.copy(a/'chain.h5',b/'chain.h5')
        meta=json.loads((a/'run.json').read_bytes())
        meta['config']['random_seed']=1
        (b/'run.json').write_text(json.dumps(meta))
        with self.assertRaisesRegex(ValueError,'duplicadas'):
            review(self.paths)

    def test_models(self):
        self.make(1,model='wCDM')
        self.assertEqual(review(self.paths[:2])['table'][0]['delta'],0)
        self.make(1,model='wCDM',data='other')
        with self.assertRaisesRegex(ValueError,'datos'):
            review(self.paths[:2])

    def test_tamper(self):
        with h5py.File(self.paths[1]/'chain.h5','a') as f:
            f['mcmc/chain'][0,0,0]=99
        with self.assertRaisesRegex(ValueError,'Huella'):
            review(self.paths)

    def test_arviz_reference_odd_ties(self):
        from axon.stats.replication import diagnostic
        x=np.round(np.random.default_rng(411).normal(size=(4,65)),1)
        got=diagnostic(x)
        # arviz-stats 1.3.3, rank, bulk, tail at .05 and .95.
        np.testing.assert_allclose([got['rhat'],got['bulk'],got['tail']],
            [1.0087134678734602,306.68038961345604,308.5128953626165],rtol=1e-10)
