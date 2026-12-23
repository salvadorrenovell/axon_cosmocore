import os
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
import tempfile
import json
from pathlib import Path
import unittest
from unittest.mock import patch
from PyQt6.QtWidgets import QApplication
from axon.gui.launcher import AxonLauncher
from axon.gui import precision_jobs as jobs


class PrecisionDesktop(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_designs(self):
        for model in jobs.MODELS:
            for joint in (False,True):
                spec = jobs.design(model,joint,{})
                self.assertEqual(len(spec['bounds']),7+len(jobs.MODELS[model]) if joint else 1)
                if joint:
                    self.assertEqual(spec['gaussian']['A_planck'],[1.,.0025])

    def test_missing_data(self):
        with tempfile.TemporaryDirectory() as d:
            base=Path(d)
            with self.assertRaises(ValueError):
                jobs.launch_spec(base,base/'out',{},'LCDM',0)
            self.assertFalse((base/'out').exists())

    def test_both_modes(self):
        with tempfile.TemporaryDirectory() as d,patch.object(Path,'home',return_value=Path(d)):
            for idx in (0,1):
                launcher=AxonLauncher()
                launcher.combo_interface.setCurrentIndex(idx)
                launcher.workspace.setCurrentIndex(1)
                launcher.launch_main_window()
                window=launcher.app_window
                panel=window.precision_panel
                self.assertEqual(window.workspace.currentIndex(),1)
                self.assertFalse(panel.resume.isEnabled())
                panel.profile.setCurrentIndex(1)
                panel.model.setCurrentText('CPL')
                panel.fields['walkers'].setValue(4)
                self.assertFalse(panel.start.isEnabled())
                panel.fields['walkers'].setValue(24)
                self.assertTrue(panel.start.isEnabled())
                window.lite_button.click()
                self.assertEqual(window.workspace.currentIndex(),0)
                window.precision_button.click()
                self.assertEqual(panel.model.currentText(),'CPL')
                window.close()

    def test_modified_identity(self):
        with tempfile.TemporaryDirectory() as d:
            base=Path(d)
            (base/'run.json').write_text(json.dumps(dict(identity={},fingerprint='tampered')))
            with self.assertRaisesRegex(ValueError,'metadatos'):
                jobs.inspect_run(base)
