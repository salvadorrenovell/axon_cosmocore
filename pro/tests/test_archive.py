import os,json,tempfile,unittest
from pathlib import Path
import numpy as np
from axon.pipeline.joint import blocks_for, physical, validate_design
from axon.pipeline.precision import point
from axon.data.archived import verified

ROOT=Path(__file__).resolve().parents[1]
JOB=json.loads((ROOT/'joint_archived_example.json').read_text())


class ArchiveTests(unittest.TestCase):
    @unittest.skipUnless(os.getenv('AXON_ARCHIVE'),'requires original archive')
    def test_joint_coordinates(self):
        from unittest.mock import patch
        from axon.pipeline.joint import run
        import h5py
        job=dict(JOB,datasets=dict(archive_root=os.environ['AXON_ARCHIVE']))
        def target(lk,model,p,q,blocks):
            self.assertNotIn('Ob',p)
            self.assertEqual(set(q),{'A_planck'})
            self.assertEqual(len(blocks),2)
            return dict(loglike=-.5*(p['M']**2+1e4*p['Obh2']**2))
        with tempfile.TemporaryDirectory() as d,patch('axon.pipeline.joint.point',target):
            folder=run(job,'wCDM',[object()],[dict(expected=0.,obtained=0.)],d)
            with h5py.File(folder/'chain.h5') as f:
                for group in f.values():
                    x=group['x'][:]
                    wb=x[:,:,2]*(x[:,:,0]/100)**2
                    expected=-.5*(x[:,:,4]**2+1e4*wb**2)
                    np.testing.assert_allclose(group['lp'][:],expected,atol=1e-10)

    def test_fraction(self):
        names,*_=validate_design(JOB)
        self.assertEqual(len(names),6)
        for h in (55.,74.):
            self.assertAlmostEqual(physical(dict(Ob=.05,H0=h))['Obh2'],.05*(h/100)**2)
        with self.assertRaises(ValueError):
            physical(dict(Ob=.05,Obh2=.023,H0=66.))

    def test_separation(self):
        with self.assertRaises(ValueError):
            validate_design(dict(JOB,datasets=dict(snia='plus')))
        with self.assertRaises(ValueError):
            blocks_for(dict(archive_root='.',bao='desi'))
        with tempfile.TemporaryDirectory() as d:
            (Path(d)/'data').write_bytes(b'changed')
            with self.assertRaises(ValueError):
                verified(d,'data','0'*64)

    @unittest.skipUnless(os.getenv('AXON_ARCHIVE'),'requires original archive')
    def test_archive(self):
        from audit_trajectory import Geometry
        root=os.environ['AXON_ARCHIVE']
        bao,sn=blocks_for(dict(archive_root=root))
        self.assertEqual((len(bao.z),len(sn.z)),(13,1701))
        self.assertEqual(bao.obs[8],'DV_Mpc')
        with self.assertRaises(ValueError):
            point([], 'wCDM',{}, {},blocks=[sn])
        g=Geometry(root)
        x=np.array([[67.4,.315,.05,-1.,.1,1.]])
        row=g.batch(x)[0]
        self.assertAlmostEqual(row[0]-row[3],g.prec*(.1-row[2])**2,places=6)
        x[0,4]=row[2]
        self.assertAlmostEqual(g.batch(x)[0,4],0,places=7)

    @unittest.skipUnless(os.getenv('AXON_ARCHIVE') and os.getenv('AXON_SLOW'),'requires archive + CAMB')
    def test_camb(self):
        class Receiver:
            def get_lmax(self):return (30,25,-1,26,-1,-1)
            def get_extra_parameter_names(self):return [b'A_planck']
            def __call__(self,v):return np.array([-v[-1]**2])
        blocks=blocks_for(dict(archive_root=os.environ['AXON_ARCHIVE']))
        p=physical(JOB['params'])
        def evaluate(m):
            return point([Receiver()],'wCDM',dict(p,M=m),JOB['nuisance'],blocks=blocks)
        a,b=evaluate(0.),evaluate(-.183)
        print('Archive CAMB',a,b,flush=True)
        self.assertEqual(a['loglike_by_file'],b['loglike_by_file'])
        self.assertAlmostEqual(a['geometry']['bao'],b['geometry']['bao'],places=6)
        self.assertGreater(b['geometry']['snia']-a['geometry']['snia'],1000)
        self.assertTrue(140<a['rdrag_Mpc']<155)
