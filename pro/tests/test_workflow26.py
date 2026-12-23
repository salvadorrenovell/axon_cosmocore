# SPDX-License-Identifier: GPL-3.0-only
import os
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
from PyQt6.QtWidgets import QApplication
from axon.gui.launcher import LanguageManager
from axon.gui.studio import Studio
from axon.gui.workflow import tr, CAPTIONS


class Workflow(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.addCleanup(LanguageManager.set_language, LanguageManager.current())
        LanguageManager.set_language('ES')
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        home = patch.object(Path, 'home', return_value=self.root)
        home.start()
        self.addCleanup(home.stop)
        self.w = Studio()
        self.addCleanup(self.w.deleteLater)
        self.addCleanup(self.w.close)
        self.w.show()
        self.app.processEvents()

    def test_preview_not_selection(self):
        w = self.w
        w.preview.setCurrentIndex(2)
        self.assertIn(tr('off'), w.selection.text())
        self.assertNotIn('cmb', w.config().datasets)
        w.check['cmb'].setChecked(True)
        self.assertIn(tr('on'), w.selection.text())
        for box in w.check.values():
            box.setChecked(False)
        self.assertFalse(w.start.isEnabled())
        self.assertFalse(w.add_plan.isEnabled())
        w.check['bao'].setChecked(True)
        self.assertTrue(w.start.isEnabled())

    def test_invalid_then_repaired(self):
        w = self.w
        w.next_buttons[0].click()
        w.next_buttons[1].click()
        self.assertEqual(w.tabs.currentIndex(), 2)
        w.options['n_steps'].setValue(200)
        self.assertIn(tr('burn'), w.budget.text())
        self.assertFalse(w.start.isEnabled())
        w.method.setCurrentIndex(1)
        self.assertTrue(w.start.isEnabled())
        self.assertFalse(w.options['n_burn'].isVisible())
        self.assertTrue(w.options['n_live'].isVisible())
        w.method.setCurrentIndex(0)
        self.assertFalse(w.start.isEnabled())
        w.options['n_burn'].setValue(20)
        self.assertTrue(w.add_plan.isEnabled())
        self.assertFalse(w.start.toolTip())

    def test_small_viewports(self):
        w = self.w
        for width, height in [(800,540), (1024,600), (1280,760), (1600,900)]:
            w.resize(width, height)
            for i in [0,2]:
                w.tabs.setCurrentIndex(i)
                for _ in range(4):
                    self.app.processEvents()
                area = w.viewport_area
                self.assertEqual(area.horizontalScrollBar().maximum(), 0)
                self.assertEqual(area.verticalScrollBar().maximum(), 0)
                for item in ([w.next_buttons[0]] if not i else [w.start, w.cancel, w.add_plan]):
                    self.assertTrue(item.isVisible())
                    self.assertTrue(area.viewport().rect().contains(
                        item.mapTo(area.viewport(), item.rect().bottomRight())))

    def test_accessibility(self):
        w = self.w
        for field in w.options.values():
            self.assertIs(w.option_form.labelForField(field).buddy(), field)
            self.assertTrue(field.accessibleName())
        for line in CAPTIONS.values():
            self.assertEqual(len(line.split('|')), 7)
        w.precision_button.click()
        self.assertTrue(w.precision_panel.fields['steps'].accessibleName())
        w.experiments_button.click()
        self.assertTrue(w.experiments.query.accessibleName())

    def test_fit_to_exports(self):
        w = self.w
        w.tabs.setCurrentIndex(2)
        for k, v in dict(n_walkers=8, n_steps=5, n_burn=1).items():
            w.options[k].setValue(v)
        w.start.click()
        self.assertFalse(w.start.isEnabled())
        self.assertTrue(w.cancel.isEnabled())
        deadline = time.monotonic() + 30
        while not w.start.isEnabled() and time.monotonic() < deadline:
            self.app.processEvents()
            time.sleep(.02)
        self.assertEqual(w.tabs.currentIndex(), 3, w.log.toPlainText())
        self.assertEqual(w.bar.value(), 100)
        self.assertIn(tr('short'), w.review.toPlainText())
        for ext in ['PDF', 'TeX']:
            path = self.root / ('sample.' + ext.lower())
            with patch('axon.gui.studio.QFileDialog.getSaveFileName', return_value=(str(path), '')):
                w.export(ext)
            self.assertTrue(w.export_note.isVisible())
            self.assertIn(path.name, w.export_note.text())
            self.assertGreater(path.stat().st_size, 50)
        with patch('axon.gui.studio.QFileDialog.getSaveFileName', return_value=(str(self.root), '')), \
                patch('axon.gui.studio.QMessageBox.warning') as warn:
            w.export('PDF')
            warn.assert_called_once()
            self.assertTrue(w.export_note.isHidden())
