import hashlib
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
from axon.gui.catalog import common,scan


class CatalogTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.lite = dict(config=dict(model='LCDM',sampler_type='emcee',datasets=['bao'],
            physics=dict(theory_engine='camb')),status='complete',parameters=['H0','Om'],
            inputs={'bao':{'sha256':'sample'}},warnings=['Corta'],
            quantiles_16_50_84=[[65,.28],[67,.3],[69,.32]])
        ident = dict(job=dict(bounds={'H0':[60,75]},datasets={'bao':'desi'}),
                     model='wCDM',checks=[],data={'bao':'sample'})
        self.prec = dict(identity=ident,status='complete',quantiles=[[62],[66],[70]],
            fingerprint=hashlib.sha256(json.dumps(ident,sort_keys=True).encode()).hexdigest())

    def save(self,name,meta):
        folder = self.root/name
        folder.mkdir(parents=True,exist_ok=True)
        (folder/'run.json').write_text(json.dumps(meta))
        return folder

    def test_only_metadata(self):
        self.save('runs/a',self.lite)
        self.save('precision/job-x/precision-y',self.prec)
        with patch('h5py.File',side_effect=AssertionError('unexpected HDF5 read')):
            entries,errors = scan(self.root)
        self.assertEqual(errors,[])
        self.assertEqual(common(entries),['H0'])
        self.assertNotEqual(entries[0].signature,entries[1].signature)

    def test_corrupt_or_unordered(self):
        self.save('a',dict(self.prec,fingerprint='bad'))
        self.save('b',dict(self.prec,quantiles=[[1],[3],[2]]))
        self.save('c',dict(self.prec,quantiles=[[1],[2],[float('nan')]]))
        self.save('d',self.lite)
        entries,errors = scan(self.root)
        self.assertEqual((len(entries),len(errors)),(1,3))

    def test_incomplete(self):
        self.save('a',dict(self.prec,status='interrupted'))
        entries,errors = scan(self.root)
        self.assertFalse(errors)
        self.assertFalse(common(entries))

    def test_ui(self):
        from PyQt6.QtWidgets import QApplication
        from axon.gui.studio import ProfessionalMainWindow
        import time
        app = QApplication.instance() or QApplication([])
        self.save('runs/a',self.lite)
        self.save('precision/job-x/precision-y',self.prec)
        with patch.object(Path,'home',return_value=self.root.parent):
            window = ProfessionalMainWindow()
        window.experiments_button.click()
        page = window.experiments
        def wait():
            deadline = time.monotonic()+15
            while page.indexer is not None and time.monotonic()<deadline:
                app.processEvents()
                time.sleep(.005)
            self.assertIsNone(page.indexer)
        try:
            wait()
            page.reload(self.root)
            wait()
            page.choose_first()
            self.assertIsNone(window.precision_panel)
            self.assertEqual(len(page.plot.rows),2)
            self.assertIn('ATENCIÓN',page.info.toPlainText())
            page.mode.setCurrentIndex(1)
            self.assertEqual(len(page.visible),1)
            page.param.setCurrentText('Om')
            self.assertEqual(page.plot.rows[0][1][1],.3)
            page.query.setText('missing')
            self.assertEqual(page.plot.rows,[])
            page.query.clear()
            page.mode.setCurrentIndex(2)
            page.recover.click()
            self.assertIs(window.workspace.currentWidget(),window.precision_panel)
            self.assertFalse(window.precision_panel.export.isEnabled())
            window.lite_button.click()
            self.assertEqual(window.workspace.currentIndex(),0)
        finally:
            window.close()
