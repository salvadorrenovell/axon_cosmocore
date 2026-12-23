import os
import unittest
from unittest.mock import patch
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
from PyQt6.QtCore import Qt
from PyQt6.QtTest import QTest
from axon.gui.launcher import QApplication,AxonLauncher,LanguageManager
from axon.gui.shell import words,TEXT


class ShellTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app=QApplication.instance() or QApplication([])

    def setUp(self):
        self.addCleanup(LanguageManager.set_language,LanguageManager.current())
        LanguageManager.set_language('ES')
        self.start=AxonLauncher()
        self.addCleanup(self.start.close)

    def open(self,index=0):
        self.start.workspace.setCurrentIndex(index)
        self.start.launch_main_window()
        w=self.start.app_window
        self.addCleanup(w.close)
        self.addCleanup(w.deleteLater)
        self.app.processEvents()
        return w

    def test_languages(self):
        for lang in TEXT:
            self.start.combo_lang.setCurrentText(lang)
            self.assertEqual(LanguageManager.current(),lang)
            self.assertEqual([len(x) for x in words()],[8,10,3])
            self.assertEqual(self.start.isRightToLeft(),lang=='AR')
            for i in range(3):
                self.start.workspace.setCurrentIndex(i)
                self.assertEqual(self.start.description.text(),words()[2][i])

    def test_small_screen(self):
        w=self.open()
        for width,height in [(800,540),(1024,600),(1280,760)]:
            w.resize(width,height)
            for _ in range(3):
                self.app.processEvents()
            self.assertEqual(w.compact_nav.isVisible(),width<1140)
            self.assertEqual(w.sidebar.isVisible(),width>=1140)
            self.assertEqual(w.viewport_area.horizontalScrollBar().maximum(),0)
            self.assertEqual(w.viewport_area.verticalScrollBar().maximum(),0)

    def test_navigation(self):
        w=self.open()
        w.resize(800,540)
        self.app.processEvents()
        w.tabs.setTabEnabled(2,False)
        self.assertFalse(w.compact_nav.model().item(2).isEnabled())
        w.compact_nav.activated.emit(2)
        self.assertEqual(w.tabs.currentIndex(),0)
        w.tabs.setTabEnabled(2,True)
        QTest.keyClick(w,Qt.Key.Key_3,Qt.KeyboardModifier.AltModifier)
        QTest.qWait(60)
        self.assertEqual(w.tabs.currentIndex(),2)
        self.assertEqual(w.compact_nav.currentIndex(),2)
        self.assertTrue(w.tabs.nav[2].isChecked())
        self.assertEqual(w.viewport_area.horizontalScrollBar().maximum(),0)
        self.assertEqual(w.viewport_area.verticalScrollBar().maximum(),0)
        w.compact_nav.setCurrentIndex(0)
        w.compact_nav.activated.emit(0)
        self.assertEqual(w.tabs.currentIndex(),0)

    def test_experiments_first(self):
        self.start.combo_interface.setCurrentIndex(1)
        w=self.open(2)
        self.assertIs(w.workspace.currentWidget(),w.experiments)
        self.assertIsNone(w.precision_panel)
        self.assertFalse(w.compact_nav.isVisible())
        w.precision_button.click()
        self.assertIs(w.workspace.currentWidget(),w.precision_panel)
        w.experiments_button.click()
        self.assertIs(w.workspace.currentWidget(),w.experiments)
        w.lite_button.click()
        self.assertEqual(w.workspace.currentIndex(),0)

    def test_recover_start(self):
        self.start.show()
        with patch.object(self.start,'launch_main_window',side_effect=ImportError('missing module')):
            self.start.btn_launch.click()
            self.app.processEvents()
            self.assertIn('missing module',self.start.lbl_status.text())
            self.assertTrue(self.start.btn_launch.isEnabled())
            self.assertFalse(self.start.progress_bar.isVisible())
