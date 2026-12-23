import os
import sys
from PyQt6.QtWidgets import (QApplication,QWidget,QLabel,QPushButton,QTabBar,
    QComboBox,QVBoxLayout,QHBoxLayout,QProgressBar)
from PyQt6.QtCore import Qt,QTimer
from PyQt6.QtGui import QIcon
from .lang import LanguageManager
from .shell import Orbit,words


def __getattr__(name):
    """Preserve desktop imports without loading the scientific stack at startup."""
    if name in ('ProfessionalMainWindow','PipBoyWindow'):
        from . import studio
        return getattr(studio,name)
    raise AttributeError(name)


class AxonLauncher(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle('AXON / CosmoCore')
        self.resize(550,534)
        box=QVBoxLayout(self)
        box.setContentsMargins(32,16,32,24)
        box.setSpacing(9)
        self.orbit=Orbit(True)
        box.addWidget(self.orbit,1)
        for text,size,color in [('AXON',26,'#eef5ff'),('COSMOCORE    /    2.7 DEV',10,'#9bafca')]:
            label=QLabel(text)
            label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            label.setStyleSheet(f'font-size:{size}pt;color:{color};font-weight:600;letter-spacing:4px')
            box.addWidget(label)
        box.addSpacing(8)
        self.workspace_label=QLabel()
        box.addWidget(self.workspace_label)
        self.workspace=QTabBar()
        for name in ('Lite','Precision','Experimentos'):
            self.workspace.addTab(name)
        self.workspace.setDrawBase(False)
        self.workspace.setExpanding(True)
        box.addWidget(self.workspace)
        self.description=QLabel()
        self.description.setWordWrap(True)
        self.description.setMinimumHeight(44)
        box.addWidget(self.description)
        row=QHBoxLayout()
        box.addLayout(row)
        self.combo_interface=QComboBox()
        self.combo_interface.addItems(['PRO','RETRO'])
        self.combo_lang=QComboBox()
        self.combo_lang.addItems(['ES','EN','FR','PT','RU','ZH','AR'])
        self.combo_lang.setCurrentText(LanguageManager.current())
        self.interface_label,self.language_label=QLabel(),QLabel()
        for label,field in ((self.interface_label,self.combo_interface),(self.language_label,self.combo_lang)):
            col=QVBoxLayout()
            col.addWidget(label)
            col.addWidget(field)
            row.addLayout(col,1)
        self.progress_bar=QProgressBar()
        self.progress_bar.setRange(0,0)
        self.progress_bar.setFixedHeight(4)
        self.progress_bar.hide()
        box.addWidget(self.progress_bar)
        self.lbl_status=QLabel()
        self.lbl_status.setWordWrap(True)
        self.lbl_status.setTextFormat(Qt.TextFormat.PlainText)
        self.lbl_status.hide()
        box.addWidget(self.lbl_status)
        box.addSpacing(6)
        self.btn_launch=QPushButton()
        self.btn_launch.clicked.connect(self.start_loading)
        box.addWidget(self.btn_launch)
        self.combo_lang.currentTextChanged.connect(self.change_language)
        self.combo_interface.currentIndexChanged.connect(self.theme)
        self.workspace.currentChanged.connect(self.describe)
        self.change_language(LanguageManager.current())

    def theme(self):
        accent='#98ed94' if self.combo_interface.currentIndex() else '#68e1cf'
        self.orbit.accent=accent
        self.orbit.update()
        self.setStyleSheet("""
            QWidget {font-family:'FONT';background:#0d1929;color:#edf4ff;font-size:11pt}
            QLabel {color:#b4c6de}
            QComboBox,QTabBar::tab {background:#192c42;padding:9px;border:1px solid #354c65;border-radius:5px}
            QTabBar::tab:selected {color:ACCENT;background:#16383e;border-color:ACCENT;font-weight:600}
            QPushButton {background:ACCENT;color:#0b1b2b;font-weight:bold;padding:11px;border:2px solid transparent;border-radius:6px}
            QPushButton:hover {background:#bef4e9}
            QPushButton:focus,QComboBox:focus,QTabBar:focus {border:2px solid #ffbc76}
            QProgressBar::chunk {background:ACCENT}
        """.replace('ACCENT',accent).replace('FONT',self.face))

    def change_language(self,lang):
        LanguageManager.set_language(lang)
        from .fonts import family
        self.face=family("Segoe UI")
        self.theme()
        self.setLayoutDirection(Qt.LayoutDirection.RightToLeft if lang=='AR' else Qt.LayoutDirection.LeftToRight)
        labels=words()[1]
        self.workspace.setTabText(2,labels[0])
        for i,(label,control) in enumerate(((self.workspace_label,self.workspace),
                (self.interface_label,self.combo_interface),(self.language_label,self.combo_lang)),1):
            label.setText(labels[i])
            label.setBuddy(control)
            control.setAccessibleName(labels[i])
        self.btn_launch.setText(labels[4])
        self.describe()

    def describe(self):
        self.description.setText(words()[2][self.workspace.currentIndex()])
        self.workspace.setAccessibleDescription(self.description.text())

    def keyPressEvent(self,event):
        if event.key() in (Qt.Key.Key_Return,Qt.Key.Key_Enter):
            self.btn_launch.click()
        else:
            super().keyPressEvent(event)

    def start_loading(self):
        self.lbl_status.hide()
        self.setEnabled(False)
        self.btn_launch.setText(words()[1][5])
        self.progress_bar.show()
        QTimer.singleShot(0,self.open_selected)

    def open_selected(self):
        try:
            self.launch_main_window()
        except Exception as exc:
            self.progress_bar.hide()
            self.setEnabled(True)
            self.btn_launch.setText(words()[1][4])
            self.lbl_status.setText(f'{type(exc).__name__} · {exc}')
            self.lbl_status.show()

    def launch_main_window(self):
        from .studio import PipBoyWindow,ProfessionalMainWindow
        window=(ProfessionalMainWindow,PipBoyWindow)[self.combo_interface.currentIndex()]()
        self.app_window=window
        area=self.screen().availableGeometry()
        window.resize(min(1280,area.width()-24),min(820,area.height()-56))
        window.move(area.center()-window.rect().center())
        if LanguageManager.current()=='AR':
            window.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        index=self.workspace.currentIndex()
        if index:
            window.switch_workspace(index)
            window.modes.button(index).setChecked(True)
        window.show()
        self.close()


def launch():
    app = QApplication(sys.argv)
    
    # Set App Icon
    # Look for icon in project root (assuming we run from project root or axon is package)
    # The current file is in axon/gui/launcher.py
    # Project root is ../../
    current_dir = os.path.dirname(os.path.abspath(__file__))
    root_dir = os.path.dirname(os.path.dirname(current_dir))
    icon_path = os.path.join(root_dir, "axon_icon.png")
    
    if os.path.exists(icon_path):
        app.setWindowIcon(QIcon(icon_path))
    else:
        # Fallback if running from release folder where icon is in same dir as run_gui.py
        # If we are in library, we might need to check CWD
        cwd_icon = os.path.join(os.getcwd(), "axon_icon.png")
        if os.path.exists(cwd_icon):
            app.setWindowIcon(QIcon(cwd_icon))

    # Set app font
    font = app.font()
    from .fonts import family
    font.setFamily(family("Segoe UI"))
    app.setFont(font)
    
    launcher = AxonLauncher()
    launcher.show()
    sys.exit(app.exec())

if __name__ == "__main__":
    launch()
