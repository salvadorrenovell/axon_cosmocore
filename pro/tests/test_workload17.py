import os,unittest
from pathlib import Path
from unittest.mock import patch
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
from axon.gui import resources
from axon.gui.workload_text import MESSAGES,LANGS,msg,LanguageManager
from axon.gui.launcher import QApplication,AxonLauncher

class Workload(unittest.TestCase):
    def setUp(self):
        self.addCleanup(LanguageManager.set_language,LanguageManager.current())

    def test_forecast(self):
        for row in MESSAGES.values():
            self.assertEqual(len(row.split('|')),7)
            self.assertTrue(all(row.split('|')))
        with patch.object(resources,'hardware',return_value=(1,500)),patch.object(resources.shutil,'disk_usage') as disk:
            disk.return_value.free=0
            for lang in LANGS:
                LanguageManager.set_language(lang)
                f=resources.estimate('Precision',16,100000,8,4,Path.cwd(),'unknown',rate=.02,block=4)
                self.assertEqual(f.calls,1600016)
                self.assertEqual(f.warnings,[msg(k) for k in ('limit','low','disk','long','backup')])
                self.assertIn(msg('calls'),f.text)
                self.assertIn(msg('ref'),f.text)

    def test_modes(self):
        app=QApplication.instance() or QApplication([])
        for lang in LANGS:
            l=AxonLauncher()
            l.combo_lang.setCurrentText(lang)
            l.workspace.setCurrentIndex(1)
            l.launch_main_window()
            w=l.app_window
            try:
                p=w.precision_panel
                self.assertIn(msg('quick'),p.note.text())
                p.profile.setCurrentIndex(1)
                app.processEvents()
                self.assertIn(msg('diagnose'),p.note.text())
                self.assertEqual(w.resource_profile.itemText(2),msg('profiles').split(';')[2])
                p.engine.setCurrentIndex(1)
                self.assertEqual(p.workers(),2)
            finally:
                w.close()
                w.deleteLater()
                app.processEvents()
