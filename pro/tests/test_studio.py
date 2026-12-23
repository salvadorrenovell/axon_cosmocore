import os
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
os.environ.setdefault('OMP_NUM_THREADS','1')
import json
import unittest
import tempfile
from pathlib import Path
import numpy as np
import pandas as pd
from axon.config import AxonConfig,SamplerConfig
from axon.pipeline.runner import AxonRunner,background
from axon.data.observations import load,Block


class Science(unittest.TestCase):
    def test_reference(self):
        b=background(AxonConfig(),dict(H0=67.4,Om=.315))
        self.assertAlmostEqual(b.solver.pars.omegam,.315,places=10)
        self.assertAlmostEqual(b.get_rs_drag(),147.0441,places=3)
        for k,n,chi in [('snia',40,40.03110),('bao',12,21.02233)]:
            x=load(k)
            self.assertEqual(len(x.z),n)
            self.assertAlmostEqual(-2*x.loglike(b),chi,places=3)

    def test_units(self):
        class Provider:
            def get_background(self,z):
                return dict(DA=1000*np.ones_like(z),H=299792.458/2000*np.ones_like(z))
            def get_rs_drag(self):
                return 100.
        f=pd.DataFrame(dict(z=[1]*4,observable=['DV_Mpc','DV/rd','DH/rd','DM/rd'],value=[2000,20,20,20],sigma=[1]*4))
        self.assertAlmostEqual(Block('bao',f).loglike(Provider()),0)
        f.loc[0,'value']+=2
        self.assertAlmostEqual(Block('bao',f).loglike(Provider()),-2)

    def test_reject(self):
        for frame in [dict(z=[1],dv=[2648]),dict(z=[1],value=[20],sigma=[0],observable=['DM/rd'])]:
            with self.assertRaises(ValueError):
                Block('bao',pd.DataFrame(frame))
        for kw in [dict(datasets=[]),dict(model='EDE')]:
            with self.assertRaises(ValueError):
                AxonRunner(AxonConfig(**kw))

    def test_models(self):
        for model in ['wCDM','CPL','oLCDM','w0waCDM']:
            r=AxonRunner(AxonConfig(model=model))
            r.load_data()
            x=[67.4,.315]+([0] if model=='oLCDM' else [-1]+[0]*(len(r.names)-3))
            val=r.evaluate(x)
            for i in range(2,len(x)):
                y=x.copy()
                y[i]+=.08
                self.assertGreater(abs(val-r.evaluate(y)),.001)

    def test_custom(self):
        with tempfile.TemporaryDirectory() as d:
            f=Path(d)/'data.csv'
            f.write_text('z,observable,value,sigma\n0.5,DM/rd,14,0.4\n')
            r=AxonRunner(AxonConfig(datasets=['bao'],bao_path=str(f)))
            r.load_data()
            x=r.evaluate([67.4,.315])
            f.write_text('z,observable,value,sigma\n0.5,DM/rd,18,0.4\n')
            r.load_data()
            self.assertNotEqual(x,r.evaluate([67.4,.315]))

    def test_repeat(self):
        with tempfile.TemporaryDirectory() as d:
            c=AxonConfig(output_dir=d,sampler=SamplerConfig(n_walkers=8,n_steps=5,n_burn=1))
            a,b=AxonRunner(c),AxonRunner(c)
            np.testing.assert_array_equal(a.run()[0],b.run()[0])
            self.assertNotEqual(a.path,b.path)
            self.assertTrue((a.path/'chain.h5').exists())

    @unittest.skipUnless(os.getenv('AXON_SLOW'),'AXON_SLOW=1')
    def test_nested(self):
        with tempfile.TemporaryDirectory() as d:
            r=AxonRunner(AxonConfig(output_dir=d,sampler_type='dynesty',sampler=SamplerConfig(n_live=50,dlogz_target=1.5)))
            samples,params,z=r.run()
            self.assertTrue(np.isfinite(z))
            self.assertEqual(samples.shape[1],2)
            self.assertGreater(r.summary['lnZerr'],0)
            self.assertTrue((r.path/'nested.npz').exists())

    def test_desktop(self):
        from unittest.mock import patch
        from axon.gui.launcher import QApplication,AxonLauncher
        from axon.gui.studio import generate_pdf_report,generate_latex_table
        import time
        app=QApplication.instance() or QApplication([])
        with tempfile.TemporaryDirectory() as d,patch.object(Path,'home',return_value=Path(d)):
            for idx in [0,1]:
                launcher=AxonLauncher()
                launcher.combo_interface.setCurrentIndex(idx)
                launcher.launch_main_window()
                w=launcher.app_window
                w.tabs.setCurrentIndex(2)
                for k,v in dict(n_walkers=8,n_steps=5,n_burn=1).items():
                    w.options[k].setValue(v)
                w.start.click()
                if idx:
                    w.cancel.click()
                deadline=time.monotonic()+60
                while not w.start.isEnabled() and time.monotonic()<deadline:
                    app.processEvents()
                    time.sleep(.02)
                self.assertTrue(w.start.isEnabled())
                if idx:
                    self.assertIsNotNone(w.worker.error)
                else:
                    self.assertEqual(w.tabs.currentIndex(),3,w.log.toPlainText())
                    for ext,fn in [('pdf',generate_pdf_report),('tex',generate_latex_table)]:
                        p=Path(d)/('test.'+ext)
                        fn(w.results,str(p))
                        self.assertGreater(p.stat().st_size,50)
                w.close()
                app.processEvents()
