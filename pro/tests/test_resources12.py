import os
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from axon.gui import resources as r


class Resources(unittest.TestCase):
    def test_limits(self):
        for cpu,ram,expected in [(2,4096,1),(16,1400,1),(16,None,1),(32,32000,4),(4,16000,2)]:
            self.assertEqual(r.recommended(cpu,ram),expected)

    def test_guard(self):
        with patch.object(r,'hardware',return_value=(2,700)):
            a=r.estimate('Precision',16,100000,8,4,Path.cwd(),'unknown',rate=.02,block=4)
            self.assertEqual(a.calls,1600016)
            self.assertAlmostEqual(a.seconds,32000.32)
            self.assertGreaterEqual(len(a.warnings),3)
            with patch.object(r.QMessageBox,'question',return_value=r.QMessageBox.StandardButton.No):
                self.assertFalse(r.confirm(None,a))

    def test_resume(self):
        a=r.estimate('Precision',4,100,2,1,Path.cwd(),'unknown',block=10,remaining=10)
        self.assertEqual(a.calls,44)
        self.assertIsNone(a.seconds)
        self.assertGreater(a.minimum,4*100*3*8)

    def test_profiles_and_plots(self):
        from PyQt6.QtWidgets import QApplication
        from axon.gui.studio import ProfessionalMainWindow
        app=QApplication.instance() or QApplication([])
        with tempfile.TemporaryDirectory() as d,patch.object(Path,'home',return_value=Path(d)):
            w=ProfessionalMainWindow()
            try:
                self.assertIsNone(w.hplot.canvas)
                self.assertIsNone(w.lab_plot.canvas)
                self.assertIsNone(w.comparison.canvas)
                w.tabs.setCurrentIndex(2)
                with patch.object(r,'hardware',return_value=(8,8192)):
                    w.resource_profile.setCurrentIndex(2)
                    self.assertEqual(w.run_config().sampler.n_threads,4)
                    self.assertFalse(w.options['n_threads'].isEnabled())
                    w.resource_profile.setCurrentIndex(1)
                    self.assertEqual(w.run_config().sampler.n_threads,1)
                w.method.setCurrentIndex(1)
                self.assertIn('Dynesty',w.budget.text())
                w.method.setCurrentIndex(0)
                for i,plot in [(1,w.hplot),(4,w.lab_plot),(5,w.comparison)]:
                    w.tabs.setCurrentIndex(i)
                    self.assertTrue(plot.figure.axes)
                w.precision_button.click()
                panel=w.precision_panel
                panel.fields['steps'].setValue(1000000)
                with patch.object(r.QMessageBox,'question',return_value=r.QMessageBox.StandardButton.No):
                    panel.start.click()
                self.assertIsNone(panel.active)
            finally:
                w.close()
