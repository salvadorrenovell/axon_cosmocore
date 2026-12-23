# SPDX-License-Identifier: GPL-3.0-only
from pathlib import Path
import tempfile,unittest,os
from unittest.mock import patch
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
from axon.gui.launcher import QApplication,AxonLauncher,LanguageManager
from axon.gui.session_text import TEXT,LANGS,ui,caption,problem
from PyQt6.QtTest import QTest
import axon

ROOT=Path(__file__).resolve().parents[1]

class Release18(unittest.TestCase):
    def test_license(self):
        self.assertEqual(axon.__license__,'GPL-3.0-only')
        text=(ROOT/'LICENSE').read_text('utf8')
        self.assertIn('Version 3, 29 June 2007',text)
        self.assertIn('END OF TERMS AND CONDITIONS',text)
        for file in ('README.md','engines/class/AXON.md','axon/io/docs_gen.py'):
            source=(ROOT/file).read_text('utf8')
            self.assertIn(axon.__license__,source)
            self.assertNotRegex(source,r'\bMIT\b')

    def test_catalog(self):
        for row in list(TEXT.values())+[s.split('|') for s in (ROOT/'setup18.txt').read_text('utf8').splitlines()]:
            self.assertEqual(len(row),len(LANGS))
            self.assertTrue(all(v.strip() for v in row))
        self.assertEqual(problem(ValueError('Unrecognized input')),'Unrecognized input')

    def test_first_use(self):
        app=QApplication.instance() or QApplication([])
        self.addCleanup(LanguageManager.set_language,LanguageManager.current())
        with tempfile.TemporaryDirectory() as temp,patch.object(Path,'home',return_value=Path(temp)):
            for lang in LANGS:
                with self.subTest(lang=lang):
                    l=AxonLauncher()
                    l.combo_lang.setCurrentText(lang)
                    l.workspace.setCurrentIndex(1)
                    l.launch_main_window()
                    w=l.app_window
                    try:
                        p=w.precision_panel
                        p.data=Path(temp)/'empty'
                        p.availability()
                        self.assertEqual(p.message.text(),ui('missing'))
                        self.assertEqual(p.status.text(),caption('Revisar datos'))
                        self.assertEqual(p.pages.tabText(1),ui('log'))
                        w.experiments_button.click()
                        ex=w.experiments
                        for _ in range(250):
                            if ex.indexer is None:break
                            QTest.qWait(10)
                        self.assertIsNone(ex.indexer)
                        self.assertIn(ui('jobs'),ex.total.text())
                        self.assertIn(ui('empty'),ex.info.toPlainText())
                        self.assertEqual(ex.state.count(),4)
                        self.assertEqual(ex.query.placeholderText(),ui('find'))
                        self.assertIn(ui('light'),ex.footer.text())
                    finally:
                        w.close()
                        w.deleteLater()
                        app.processEvents()
