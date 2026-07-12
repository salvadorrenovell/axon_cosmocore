# =============================================================================
# axon/gui/launcher.py
#
# Splash Screen & Launcher
# =============================================================================

import sys
import time
from PyQt6.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QLabel, QComboBox, QPushButton, 
    QProgressBar, QFrame, QSpacerItem, QSizePolicy
)
from PyQt6.QtCore import Qt, QTimer, pyqtSignal
from PyQt6.QtGui import QIcon
import os

from axon.gui.lang import LanguageManager
from axon.gui.pipboy_window import PipBoyWindow
from axon.gui.pro_window import ProfessionalMainWindow

class AxonLauncher(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("AXON COSMOCORE - LAUNCHER")
        self.setFixedSize(600, 450)
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        
        # Main Frame with rounded corners
        self.main_frame = QFrame(self)
        self.main_frame.setGeometry(0, 0, 600, 450)
        self.main_frame.setStyleSheet("""
            QFrame {
                background-color: #0f111a;
                border: 2px solid #0053a1;
                border-radius: 15px;
                color: white;
            }
            QLabel { color: white; font-family: 'Segoe UI', sans-serif; }
            QComboBox {
                background-color: #1a1d2e;
                border: 1px solid #0053a1;
                border-radius: 5px;
                padding: 5px;
                color: white;
                font-size: 14px;
            }
            QComboBox::drop-down { border: none; }
            QPushButton {
                background-color: #0053a1;
                color: white;
                border: none;
                border-radius: 5px;
                padding: 10px;
                font-size: 16px;
                font-weight: bold;
            }
            QPushButton:hover { background-color: #0066cc; }
            QPushButton:pressed { background-color: #004080; }
            QProgressBar {
                border: 1px solid #0053a1;
                border-radius: 5px;
                text-align: center;
                color: white;
                background-color: #1a1d2e;
            }
            QProgressBar::chunk {
                background-color: #0053a1;
            }
        """)
        
        layout = QVBoxLayout(self.main_frame)
        layout.setContentsMargins(40, 40, 40, 40)
        layout.setSpacing(20)
        
        # Title
        self.lbl_title = QLabel("AXON COSMOCORE")
        self.lbl_title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_title.setStyleSheet("font-size: 32px; font-weight: bold; letter-spacing: 2px; color: #00aaff;")
        layout.addWidget(self.lbl_title)
        
        self.lbl_subtitle = QLabel("V2.0 - MULTI-INTERFACE SYSTEM")
        self.lbl_subtitle.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_subtitle.setStyleSheet("font-size: 14px; color: #888888; margin-bottom: 20px;")
        layout.addWidget(self.lbl_subtitle)
        
        # Interface Selection (Hardcoded English)
        layout.addWidget(QLabel("SELECT INTERFACE MODULE"))
        self.combo_interface = QComboBox()
        self.combo_interface.addItems([
            "NORMAL (PROFESSIONAL)",
            "RETRO (LEGACY)"
        ])
        layout.addWidget(self.combo_interface)
        
        # Language Selection (Hardcoded English)
        layout.addWidget(QLabel("SYSTEM LANGUAGE"))
        self.combo_lang = QComboBox()
        self.combo_lang.addItems(["ES", "EN", "FR", "PT", "RU", "ZH", "AR"])
        self.combo_lang.setCurrentText(LanguageManager.current())
        self.combo_lang.currentTextChanged.connect(self.change_language)
        layout.addWidget(self.combo_lang)
        
        layout.addStretch()
        
        # Loading Bar (Hidden initially)
        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        self.progress_bar.hide()
        layout.addWidget(self.progress_bar)
        
        self.lbl_status = QLabel("")
        self.lbl_status.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_status.setStyleSheet("color: #00aaff; font-size: 12px;")
        layout.addWidget(self.lbl_status)
        
        # Launch Button (Hardcoded English)
        self.btn_launch = QPushButton("INITIATE AXON COSMOCORE")
        self.btn_launch.clicked.connect(self.start_loading)
        layout.addWidget(self.btn_launch)
        
        # Timer for fake loading
        self.timer = QTimer()
        self.timer.timeout.connect(self.update_loading)
        self.loading_step = 0

    def change_language(self, lang):
        # Only update the internal language setting for the main app
        # Do NOT update the launcher UI (it must stay in English)
        LanguageManager.set_language(lang)

    def start_loading(self):
        self.btn_launch.hide()
        self.combo_interface.setEnabled(False)
        self.combo_lang.setEnabled(False)
        self.progress_bar.show()
        self.lbl_status.setText("INITIALIZING SYSTEM MODULES...")
        
        # 5 seconds approx (5000ms / 50 steps = 100ms interval)
        self.loading_step = 0
        self.timer.start(50) # Faster updates, 100 steps * 50ms = 5000ms = 5s

    def update_loading(self):
        self.loading_step += 1
        self.progress_bar.setValue(self.loading_step)
        
        if self.loading_step >= 100:
            self.timer.stop()
            self.launch_main_window()

    def launch_main_window(self):
        idx = self.combo_interface.currentIndex()
        
        # Keep reference to avoid GC
        if idx == 0: # Normal (Professional)
            self.app_window = ProfessionalMainWindow()
        else: # Retro (Legacy)
            self.app_window = PipBoyWindow()
            
        self.app_window.show()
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
    font.setFamily("Segoe UI")
    app.setFont(font)
    
    launcher = AxonLauncher()
    launcher.show()
    sys.exit(app.exec())

if __name__ == "__main__":
    launch()
