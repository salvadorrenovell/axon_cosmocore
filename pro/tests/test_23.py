import os
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
import tempfile,time,unittest,json
from pathlib import Path
from unittest.mock import patch
import numpy as np
from axon.config import AxonConfig,SamplerConfig
from axon.core.lab import DEFAULT,validate,curve
from axon.core.dual import solve
from axon.pipeline.batch import Batch,load_plan,save_plan,job
from axon.pipeline.runner import AxonRunner


def tiny(d,n=1,**kw):
    return AxonConfig(output_dir=d,cross_check=False,datasets=['snia'],
        sampler=SamplerConfig(n_steps=6,n_burn=1,n_walkers=8,n_threads=n),**kw)


class Evolution(unittest.TestCase):
    def test_nodes(self):
        for rows in [DEFAULT[:2],DEFAULT[:-1],DEFAULT[::-1],DEFAULT+DEFAULT,
                     ((.1,-2.,-1.6,-.4,True),)+DEFAULT[1:]]:
            with self.assertRaises(ValueError):
                validate(rows)
        with self.assertRaises(ValueError):
            AxonRunner(AxonConfig(model='Lab',lab_nodes=DEFAULT,cross_check=True))
        x,y=curve(DEFAULT,{'w_node2':-.7})
        np.testing.assert_array_equal(y[x<.1],-1.)
        self.assertAlmostEqual(y[x==.4].item(),-.7)

    def test_geometry_and_lab(self):
        c=AxonConfig(model='Lab',lab_nodes=DEFAULT,cross_check=False)
        r=AxonRunner(c)
        r.load_data()
        self.assertEqual(r.names[2:],['w_node2','w_node3','w_node4'])
        ref=[67.4,.315,-1.,-1.,-1.]
        self.assertGreater(abs(r.evaluate(ref)-r.evaluate([67.4,.315,-.7,-1.,-1.])),.001)
        p=dict(H0=67.4,Om=.315)
        z=np.array([.01,.4,1.,2.])
        full=solve(AxonConfig(),p).get_background(z)
        for cfg in [AxonConfig(),c]:
            fast=solve(cfg,p,geometry_only=True).get_background(z)
            for k in ['H','DA']:
                np.testing.assert_allclose(fast[k],full[k],rtol=1.e-7)

    def test_friedmann(self):
        from scipy.integrate import quad
        from scipy.interpolate import PchipInterpolator
        c=AxonConfig(model='Lab',lab_nodes=DEFAULT,cross_check=False,mnu=0.)
        p=dict(H0=67.4,Om=.315,w_node2=-.8,w_node3=-1.2,w_node4=-.9)
        z=np.array([.05,.5,1.,2.,5.,12.])
        w=PchipInterpolator([.1,.4,.7,1.],[-1.,-.8,-1.2,-.9])
        radiation=2.47297533e-5/.674**2*(1+.2271073*c.Neff)
        def density(a):
            return np.exp(3*quad(lambda u:(1+w(max(.1,u)))/u,a,1.,points=[.1,.4,.7])[0])
        expected=67.4*np.sqrt(.315*(1+z)**3+radiation*(1+z)**4+
                              (1-.315-radiation)*np.array([density(1/(1+t)) for t in z]))
        np.testing.assert_allclose(solve(c,p).get_background(z)['H'],expected,rtol=1e-4)

    def test_processes(self):
        with tempfile.TemporaryDirectory() as d:
            a,b=[AxonRunner(tiny(d,n)).run()[0] for n in (1,2)]
            np.testing.assert_array_equal(a,b)

    def test_plan_recovery(self):
        with tempfile.TemporaryDirectory() as d:
            f=Path(d)/'data.csv'
            f.write_text('v1')
            plan=Path(d)/'plan.json'
            save_plan(plan,[job(tiny(d,snia_path=str(f))),job(tiny(d))])
            jobs=load_plan(plan,d)
            f.write_text('v2')
            with self.assertRaisesRegex(ValueError,'CSV modificado'):
                load_plan(plan,d)
            b=Batch(jobs,d)
            b.run(lambda *a:None)
            self.assertEqual([r['state'] for r in b.rows],['failed','complete'])
            self.assertIn('H0',(b.path/'summary.csv').read_text('utf-8-sig'))
            self.assertEqual(len(json.loads((b.path/'retry.json').read_text())['jobs']),1)
            b=Batch(jobs[1:]*2,d)
            b.run(lambda *a:b.cancel())
            self.assertEqual([r['state'] for r in b.rows],['cancelled','pending'])
            self.assertEqual(len(load_plan(b.path/'retry.json',d)),2)

    def test_desktop_batch(self):
        from axon.gui.launcher import QApplication,ProfessionalMainWindow
        app=QApplication.instance() or QApplication([])
        with tempfile.TemporaryDirectory() as d,patch.object(Path,'home',return_value=Path(d)):
            w=ProfessionalMainWindow()
            w.apply_lab()
            w.tabs.setCurrentIndex(2)
            for k,v in dict(n_walkers=20,n_steps=4,n_burn=1).items():
                w.options[k].setValue(v)
            w.replicas.setValue(2)
            w.enqueue()
            self.assertEqual(len(w.jobs),2)
            self.assertEqual(w.jobs[0]['config']['model'],'Lab')
            self.assertNotEqual(*[j['config']['random_seed'] for j in w.jobs])
            w.start_batch()
            deadline=time.monotonic()+80
            while not w.batch_start.isEnabled() and time.monotonic()<deadline:
                app.processEvents()
                time.sleep(.02)
            self.assertTrue(w.batch_start.isEnabled())
            rows=w.batch_worker.batch.rows
            self.assertEqual([r['state'] for r in rows],['complete']*2,rows)
            self.assertFalse((w.batch_worker.batch.path/'retry.json').exists())
            self.assertGreaterEqual(w.metric.count(),5)
            self.assertTrue(w.report_button.isEnabled())
            from PyQt6.QtWidgets import QDialog,QPlainTextEdit
            contents=[]
            with patch.object(QDialog,'exec',lambda obj:contents.append(obj.findChild(QPlainTextEdit).toPlainText())):
                w.report_button.click()
            self.assertIn('Sin diagnóstico conjunto',contents[0])
            w.close()
            app.processEvents()
