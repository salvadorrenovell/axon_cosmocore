from pathlib import Path
import tempfile,unittest,json
import numpy as np
import h5py
from verify_chains import compare,block_digest,inspect_chains


class Compare(unittest.TestCase):
    def test_partial_final_block_and_mutation(self):
        with tempfile.TemporaryDirectory() as d:
            paths=[]
            for name in ('serial','local'):
                folder=Path(d)/name
                folder.mkdir()
                paths.append(folder/'chain.h5')
                job=dict(steps=3,walkers=4,block=2,bounds=dict(H0=[60,75]))
                meta=dict(status='complete',fingerprint='test',identity=dict(job=job),execution=dict(mode=name))
                (folder/'run.json').write_text(json.dumps(meta))
                with h5py.File(paths[-1],'w') as f:
                    f.attrs.update(committed=3,fingerprint='test')
                    for key,n in [('2',2),('3',1)]:
                        g=f.create_group(key)
                        g['x']=np.ones((n,4,1))
                        g['lp']=np.zeros((n,4))
                        g['keys']=np.zeros(624,dtype=np.uint32)
                        g.attrs.update(pos=12,has=0,cached=0.)
                        g.attrs['sha256']=block_digest(g)
            self.assertEqual(compare(*paths)['blocks'],2)
            with self.assertRaises(ValueError):
                compare(paths[0],paths[0])
            with h5py.File(paths[1],'a') as f:
                g=f['3']
                g['lp'][0,0]=np.spacing(1215.)
                g.attrs['sha256']=block_digest(g)
            detail=inspect_chains(*paths)['differences'][0]
            self.assertTrue(detail['positions_equal'] and detail['rng_equal'])
            self.assertEqual(detail['changed_lp'],1)
            self.assertEqual(detail['max_abs_lp'],np.spacing(1215.))
            with self.assertRaisesRegex(ValueError,'Divergence at block 3'):
                compare(*paths)
            with h5py.File(paths[1],'a') as f:
                g=f['3']
                g['lp'][0,0]=0
                g.attrs['pos']=13
                g.attrs['sha256']=block_digest(g)
            with self.assertRaisesRegex(ValueError,'Divergence at block 3'):
                compare(*paths)