import tempfile,unittest,json
from pathlib import Path
import numpy as np
from axon.pipeline.precision import pack,point,load_clik
from axon.pipeline.study import study,tension,compare
from axon.pipeline.fit import cheap,maximize,pilot
from axon.config import AxonConfig,SamplerConfig
from axon.pipeline.batch import Batch,job
from axon.pipeline.runner import AxonRunner


class Interface:
    def get_lmax(self):return (30,25,-1,26,-1,-1)
    def get_has_cl(self):return (1,1,0,1,0,0)
    def get_extra_parameter_names(self):return [b'A_planck']
    def __call__(self,x):
        self.x=x
        return np.array([-1.])


class Research(unittest.TestCase):
    def test_desktop(self):
        import time
        from unittest.mock import patch
        from axon.gui.launcher import QApplication,ProfessionalMainWindow
        app=QApplication.instance() or QApplication([])
        with tempfile.TemporaryDirectory() as d,patch.object(Path,'home',return_value=Path(d)):
            w=ProfessionalMainWindow()
            w.check['bao'].setChecked(False)
            w.cross.setChecked(False)
            for k,v in dict(n_walkers=8,n_steps=6,n_burn=2).items():
                w.options[k].setValue(v)
            w.enqueue()
            w.start_batch()
            for phase in range(2):
                deadline=time.monotonic()+80
                while not w.batch_start.isEnabled() and time.monotonic()<deadline:
                    app.processEvents()
                    time.sleep(.02)
                self.assertTrue(w.study_btn.isEnabled(),w.batch_status.text())
                if phase==0:
                    with patch('axon.gui.research.references',return_value={}):
                        w.study_btn.click()
            self.assertFalse(w.study_worker.error,w.study_worker.error)
            self.assertTrue((w.study_worker.path/'AXON_Study.pdf').is_file())
            w.close()
            app.processEvents()

    def test_strict(self):
        obj=Interface()
        data=dict(TT=np.arange(31),EE=np.ones(26),TE=-np.ones(27))
        v=pack(obj,data,dict(A_planck=1.04))
        self.assertEqual(len(v),85)
        self.assertEqual(v[-1],1.04)
        self.assertEqual(v[30],30)
        with self.assertRaises(ValueError):pack(obj,data,{})
        with self.assertRaises(ValueError):pack(obj,dict(data,TT=np.zeros(30)),dict(A_planck=1.))
        with self.assertRaises(ValueError):load_clik([])

    def test_camb_vector(self):
        obj=Interface()
        m=point([obj],'LCDM',dict(H0=67.4,Om=.315,Obh2=.0224,ns=.965,As=2.1e-9,
                                   tau=.054,mnu=.06,Neff=3.046),dict(A_planck=1.))
        self.assertEqual(m['loglike'],-1.)
        self.assertGreater(obj.x[2],100)
        self.assertLess(obj.x[30],30)
        self.assertEqual(len(obj.x),85)

    def test_screen(self):
        r=AxonRunner(AxonConfig(model='CPL'))
        r.load_data()
        info=pilot(r)
        self.assertLess(info['fit']['chi2'],52.)
        self.assertLess(info['fit']['spread'],.001)
        x=np.array(info['fit']['point'])
        y=x+np.array([.5,.002,.04,-.05])
        delta=cheap(info,y)-cheap(info,x)
        exact=r.evaluate(y)-r.evaluate(x)
        forward=min(0.,delta)+min(0.,exact-delta)
        reverse=min(0.,-delta)+min(0.,-exact+delta)
        self.assertAlmostEqual(forward-reverse,exact)

    def test_report(self):
        with tempfile.TemporaryDirectory() as d:
            c=AxonConfig(output_dir=d,datasets=['snia'],sampler=SamplerConfig(n_steps=6,n_burn=2,n_walkers=8))
            b=Batch([job(c)],d)
            b.run(lambda *a:None)
            out=study(b.path,{'H0':dict(independent=True,mean=70.,sd=2.,source='synthetic control')})
            m=json.loads((out/'science.json').read_text('utf8'))[0]
            self.assertIn('H0',m['tensions'])
            self.assertNotIn('S8',m['tensions'])
            self.assertTrue((out/'AXON_Study.pdf').read_bytes().startswith(b'%PDF'))
            self.assertEqual(np.loadtxt(out/'H_1.csv',skiprows=1,delimiter=',').shape,(51,4))
            f=b.path/b.rows[0]['directory']/'samples.csv'
            lines=f.read_text().splitlines()
            f.write_text('\n'.join([lines[0]]+lines[:0:-1])+'\n')
            with self.assertRaises(ValueError):study(b.path)

    def test_compatibility(self):
        with self.assertRaises(ValueError):tension([1.,2.],dict(mean=1.,sd=.1,source='test'))
        self.assertAlmostEqual(tension(np.array([1.,3.]),dict(mean=1.,sd=1.,source='test',
                               independent=True))['signed_sigma'],1/np.sqrt(3))
        rows=[dict(identity=k,seed=i,id=i,fit=dict(AIC=i,BIC=i),unstable=False,
                   warnings=[],lnZ=float(i),lnZerr=.1) for i,k in enumerate(['a','a','b'])]
        compare(rows)
        self.assertEqual(rows[1]['relative']['delta'],1.)
        self.assertNotIn('relative',rows[2])
        self.assertNotIn('delta_BIC',rows[2])
