# =============================================================================
# axon/gui/pro_window.py
#
# Ventana Principal - Edición Profesional (Estilo CERN)
# =============================================================================

import os
from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QTabWidget, 
    QLabel, QGridLayout, QFrame, QPushButton, QDoubleSpinBox, 
    QTableWidget, QTableWidgetItem, QHeaderView, QTextEdit, QComboBox, QSpinBox,
    QCheckBox, QFileDialog, QDialog
)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QIcon

# Matplotlib integration
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure
import matplotlib.pyplot as plt

from axon.gui.controller import AxonController
from axon.gui.lang import LanguageManager

# Reset matplotlib params for Pro version
def reset_matplotlib_style():
    plt.style.use('default')
    plt.rcParams.update({
        'axes.facecolor': 'white',
        'figure.facecolor': 'white',
        'axes.edgecolor': '#333333',
        'axes.labelcolor': '#333333',
        'xtick.color': '#333333',
        'ytick.color': '#333333',
        'text.color': '#333333',
        'lines.color': '#0053a1',
        'grid.color': '#e0e0e0',
        'grid.linestyle': '-',
        'font.family': 'sans-serif'
    })

class ProPlotCanvas(FigureCanvas):
    """Canvas de Matplotlib estilo profesional (blanco/limpio)."""
    def __init__(self, parent=None, width=5, height=4, dpi=100):
        reset_matplotlib_style()
        self.fig = Figure(figsize=(width, height), dpi=dpi)
        self.axes = self.fig.add_subplot(111)
        super().__init__(self.fig)
        self.setParent(parent)
        self.axes.grid(True)

    def plot_hz(self, z, hz):
        """Dibuja H(z)."""
        self.axes.clear()
        self.axes.plot(z, hz, color='#0053a1', linewidth=2, label='H(z) Model')
        self.axes.set_xlabel('Redshift z')
        self.axes.set_ylabel('H(z) [km/s/Mpc]')
        self.axes.set_title('EXPANSION HISTORY')
        self.axes.legend()
        self.axes.grid(True, alpha=0.5)
        self.draw()

    def plot_triangle(self, samples, labels):
        """Dibuja un triangle plot básico."""
        self.axes.clear()
        try:
            if samples.shape[1] >= 2:
                x = samples[:, 0]
                y = samples[:, 1]
                self.axes.scatter(x, y, s=1, color='#0053a1', alpha=0.3)
                self.axes.set_xlabel(labels[0])
                self.axes.set_ylabel(labels[1])
                self.axes.set_title(f'POSTERIOR: {labels[0]} vs {labels[1]}')
            else:
                self.axes.hist(samples[:, 0], bins=30, color='#0053a1', alpha=0.7)
                self.axes.set_xlabel(labels[0])
        except Exception:
            pass
        self.axes.grid(True, alpha=0.5)
        self.draw()

class ProfessionalMainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.controller = AxonController()
        self.resize(1200, 800)
        self.setMinimumSize(1024, 768)
        
        self.load_styles()
        
        # Central Widget
        central = QWidget()
        self.setCentralWidget(central)
        main_layout = QVBoxLayout(central)
        main_layout.setContentsMargins(15, 15, 15, 15)
        main_layout.setSpacing(10)
        
        # 1. Header
        header_layout = QHBoxLayout()
        self.header_label = QLabel()
        self.header_label.setObjectName("HeaderLabel")
        header_layout.addWidget(self.header_label)
        header_layout.addStretch()
        
        # Lang Selector
        self.combo_lang = QComboBox()
        self.combo_lang.addItems(["ES", "EN", "FR", "PT", "RU", "ZH", "AR"])
        self.combo_lang.setCurrentText(LanguageManager.current())
        self.combo_lang.currentTextChanged.connect(self.change_language)
        self.combo_lang.setFixedWidth(80)
        header_layout.addWidget(self.combo_lang)
        main_layout.addLayout(header_layout)
        
        # 2. Tabs
        self.tabs = QTabWidget()
        self.tab_data = QWidget()
        self.tab_cosmo = QWidget()
        self.tab_run = QWidget()
        self.tab_results = QWidget()
        
        self.tabs.addTab(self.tab_data, "")
        self.tabs.addTab(self.tab_cosmo, "")
        self.tabs.addTab(self.tab_run, "")
        self.tabs.addTab(self.tab_results, "")
        
        main_layout.addWidget(self.tabs)
        
        # 3. Status Bar
        self.stat_bar_widget = QWidget()
        self.stat_bar_widget.setObjectName("StatBar")
        self.stat_bar_widget.setFixedHeight(30)
        stat_layout = QHBoxLayout(self.stat_bar_widget)
        stat_layout.setContentsMargins(10, 0, 10, 0)
        self.status_label = QLabel("READY", self.stat_bar_widget)
        self.status_label.setObjectName("StatusLabel")
        stat_layout.addWidget(self.status_label)
        main_layout.addWidget(self.stat_bar_widget)
        
        # Init UI
        self.init_ui()
        
        # Signals
        self.controller.on_log_message = self.update_status
        self.controller.on_progress = self.update_progress
        self.controller.on_finished = self.on_analysis_finished

    def load_styles(self):
        try:
            style_path = os.path.join(os.path.dirname(__file__), "styles_pro.qss")
            with open(style_path, "r") as f:
                self.setStyleSheet(f.read())
        except Exception as e:
            print(f"Error loading styles: {e}")

    def init_ui(self):
        self.setWindowTitle(LanguageManager.get("pro_window_title"))
        self.header_label.setText(LanguageManager.get("app_title"))
        
        self.tabs.setTabText(0, LanguageManager.get("pro_tab_data"))
        self.tabs.setTabText(1, LanguageManager.get("pro_tab_cosmo"))
        self.tabs.setTabText(2, LanguageManager.get("pro_tab_run"))
        self.tabs.setTabText(3, LanguageManager.get("pro_tab_stats"))
        
        self.setup_data_tab()
        self.setup_cosmo_tab()
        self.setup_run_tab()
        self.setup_stats_tab()

    def change_language(self, lang):
        if lang == LanguageManager.current(): return
        LanguageManager.set_language(lang)
        
        # Clear and rebuild
        self.clear_layout(self.tab_data.layout())
        self.clear_layout(self.tab_cosmo.layout())
        self.clear_layout(self.tab_run.layout())
        self.clear_layout(self.tab_results.layout())
        
        self.init_ui()
        self.controller.log(f"{LanguageManager.get('msg_config_updated')} ({lang})")

    def clear_layout(self, layout):
        if layout is None: return
        while layout.count():
            item = layout.takeAt(0)
            if item.widget(): item.widget().deleteLater()
            elif item.layout(): self.clear_layout(item.layout())

    def setup_data_tab(self):
        if self.tab_data.layout() is None: layout = QHBoxLayout(self.tab_data)
        else: layout = self.tab_data.layout()
        
        # Left Panel
        left_frame = QFrame(); left_frame.setObjectName("ProFrame")
        left_layout = QVBoxLayout(left_frame)
        left_layout.addWidget(QLabel(LanguageManager.get("lbl_available_data")))
        
        self.chk_snia = QCheckBox(LanguageManager.get("chk_snia")); self.chk_snia.setChecked(True)
        self.chk_bao = QCheckBox(LanguageManager.get("chk_bao")); self.chk_bao.setChecked(True)
        
        left_layout.addWidget(self.chk_snia)
        left_layout.addWidget(self.chk_bao)
        
        btn_custom = QPushButton(LanguageManager.get("btn_load_custom"))
        btn_custom.clicked.connect(self.load_custom_data)
        left_layout.addWidget(btn_custom)
        left_layout.addStretch()
        
        layout.addWidget(left_frame, stretch=1)
        
        # Right Panel
        right_frame = QFrame(); right_frame.setObjectName("ProFrame")
        right_layout = QVBoxLayout(right_frame)
        right_layout.addWidget(QLabel(LanguageManager.get("lbl_data_preview")))
        
        self.data_table = QTableWidget()
        if getattr(self.controller, 'snia_data', None) is not None:
             # Basic load
             df = self.controller.snia_data.head(50)
             self.data_table.setRowCount(df.shape[0])
             self.data_table.setColumnCount(df.shape[1])
             self.data_table.setHorizontalHeaderLabels(df.columns.astype(str))
             for i in range(df.shape[0]):
                 for j in range(df.shape[1]):
                     self.data_table.setItem(i, j, QTableWidgetItem(str(df.iat[i, j])))
        
        right_layout.addWidget(self.data_table)
        layout.addWidget(right_frame, stretch=2)

    def load_custom_data(self):
        fname, _ = QFileDialog.getOpenFileName(self, LanguageManager.get("msg_load_data_title"), "", "CSV Files (*.csv)")
        if fname:
            self.controller.log(f"{LanguageManager.get('msg_loading_custom')} {fname}")

    def setup_cosmo_tab(self):
        if self.tab_cosmo.layout() is None: layout = QHBoxLayout(self.tab_cosmo)
        else: layout = self.tab_cosmo.layout()
        
        left_frame = QFrame(); left_frame.setObjectName("ProFrame")
        left_layout = QVBoxLayout(left_frame)
        left_layout.addWidget(QLabel(LanguageManager.get("lbl_parameters")))
        
        grid = QGridLayout()
        self.inputs = {}
        params = [
            ("H0", "tip_h0", 67.4), ("Om", "tip_om", 0.315), ("Obh2", "tip_ob", 0.0224),
            ("Och2", "tip_oc", 0.120), ("w0", "tip_w0", -1.0), ("wa", "tip_wa", 0.0),
            ("M_nu", "tip_mnu", 0.06), ("As", "tip_as", 2.1e-9), ("ns", "tip_ns", 0.965)
        ]
        
        for i, (label, tip_key, val) in enumerate(params):
            lbl = QLabel(label)
            lbl.setToolTip(LanguageManager.get(tip_key))
            spin = QDoubleSpinBox()
            spin.setDecimals(4)
            spin.setRange(-100, 200)
            spin.setValue(val)
            spin.setAlignment(Qt.AlignmentFlag.AlignRight)
            self.inputs[label] = spin
            grid.addWidget(lbl, i, 0)
            grid.addWidget(spin, i, 1)
            
        left_layout.addLayout(grid)
        left_layout.addStretch()
        
        btn_layout = QHBoxLayout()
        btn_apply = QPushButton(LanguageManager.get("btn_apply"))
        btn_apply.clicked.connect(self.on_param_change)
        btn_layout.addWidget(btn_apply)
        left_layout.addLayout(btn_layout)
        
        layout.addWidget(left_frame, stretch=1)
        
        right_frame = QFrame(); right_frame.setObjectName("ProFrame")
        right_layout = QVBoxLayout(right_frame)
        self.plot_canvas = ProPlotCanvas(width=5, height=4)
        right_layout.addWidget(self.plot_canvas)
        layout.addWidget(right_frame, stretch=2)
        
        self.on_param_change()

    def on_param_change(self):
        self.controller.log(LanguageManager.get("msg_recalc_cosmo"))
        values = {k: v.value() for k, v in self.inputs.items()}
        self.controller.update_config(**values)
        z, hz = self.controller.calculate_hz()
        if z is not None:
            self.plot_canvas.plot_hz(z, hz)

    def setup_run_tab(self):
        if self.tab_run.layout() is None: layout = QHBoxLayout(self.tab_run)
        else: layout = self.tab_run.layout()
        
        left_frame = QFrame(); left_frame.setObjectName("ProFrame")
        left_layout = QVBoxLayout(left_frame)
        left_layout.addWidget(QLabel(LanguageManager.get("lbl_sampler_config")))
        
        self.combo_sampler = QComboBox()
        self.combo_sampler.addItems([LanguageManager.get("lbl_sampler_mcmc"), LanguageManager.get("lbl_sampler_nested")])
        left_layout.addWidget(self.combo_sampler)
        
        config_layout = QGridLayout()
        self.spin_walkers = QSpinBox(); self.spin_walkers.setRange(16, 1000); self.spin_walkers.setValue(32)
        self.spin_steps = QSpinBox(); self.spin_steps.setRange(100, 100000); self.spin_steps.setValue(1000)
        self.spin_burn = QSpinBox(); self.spin_burn.setRange(0, 5000); self.spin_burn.setValue(200)
        
        config_layout.addWidget(QLabel(LanguageManager.get("lbl_walkers")), 0, 0)
        config_layout.addWidget(self.spin_walkers, 0, 1)
        config_layout.addWidget(QLabel(LanguageManager.get("lbl_steps")), 1, 0)
        config_layout.addWidget(self.spin_steps, 1, 1)
        config_layout.addWidget(QLabel(LanguageManager.get("lbl_burnin")), 2, 0)
        config_layout.addWidget(self.spin_burn, 2, 1)
        
        left_layout.addLayout(config_layout)
        left_layout.addStretch()
        layout.addWidget(left_frame, stretch=1)
        
        right_frame = QFrame(); right_frame.setObjectName("ProFrame")
        right_layout = QVBoxLayout(right_frame)
        right_layout.addWidget(QLabel(LanguageManager.get("lbl_system_log")))
        
        self.terminal = QTextEdit()
        self.terminal.setReadOnly(True)
        right_layout.addWidget(self.terminal)
        
        self.btn_run = QPushButton(LanguageManager.get("btn_initiate"))
        self.btn_run.setFixedHeight(50)
        self.btn_run.clicked.connect(self.run_analysis)
        right_layout.addWidget(self.btn_run)
        
        layout.addWidget(right_frame, stretch=2)

    def run_analysis(self):
        sampler_type = "emcee" if self.combo_sampler.currentIndex() == 0 else "dynesty"
        n_walkers = self.spin_walkers.value()
        n_steps = self.spin_steps.value()
        n_burn = self.spin_burn.value()
        
        if sampler_type == "emcee":
             self.controller.update_config(sampler_type=sampler_type, n_walkers=n_walkers, n_steps=n_steps, n_burn=n_burn)
        else:
             n_live = max(n_walkers, 50)
             self.controller.update_config(sampler_type=sampler_type, n_live=n_live, dlogz_target=0.01)
        
        self.btn_run.setEnabled(False)
        self.terminal.clear()
        self.terminal.append(f"{LanguageManager.get('msg_initiating')} ({sampler_type.upper()})")
        self.controller.run_analysis()

    def update_status(self, msg):
        self.status_label.setText(msg)
        if hasattr(self, 'terminal'): self.terminal.append(msg)

    def update_progress(self, val, msg=""):
        if msg: self.status_label.setText(msg)
        if val >= 100:
            if hasattr(self, 'btn_run'): self.btn_run.setEnabled(True)
            if hasattr(self, 'terminal'): self.terminal.append(LanguageManager.get("msg_sequence_complete"))

    def setup_stats_tab(self):
        if self.tab_results.layout() is None: layout = QHBoxLayout(self.tab_results)
        else: layout = self.tab_results.layout()
        
        left_frame = QFrame(); left_frame.setObjectName("ProFrame")
        left_layout = QVBoxLayout(left_frame)
        left_layout.addWidget(QLabel(LanguageManager.get("lbl_constraints")))
        
        self.stats_table = QTableWidget()
        self.stats_table.setColumnCount(4)
        self.stats_table.setHorizontalHeaderLabels([
            LanguageManager.get("header_param"), LanguageManager.get("header_mean"),
            LanguageManager.get("header_std"), LanguageManager.get("header_best")
        ])
        left_layout.addWidget(self.stats_table)
        layout.addWidget(left_frame, stretch=1)
        
        right_frame = QFrame(); right_frame.setObjectName("ProFrame")
        right_layout = QVBoxLayout(right_frame)
        right_layout.addWidget(QLabel(LanguageManager.get("lbl_posteriors")))
        self.posterior_canvas = ProPlotCanvas(width=5, height=4)
        right_layout.addWidget(self.posterior_canvas)
        layout.addWidget(right_frame, stretch=1)

    def on_analysis_finished(self, results):
        if hasattr(self, 'btn_run'): self.btn_run.setEnabled(True)
        self.terminal.append(LanguageManager.get("msg_analysis_complete"))
        
        if isinstance(results, tuple):
             samples = results[0]; params = results[1]
        elif isinstance(results, dict):
             samples = results['samples']; params = results['param_names']
        else: return
        
        import numpy as np
        self.stats_table.setRowCount(len(params))
        for i, name in enumerate(params):
            chain = samples[:, i]
            mean = np.mean(chain); std = np.std(chain)
            self.stats_table.setItem(i, 0, QTableWidgetItem(name))
            self.stats_table.setItem(i, 1, QTableWidgetItem(f"{mean:.4f}"))
            self.stats_table.setItem(i, 2, QTableWidgetItem(f"± {std:.4f}"))
            
        self.posterior_canvas.plot_triangle(samples, params)
        self.tabs.setCurrentWidget(self.tab_results)
