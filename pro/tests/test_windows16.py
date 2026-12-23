import os,unittest
os.environ.setdefault("QT_QPA_PLATFORM","offscreen")
from axon.gui.launcher import AxonLauncher,QApplication,LanguageManager
from axon.gui.panel_text import CATALOG,LANGS,ROWS
from PyQt6.QtWidgets import QPushButton,QTableWidget,QTableWidgetItem

class Desktop16(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app=QApplication.instance() or QApplication([])

    def test_dictionary(self):
        self.assertEqual(len(CATALOG),len(ROWS)+1)
        for key,row in CATALOG.items():
            self.assertEqual(len(row),len(LANGS),key)
            self.assertTrue(all(v.strip() for v in row))

    def test_workspaces(self):
        self.addCleanup(LanguageManager.set_language,LanguageManager.current())
        for i,lang in enumerate(LANGS):
            with self.subTest(lang=lang):
                l=AxonLauncher()
                l.combo_lang.setCurrentText(lang)
                l.combo_interface.setCurrentIndex(i%2)
                l.launch_main_window()
                w=l.app_window
                try:
                    for button in (w.experiments_button,w.precision_button,w.lite_button):
                        button.click()
                        self.app.processEvents()
                    texts=[b.text() for b in w.findChildren(QPushButton)]
                    for key in ('Estimar coste','Guardar plan','Aplicar al análisis','Elegir carpeta…','Abrir cadena…'):
                        self.assertIn(CATALOG[key][i],texts)
                    self.assertEqual(w.precision_panel.ranges.horizontalHeaderItem(0).text(),CATALOG['Parámetro'][i])
                    if lang!='ES':
                        table=QTableWidget(1,1)
                        table.setItem(0,0,QTableWidgetItem('Guardar'))
                        w.panel_text.apply(table)
                        self.assertEqual(table.item(0,0).text(),'Guardar')
                finally:
                    w.close()
                    w.deleteLater()
                    self.app.processEvents()
