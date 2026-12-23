import os,json,subprocess,sys,tempfile,unittest
from pathlib import Path
import h5py
import numpy as np
from axon.pipeline.joint import verify_prefix,block_digest

ROOT=Path(__file__).resolve().parents[1]
# This isolated module emulates only the call interface. Never copy to a run directory.
INTERFACE="""
import numpy as np
class clik:
    def __init__(self,path):pass
    def get_lmax(self):return (30,25,-1,26,-1,-1)
    def get_extra_parameter_names(self):return [b'A_planck']
    def __call__(self,v):return np.array([-v[-1]**2])
"""


class Parallel(unittest.TestCase):
    def test_prefix(self):
        with tempfile.TemporaryDirectory() as d,h5py.File(Path(d)/'data.h5','w') as f:
            g=f.create_group('2')
            g['x']=np.zeros((2,4,1))
            g['lp']=np.zeros((2,4))
            g['keys']=np.zeros(624,dtype=np.uint32)
            g.attrs.update(pos=12,has=0,cached=0.)
            g.attrs['sha256']=block_digest(g)
            verify_prefix(f,2,2,4,1)
            with self.assertRaises(ValueError):
                verify_prefix(f,4,2,4,1)
            g['lp'][0,1]=1.
            with self.assertRaises(ValueError):
                verify_prefix(f,2,2,4,1)

    def test_guards(self):
        for args in [['--workers','0'],['--mpi'],['--mpi','--workers','2'],['--stop-file','pause']]:
            r=subprocess.run([sys.executable,str(ROOT/'axon_cli.py'),*args],capture_output=True)
            self.assertEqual(r.returncode,2)

    @unittest.skipUnless(os.getenv('AXON_SLOW'),'requires CAMB')
    def test_cli_resume(self):
        with tempfile.TemporaryDirectory() as d:
            base=Path(d)
            (base/'clik.py').write_text(INTERFACE)
            (base/'component').write_bytes(b'interface control')
            np.savetxt(base/'vector.txt',np.ones(85))
            (base/'checks.json').write_text(json.dumps([dict(vector='vector.txt',expected=-1.)]))
            job=json.loads((ROOT/'joint_example.json').read_text())
            job['params'].pop('w0')
            job.update(datasets=dict(bao='desi',snia='binned'),bounds=dict(H0=[60,75]),
                       walkers=4,steps=3,burn=0,block=1,gaussian={})
            (base/'job.json').write_text(json.dumps(job))
            def execute(label,*args,code=0):
                env=dict(os.environ,PYTHONPATH=d,OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1')
                r=subprocess.run([sys.executable,str(ROOT/'axon_cli.py'),'--precision','full',
                    '--checks','checks.json','--joint','job.json','--clik-file','component',
                    '--out',label,*args],cwd=d,env=env,capture_output=True,timeout=300)
                self.assertEqual(r.returncode,code,(r.stdout,r.stderr))
                folder=next((base/label).iterdir())
                m=json.loads((folder/'run.json').read_text('utf8'))
                print(label,m['status'],m['execution'],flush=True)
                return folder/'chain.h5',m
            (base/'pause').touch()
            a,ma=execute('paused','--workers','2','--stop-file','pause',code=75)
            self.assertEqual(ma['status'],'interrupted')
            self.assertEqual(len(ma['execution']['active']),2)
            raw=a.read_bytes()
            b,mb=execute('continued','--resume',str(a),'--workers','1')
            self.assertEqual(mb['continued_from'],1)
            self.assertEqual(a.read_bytes(),raw)
            c,mc=execute('serial')
            self.assertEqual(mb['quantiles'],mc['quantiles'])
            with h5py.File(b) as x,h5py.File(c) as y:
                self.assertEqual(x.attrs['committed'],3)
                for k in ('1','2','3'):
                    self.assertEqual(x[k].attrs['sha256'],y[k].attrs['sha256'])
                    for field in ('x','lp','keys'):
                        np.testing.assert_array_equal(x[k][field][:],y[k][field][:])