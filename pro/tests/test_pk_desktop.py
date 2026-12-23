import hashlib,json,os,tempfile,time,unittest
from unittest.mock import patch
import numpy as np
from PyQt6.QtWidgets import QApplication
from axon.gui.studio import ProfessionalMainWindow,PipBoyWindow
from axon.gui.lang import LanguageManager
from axon.gui.pk_panel import LABELS
from axon.pipeline import pk_desktop as api


class DesktopPK(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app=QApplication.instance() or QApplication([])

    def wait(self,panel):
        deadline=time.monotonic()+90
        while panel.worker is not None and time.monotonic()<deadline:
            self.app.processEvents()
            time.sleep(.01)
        self.assertIsNone(panel.worker)

    def test_profiles(self):
        for cls in (ProfessionalMainWindow,PipBoyWindow):
            w=cls()
            w.tabs.nav[7].click()
            p=w.primordial
            self.assertFalse(p.save.isEnabled())
            from types import SimpleNamespace
            p.readout(SimpleNamespace(inaxes=p.canvas.figure.axes[0],xdata=.04))
            self.assertIn('Mpc',p.reading.text())
            p.clear_readout()
            self.assertIn('max',p.reading.text())
            p.controls[0].setValue(0)
            self.assertEqual(p.reading.text(),'Δ = 0')
            np.testing.assert_array_equal(p.pk[:,1],p.pk[:,2])
            p.controls[0].setValue(-20)
            self.assertAlmostEqual(min(p.pk[:,2]/p.pk[:,1]),.8,places=3)
            p.reset.click()
            w.tabs.setCurrentIndex(1)
            w.inputs['H0'].setValue(70.)
            w.tabs.setCurrentIndex(7)
            self.assertEqual(p.job['params']['H0'],70.)
            w.close()
        self.assertTrue(all(len(v.split('|'))==17 for v in LABELS.values()))

    def test_stop(self):
        w=ProfessionalMainWindow()
        w.tabs.setCurrentIndex(7)
        p=w.primordial
        def delayed(job,stop,progress):
            for i in range(100):
                if stop():raise InterruptedError()
                time.sleep(.01)
            raise AssertionError('Cancellation missing')
        with patch.object(api,'compute',delayed):
            p.run_button.click()
            self.assertFalse(w.tabs.nav[6].isEnabled())
            p.cancel.click()
            self.wait(p)
        self.assertFalse(p.save.isEnabled())
        self.assertTrue(w.tabs.nav[6].isEnabled())
        self.assertFalse(w.tabs.nav[3].isEnabled())
        self.assertEqual(p.status.text(),p.txt[13])
        w.close()

    @unittest.skipUnless(os.getenv('AXON_SLOW'),'requires CAMB')
    def test_export(self):
        w=ProfessionalMainWindow()
        w.tabs.setCurrentIndex(7)
        p=w.primordial
        p.run_button.click()
        self.wait(p)
        self.assertTrue(p.save.isEnabled(),p.status.text())
        with tempfile.TemporaryDirectory() as d:
            for index in (1,2,3,0):
                p.view.setCurrentIndex(index)
                p.canvas.draw()
            folder=p.write(d)
            meta=json.loads((folder/'run.json').read_text('utf8'))
            self.assertEqual(meta['feature']['pk_amp'],.12)
            self.assertEqual(len(meta['sha256']),3)
            for name,digest in meta['sha256'].items():
                self.assertEqual(hashlib.sha256((folder/name).read_bytes()).hexdigest(),digest)
            dl=np.loadtxt(folder/'cmb.csv',delimiter=',',skiprows=1)
            self.assertEqual(dl.shape,(1999,7))
            for i in (1,2,3):
                self.assertGreater(abs(dl[:,i]-dl[:,i+3]).max(),0.)
            p.controls[2].setValue(.2)
            self.assertIsNone(p.dl)
            self.assertFalse(p.save.isEnabled())
            with self.assertRaises(ValueError):
                p.write(d)
        w.close()