# =============================================================================
# axon/gui/pipboy_window.py
#
# Ventana Principal de Axon Cosmocore (Edición Pip-Boy - Legacy)
# =============================================================================

import sys
import os
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QTabWidget, 
    QLabel, QStackedWidget, QHBoxLayout, QGridLayout, QFileDialog,
    QCheckBox, QDialog
)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QIcon, QFontDatabase

from axon.gui.controller import AxonController
from axon.gui.widgets import PipHeader, PipFrame, StatBar, PipButton, PipDoubleSpinBox, PipPlotCanvas, PipTable, PipTerminal, QComboBox, QSpinBox
from axon.gui.lang import LanguageManager

class PipBoyWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        
        self.controller = AxonController()
        
        # Configuración de Ventana
        self.resize(1200, 800)
        self.setMinimumSize(1024, 768)
        
        # Cargar Estilos
        self.load_styles()
        
        # Widget Central
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout(central_widget)
        main_layout.setContentsMargins(10, 10, 10, 10)
        main_layout.setSpacing(10)
        
        # 1. Cabecera (Top Bar)
        header_layout = QHBoxLayout()
        self.header_label = QLabel() # Set text later
        self.header_label.setObjectName("HeaderLabel")
        self.header_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        header_layout.addWidget(self.header_label)
        
        header_layout.addStretch()
        
        # Selector de Idioma
        self.combo_lang = QComboBox()
        self.combo_lang.addItems(["ES", "EN", "FR", "PT", "RU", "ZH", "AR"])
        self.combo_lang.setCurrentText(LanguageManager.current())
        self.combo_lang.currentTextChanged.connect(self.change_language)
        self.combo_lang.setFixedWidth(80)
        header_layout.addWidget(self.combo_lang)
        
        main_layout.addLayout(header_layout)
        
        # 2. Área Principal (Tabs Pip-Boy)
        self.tabs = QTabWidget()
        self.tabs.setTabPosition(QTabWidget.TabPosition.North)
        
        # Crear contenedores de pestañas
        self.tab_data = QWidget()
        self.tab_cosmo = QWidget()
        self.tab_run = QWidget()
        self.tab_results = QWidget()
        
        self.tabs.addTab(self.tab_data, "")
        self.tabs.addTab(self.tab_cosmo, "")
        self.tabs.addTab(self.tab_run, "")
        self.tabs.addTab(self.tab_results, "")
        
        main_layout.addWidget(self.tabs)
        
        # 3. Barra de Estado (Bottom Bar)
        self.stat_bar = StatBar()
        main_layout.addWidget(self.stat_bar)
        
        # Inicializar UI
        self.init_ui()
        
        # Conectar señales del controlador
        self.controller.on_log_message = self.update_status
        self.controller.on_progress = self.update_progress
        self.controller.on_finished = self.on_analysis_finished

    def init_ui(self):
        """Inicializa o reinicializa la interfaz con el idioma actual."""
        # Textos Globales
        self.setWindowTitle(LanguageManager.get("window_title"))
        self.header_label.setText(LanguageManager.get("header_title"))
        
        self.tabs.setTabText(0, LanguageManager.get("tab_data"))
        self.tabs.setTabText(1, LanguageManager.get("tab_cosmo"))
        self.tabs.setTabText(2, LanguageManager.get("tab_run"))
        self.tabs.setTabText(3, LanguageManager.get("tab_stats"))
        
        # Construir Pestañas
        self.setup_data_tab()
        self.setup_cosmo_tab()
        self.setup_run_tab()
        self.setup_stats_tab()

    def change_language(self, lang):
        """Cambia el idioma y reconstruye la interfaz preservando el estado."""
        if lang == LanguageManager.current():
            return
            
        # 1. Guardar Estado
        state = self.save_ui_state()
        
        # 2. Cambiar Idioma
        LanguageManager.set_language(lang)
        
        # 3. Limpiar Layouts
        self.clear_layout(self.tab_data.layout())
        self.clear_layout(self.tab_cosmo.layout())
        self.clear_layout(self.tab_run.layout())
        self.clear_layout(self.tab_results.layout())
        
        # 4. Reconstruir UI
        self.init_ui()
        
        # 5. Restaurar Estado
        self.restore_ui_state(state)
        
        self.controller.log(f"{LanguageManager.get('msg_config_updated')} ({lang})")

    def save_ui_state(self):
        """Guarda el estado de los widgets interactivos."""
        state = {}
        # Data Tab
        if hasattr(self, 'chk_snia'): state['chk_snia'] = self.chk_snia.isChecked()
        if hasattr(self, 'chk_bao'): state['chk_bao'] = self.chk_bao.isChecked()
        
        # Cosmo Tab
        if hasattr(self, 'inputs'):
            state['cosmo_params'] = {k: v.value() for k, v in self.inputs.items()}
            
        # Run Tab
        if hasattr(self, 'spin_walkers'): state['n_walkers'] = self.spin_walkers.value()
        if hasattr(self, 'spin_steps'): state['n_steps'] = self.spin_steps.value()
        if hasattr(self, 'spin_burn'): state['n_burn'] = self.spin_burn.value()
        if hasattr(self, 'combo_sampler'): state['sampler_idx'] = self.combo_sampler.currentIndex()
        if hasattr(self, 'terminal'): state['log_text'] = self.terminal.toPlainText()
        
        return state

    def restore_ui_state(self, state):
        """Restaura el estado de los widgets."""
        if not state: return
        
        if 'chk_snia' in state and hasattr(self, 'chk_snia'): self.chk_snia.setChecked(state['chk_snia'])
        if 'chk_bao' in state and hasattr(self, 'chk_bao'): self.chk_bao.setChecked(state['chk_bao'])
        
        if 'cosmo_params' in state and hasattr(self, 'inputs'):
            for k, val in state['cosmo_params'].items():
                if k in self.inputs:
                    self.inputs[k].setValue(val)
                    
        if 'n_walkers' in state and hasattr(self, 'spin_walkers'): self.spin_walkers.setValue(state['n_walkers'])
        if 'n_steps' in state and hasattr(self, 'spin_steps'): self.spin_steps.setValue(state['n_steps'])
        if 'n_burn' in state and hasattr(self, 'spin_burn'): self.spin_burn.setValue(state['n_burn'])
        if 'sampler_idx' in state and hasattr(self, 'combo_sampler'): self.combo_sampler.setCurrentIndex(state['sampler_idx'])
        if 'log_text' in state and hasattr(self, 'terminal'): self.terminal.setText(state['log_text'])

    def clear_layout(self, layout):
        """Elimina recursivamente todos los widgets de un layout."""
        if layout is None: return
        while layout.count():
            item = layout.takeAt(0)
            widget = item.widget()
            if widget:
                widget.deleteLater()
            elif item.layout():
                self.clear_layout(item.layout())

    def load_styles(self):
        """Carga la hoja de estilos QSS."""
        try:
            style_path = os.path.join(os.path.dirname(__file__), "styles.qss")
            with open(style_path, "r") as f:
                self.setStyleSheet(f.read())
        except Exception as e:
            print(f"Error cargando estilos: {e}")

    def setup_data_tab(self):
        """Pestaña de Datos Observacionales."""
        if self.tab_data.layout() is None:
            layout = QHBoxLayout(self.tab_data)
        else:
            layout = self.tab_data.layout()
            
        # Panel Izquierdo
        left_frame = PipFrame()
        left_layout = QVBoxLayout(left_frame)
        left_layout.addWidget(PipHeader(LanguageManager.get("lbl_available_data")))
        
        self.chk_snia = QCheckBox(LanguageManager.get("chk_snia"))
        self.chk_snia.setChecked(True)
        self.chk_snia.setStyleSheet("QCheckBox { color: #1eff00; font-family: 'Consolas'; font-size: 14px; }")
        
        self.chk_bao = QCheckBox(LanguageManager.get("chk_bao"))
        self.chk_bao.setChecked(True)
        self.chk_bao.setStyleSheet("QCheckBox { color: #1eff00; font-family: 'Consolas'; font-size: 14px; }")
        
        left_layout.addWidget(self.chk_snia)
        left_layout.addWidget(self.chk_bao)
        
        self.btn_custom_data = PipButton(LanguageManager.get("btn_load_custom"))
        self.btn_custom_data.clicked.connect(self.load_custom_data)
        left_layout.addWidget(self.btn_custom_data)
        
        left_layout.addStretch()
        layout.addWidget(left_frame, stretch=1)
        
        # Panel Derecho
        right_frame = PipFrame()
        right_layout = QVBoxLayout(right_frame)
        right_layout.addWidget(PipHeader(LanguageManager.get("lbl_data_preview")))
        
        self.data_table = PipTable()
        if getattr(self.controller, 'snia_data', None) is not None:
             self.data_table.load_dataframe(self.controller.snia_data.head(50))
             
        right_layout.addWidget(self.data_table)
        layout.addWidget(right_frame, stretch=2)

    def load_custom_data(self):
        fname, _ = QFileDialog.getOpenFileName(self, LanguageManager.get("msg_load_data_title"), "", "CSV Files (*.csv);;All Files (*)")
        if fname:
            self.controller.log(f"{LanguageManager.get('msg_loading_custom')} {fname}")
            self.controller.log(LanguageManager.get("msg_custom_feature"))

    def setup_cosmo_tab(self):
        """Pestaña de Cosmología."""
        if self.tab_cosmo.layout() is None:
            layout = QHBoxLayout(self.tab_cosmo)
        else:
            layout = self.tab_cosmo.layout()
        
        # Panel Izquierdo
        left_frame = PipFrame()
        left_layout = QVBoxLayout(left_frame)
        left_layout.addWidget(PipHeader(LanguageManager.get("lbl_parameters")))
        
        grid = QGridLayout()
        self.inputs = {}
        
        params = [
            ("H0", "tip_h0", 67.4),
            ("Om", "tip_om", 0.315),
            ("Obh2", "tip_ob", 0.0224),
            ("Och2", "tip_oc", 0.120),
            ("w0", "tip_w0", -1.0),
            ("wa", "tip_wa", 0.0),
            ("M_nu", "tip_mnu", 0.06),
            ("As", "tip_as", 2.1e-9),
            ("ns", "tip_ns", 0.965)
        ]
        
        row = 0
        for label, tip_key, val in params:
            lbl = QLabel(label)
            tip = LanguageManager.get(tip_key)
            lbl.setToolTip(tip)
            
            spin = PipDoubleSpinBox()
            spin.setValue(val)
            spin.setToolTip(tip)
            
            self.inputs[label] = spin
            
            grid.addWidget(lbl, row, 0)
            grid.addWidget(spin, row, 1)
            row += 1
            
        left_layout.addLayout(grid)
        left_layout.addStretch()
        
        btn_layout = QHBoxLayout()
        btn_load = PipButton(LanguageManager.get("btn_load_config"))
        btn_load.clicked.connect(self.load_config_file)
        
        btn_apply = PipButton(LanguageManager.get("btn_apply"))
        btn_apply.clicked.connect(self.on_param_change)
        
        btn_layout.addWidget(btn_load)
        btn_layout.addWidget(btn_apply)
        left_layout.addLayout(btn_layout)
        
        btn_adv = PipButton(LanguageManager.get("btn_advanced"))
        btn_adv.clicked.connect(self.open_advanced_settings)
        left_layout.addWidget(btn_adv)
        
        layout.addWidget(left_frame, stretch=1)
        
        # Panel Derecho
        right_frame = PipFrame()
        right_layout = QVBoxLayout(right_frame)
        right_layout.addWidget(PipHeader(LanguageManager.get("lbl_expansion")))
        
        self.plot_canvas = PipPlotCanvas(width=5, height=4)
        right_layout.addWidget(self.plot_canvas, stretch=1)
        layout.addWidget(right_frame, stretch=2)
        
        self.on_param_change()

    def open_advanced_settings(self):
        try:
            dlg = QDialog(self)
            dlg.setWindowTitle(LanguageManager.get("btn_advanced"))
            if self.styleSheet():
                dlg.setStyleSheet(self.styleSheet()) 
            else:
                dlg.setStyleSheet("background-color: #000000; color: #33ff00;")
                
            layout = QVBoxLayout(dlg)
            layout.addWidget(PipHeader(LanguageManager.get("lbl_priors_config")))
            
            desc = QLabel(LanguageManager.get("lbl_priors_desc"))
            desc.setWordWrap(True)
            layout.addWidget(desc)
            
            btn_ok = PipButton(LanguageManager.get("btn_ok"))
            btn_ok.clicked.connect(dlg.accept)
            layout.addWidget(btn_ok)
            
            dlg.exec()
        except Exception as e:
            self.controller.error(f"Error opening advanced settings: {e}")

    def load_config_file(self):
        fname, _ = QFileDialog.getOpenFileName(self, LanguageManager.get("msg_load_config_title"), "", "Config Files (*.yaml *.ini);;All Files (*)")
        if fname:
            self.controller.log(f"{LanguageManager.get('msg_loading_config')} {fname}")

    def on_param_change(self):
        self.controller.log(LanguageManager.get("msg_recalc_cosmo"))
        values = {k: v.value() for k, v in self.inputs.items()}
        self.controller.update_config(**values)
        
        z, hz = self.controller.calculate_hz()
        if z is not None:
            self.plot_canvas.plot_hz(z, hz)
            self.controller.log(LanguageManager.get("msg_plot_updated"))
        else:
            self.controller.error(LanguageManager.get("err_plot_failed"))

    def setup_stats_tab(self):
        """Pestaña de Resultados Estadísticos."""
        if self.tab_results.layout() is None:
            layout = QHBoxLayout(self.tab_results)
        else:
            layout = self.tab_results.layout()
        
        # Panel Izquierdo
        left_frame = PipFrame()
        left_layout = QVBoxLayout(left_frame)
        left_layout.addWidget(PipHeader(LanguageManager.get("lbl_constraints")))
        
        self.stats_table = PipTable()
        self.stats_table.setColumnCount(4)
        self.stats_table.setHorizontalHeaderLabels([
            LanguageManager.get("header_param"),
            LanguageManager.get("header_mean"),
            LanguageManager.get("header_std"),
            LanguageManager.get("header_best")
        ])
        left_layout.addWidget(self.stats_table)
        
        btn_layout = QHBoxLayout()
        btn_export = PipButton(LanguageManager.get("btn_export_pdf"))
        btn_export.clicked.connect(self.export_report_pdf)
        btn_layout.addWidget(btn_export)
        
        btn_export_tex = PipButton(LanguageManager.get("btn_export_tex"))
        btn_export_tex.clicked.connect(self.export_report_tex)
        btn_layout.addWidget(btn_export_tex)
        
        left_layout.addLayout(btn_layout)
        layout.addWidget(left_frame, stretch=1)
        
        # Panel Derecho
        right_frame = PipFrame()
        right_layout = QVBoxLayout(right_frame)
        right_layout.addWidget(PipHeader(LanguageManager.get("lbl_posteriors")))
        
        self.posterior_canvas = PipPlotCanvas(width=5, height=4)
        right_layout.addWidget(self.posterior_canvas)
        layout.addWidget(right_frame, stretch=1)

    def export_report_pdf(self):
        if not self.controller.results:
            self.controller.error(LanguageManager.get("err_no_results"))
            return
            
        fname, _ = QFileDialog.getSaveFileName(self, LanguageManager.get("msg_save_report_title"), "Axon_Report.pdf", "PDF Files (*.pdf)")
        if fname:
            try:
                from axon.io.export import generate_pdf_report
                self.controller.log(f"{LanguageManager.get('msg_exporting_pdf')} {fname}")
                generate_pdf_report(self.controller.results, fname)
                self.controller.log(LanguageManager.get("msg_pdf_generated"))
            except Exception as e:
                self.controller.error(f"{LanguageManager.get('err_export_failed')} {e}")

    def export_report_tex(self):
        if not self.controller.results:
            self.controller.error(LanguageManager.get("err_no_results"))
            return
            
        fname, _ = QFileDialog.getSaveFileName(self, LanguageManager.get("msg_save_latex_title"), "Axon_Table.tex", "LaTeX Files (*.tex)")
        if fname:
            try:
                from axon.io.export import generate_latex_table
                self.controller.log(f"{LanguageManager.get('msg_exporting_tex')} {fname}")
                generate_latex_table(self.controller.results, fname)
                self.controller.log(LanguageManager.get("msg_tex_generated"))
            except Exception as e:
                self.controller.error(f"{LanguageManager.get('err_export_failed')} {e}")

    def on_analysis_finished(self, results):
        if hasattr(self, 'btn_run'): self.btn_run.setEnabled(True)
        self.terminal.append_log(LanguageManager.get("msg_analysis_complete"))
        self.terminal.append_log(LanguageManager.get("msg_updating_stats"))
        
        if isinstance(results, tuple):
             samples = results[0]
             params = results[1]
             lnZ = results[2] if len(results) > 2 else None
        elif isinstance(results, dict):
             samples = results['samples']
             params = results['param_names']
             lnZ = results.get('lnZ')
        else:
             return
        
        import numpy as np
        from PyQt6.QtWidgets import QTableWidgetItem
        
        self.stats_table.setRowCount(len(params))
        means = {}
        stds = {}
        
        for i, name in enumerate(params):
            chain = samples[:, i]
            mean = np.mean(chain)
            std = np.std(chain)
            
            means[name] = mean
            stds[name] = std
            
            item_name = QTableWidgetItem(name)
            item_mean = QTableWidgetItem(f"{mean:.4f}")
            item_std = QTableWidgetItem(f"± {std:.4f}")
            
            self.stats_table.setItem(i, 0, item_name)
            self.stats_table.setItem(i, 1, item_mean)
            self.stats_table.setItem(i, 2, item_std)

        if "H0" in means:
            h0_val = means["H0"]
            h0_err = stds["H0"]
            sigma_p = np.sqrt(h0_err**2 + 0.5**2)
            tension_p = abs(h0_val - 67.4) / sigma_p
            sigma_s = np.sqrt(h0_err**2 + 1.04**2)
            tension_s = abs(h0_val - 73.04) / sigma_s
            
            self.terminal.append_log(LanguageManager.get("msg_hubble_tension"))
            self.terminal.append_log(f"H0 = {h0_val:.2f} +/- {h0_err:.2f}")
            self.terminal.append_log(f"vs Planck (67.4): {tension_p:.2f} sigma")
            self.terminal.append_log(f"vs SH0ES (73.0):  {tension_s:.2f} sigma")
            
            if lnZ is not None:
                self.terminal.append_log(LanguageManager.get("msg_model_comparison"))
                self.terminal.append_log(f"{LanguageManager.get('msg_evidence')} {lnZ:.2f}")

        self.posterior_canvas.plot_triangle(samples, params)
        self.tabs.setCurrentWidget(self.tab_results)

    def setup_run_tab(self):
        if self.tab_run.layout() is None:
            layout = QHBoxLayout(self.tab_run)
        else:
            layout = self.tab_run.layout()
        
        # Panel Izquierdo
        left_frame = PipFrame()
        left_layout = QVBoxLayout(left_frame)
        left_layout.addWidget(PipHeader(LanguageManager.get("lbl_sampler_config")))
        
        left_layout.addWidget(PipHeader(LanguageManager.get("lbl_sampler_type")))
        self.combo_sampler = QComboBox()
        self.combo_sampler.addItems([
            LanguageManager.get("lbl_sampler_mcmc"), 
            LanguageManager.get("lbl_sampler_nested")
        ])
        self.combo_sampler.setStyleSheet("background-color: #0d1f0d; color: #1eff00; border: 1px solid #1eff00; padding: 5px;")
        left_layout.addWidget(self.combo_sampler)
        
        config_layout = QGridLayout()
        
        self.spin_walkers = QSpinBox()
        self.spin_walkers.setRange(16, 1000)
        self.spin_walkers.setValue(32)
        config_layout.addWidget(QLabel(LanguageManager.get("lbl_walkers")), 0, 0)
        config_layout.addWidget(self.spin_walkers, 0, 1)
        
        self.spin_steps = QSpinBox()
        self.spin_steps.setRange(100, 100000)
        self.spin_steps.setValue(1000)
        config_layout.addWidget(QLabel(LanguageManager.get("lbl_steps")), 1, 0)
        config_layout.addWidget(self.spin_steps, 1, 1)
        
        self.spin_burn = QSpinBox()
        self.spin_burn.setRange(0, 5000)
        self.spin_burn.setValue(200)
        config_layout.addWidget(QLabel(LanguageManager.get("lbl_burnin")), 2, 0)
        config_layout.addWidget(self.spin_burn, 2, 1)
        
        left_layout.addLayout(config_layout)
        left_layout.addStretch()
        layout.addWidget(left_frame, stretch=1)
        
        # Panel Derecho
        right_frame = PipFrame()
        right_layout = QVBoxLayout(right_frame)
        right_layout.addWidget(PipHeader(LanguageManager.get("lbl_system_log")))
        
        self.terminal = PipTerminal()
        right_layout.addWidget(self.terminal)
        
        self.btn_run = PipButton(LanguageManager.get("btn_initiate"))
        self.btn_run.clicked.connect(self.run_analysis)
        self.btn_run.setFixedHeight(60)
        self.btn_run.setStyleSheet("font-size: 18px; border: 3px double #1eff00;")
        right_layout.addWidget(self.btn_run)
        
        layout.addWidget(right_frame, stretch=2)

    def run_analysis(self):
        index = self.combo_sampler.currentIndex()
        if index == 0:
            sampler_type = "emcee"
        else:
            sampler_type = "dynesty"
        
        n_walkers = self.spin_walkers.value()
        n_steps = self.spin_steps.value()
        n_burn = self.spin_burn.value()
        
        if sampler_type == "emcee":
             self.controller.update_config(
                 sampler_type=sampler_type,
                 n_walkers=n_walkers,
                 n_steps=n_steps,
                 n_burn=n_burn
             )
        else:
             n_live = max(n_walkers, 50)
             self.controller.update_config(
                 sampler_type=sampler_type,
                 n_live=n_live, 
                 dlogz_target=0.01 
             )
        
        self.btn_run.setEnabled(False)
        self.terminal.clear_log()
        self.terminal.append_log(f"{LanguageManager.get('msg_initiating')} ({sampler_type.upper()})")
        
        self.controller.run_analysis()

    def update_status(self, msg):
        self.stat_bar.set_status(msg)
        if hasattr(self, 'terminal'):
            self.terminal.append_log(msg)
            
    def update_progress(self, val, msg=""):
        if msg:
            self.stat_bar.set_status(msg)
        if val >= 100:
            if hasattr(self, 'btn_run'): self.btn_run.setEnabled(True)
            if hasattr(self, 'terminal'): self.terminal.append_log(LanguageManager.get("msg_sequence_complete"))
