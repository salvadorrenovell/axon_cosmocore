# SPDX-License-Identifier: GPL-3.0-only
from pathlib import Path
import tempfile,shutil,unittest,os
from unittest.mock import patch
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
from axon.data import observations as obs,observatory as repo
from axon.data.probes import pantheon
from axon.gui import data_access as access
from axon.gui.launcher import QApplication,AxonLauncher
from axon.gui.studio import ProfessionalMainWindow

SOURCE=obs.ROOT
class OptionalData(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app=QApplication.instance() or QApplication([])

    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        self.files=self.root/'inputs'
        self.files.mkdir()
        shutil.copy2(SOURCE/'sources.json',self.root/'sources.json')
        self.enterContext(patch.object(obs,'ROOT',self.root))
        self.enterContext(patch.object(Path,'home',return_value=self.root))
        pantheon.cache_clear()
        self.addCleanup(pantheon.cache_clear)
        self.w=ProfessionalMainWindow()
        self.addCleanup(self.w.deleteLater)
        self.addCleanup(self.w.close)

    def put(self,key):
        for n in repo.groups(self.root)[key]:
            shutil.copyfile(SOURCE/n,self.files/Path(n).name)

    def test_empty(self):
        w=self.w
        self.assertEqual(w.config().datasets,[])
        self.assertFalse(w.check['snia'].isEnabled())
        self.assertFalse(w.check['bao'].isEnabled())
        w.reset()
        w.run_analysis()
        self.assertIsNone(w.worker)
        self.assertIn(access.text(2),w.log.toPlainText())
        w.tabs.setCurrentIndex(7)
        self.assertIsNotNone(w.primordial)
        w.precision_button.click()
        self.assertIs(w.workspace.currentWidget(),w.precision_panel)

    def test_partial(self):
        self.put('bao')
        access.accept(self.w,self.files)
        self.assertEqual(self.w.config().datasets,['bao'])
        self.assertEqual(len(self.w.blocks['bao'].frame),12)
        self.put('snia')
        (self.files/'sys_DS17f.txt').unlink()
        with self.assertRaises(FileNotFoundError):
            access.accept(self.w,self.files)
        self.assertEqual(self.w.config().datasets,['bao'])
        self.put('snia')
        access.accept(self.w,self.files)
        self.assertEqual(self.w.config().datasets,['snia','bao'])
        (self.files/'sys_DS17f.txt').write_bytes(b'wrong')
        with self.assertRaises(ValueError):
            access.accept(self.w,self.files)
        self.assertEqual(len(obs.load('snia').frame),40)
        second=ProfessionalMainWindow()
        self.assertEqual(second.config().datasets,['snia','bao'])
        second.close()

    def test_plus_only(self):
        self.put('plus')
        access.accept(self.w,self.files)
        self.w.sample.setCurrentIndex(1)
        self.assertEqual(self.w.config().datasets,['snia'])
        self.assertEqual(len(self.w.blocks['snia'].frame),1590)
        self.w.sample.setCurrentIndex(2)
        self.assertEqual(len(self.w.blocks['snia'].frame),1657)
        self.w.reset()
        self.assertEqual(self.w.config().datasets,[])

    def test_csv_and_failed_switch(self):
        f=self.root/'test.csv'
        f.write_text('z,mb,dmb\n0.1,18,0.2\n0.2,19,0.3\n0.3,20,0.4\n')
        with patch('axon.gui.studio.QFileDialog.getOpenFileName',return_value=(str(f),'')):
            self.w.import_csv('snia')
        self.assertEqual(self.w.config().snia_path,str(f))
        with patch('axon.gui.studio.QMessageBox.warning') as warn:
            self.w.sample.setCurrentIndex(0)
            warn.assert_called_once()
        self.assertEqual(self.w.sample.currentIndex(),3)
        self.assertEqual(self.w.config().snia_path,str(f))
        self.w.reset()
        self.assertIsNone(self.w.config().snia_path)

    def test_invalid_installed(self):
        self.put('snia')
        access.accept(self.w,self.files)
        path=next(repo.store().rglob('sys_DS17f.txt'))
        path.write_bytes(b'broken')
        self.w.reset()
        self.assertFalse(self.w.check['snia'].isEnabled())
        self.assertNotIn('snia',self.w.config().datasets)

    def test_precision_needs_only_selected_pairs(self):
        from axon.gui.precision_panel import PrecisionPanel
        job={'datasets':{'snia':'plus','bao':'desi'}}
        with self.assertRaisesRegex(ValueError,'Pantheon'):
            PrecisionPanel.check_observations(job)
        self.put('plus')
        access.accept(self.w,self.files)
        with self.assertRaisesRegex(ValueError,'desi_'):
            PrecisionPanel.check_observations(job)
        self.put('bao')
        access.accept(self.w,self.files)
        PrecisionPanel.check_observations(job)
