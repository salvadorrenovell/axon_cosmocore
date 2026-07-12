# =============================================================================
# axon/gui/controller.py
#
# Controlador Principal (MVC Pattern)
# Actúa como intermediario entre la interfaz gráfica (View) y el motor científico (Model).
#
# Responsabilidades:
# 1. Gestionar el estado global de la aplicación.
# 2. Orquestar la carga de datos y configuración de pipelines.
# 3. Lanzar cálculos en hilos separados (vía Workers) para no congelar la UI.
# 4. Procesar resultados y prepararlos para visualización.
# =============================================================================

from __future__ import annotations
import os
import threading
from typing import Optional, Dict, Any, List

from PyQt6.QtCore import QThread, pyqtSignal, QObject

from axon.config import AxonConfig, SamplerConfig
from axon.pipeline.runner import AxonRunner
from axon.data.loader import normalize_snia_data, normalize_bao_data
from axon.gui.lang import LanguageManager

class AnalysisWorker(QThread):
    """
    Worker Thread para ejecutar el análisis MCMC sin congelar la GUI.
    """
    finished = pyqtSignal(object)  # Emite (flat_samples, param_names, lnZ?)
    log = pyqtSignal(str)
    progress = pyqtSignal(float, str) # (percent, status_message)
    error = pyqtSignal(str)

    def __init__(self, runner: AxonRunner):
        super().__init__()
        self.runner = runner

    def run(self):
        try:
            self.log.emit(LanguageManager.get("msg_worker_start"))
            
            # Callback interno para redirigir progreso a la señal Qt
            def progress_cb(percent, msg):
                self.progress.emit(percent, msg)
                
            # Llamar al método correcto run()
            results = self.runner.run(progress_callback=progress_cb)
            self.finished.emit(results)
        except Exception as e:
            import traceback
            self.error.emit(f"{LanguageManager.get('err_worker_failed')} {e}\n{traceback.format_exc()}")

class AxonController(QObject):
    """
    Controlador central de la aplicación Axon Cosmocore.
    """
    # Señales para comunicar con la UI (si usáramos QObject, pero aquí usamos callbacks directos o señales)
    # Por simplicidad mantenemos callbacks, pero el worker usará señales internas.
    
    def __init__(self):
        super().__init__()
        self.config = AxonConfig()
        self.runner: Optional[AxonRunner] = None
        self.results: Dict[str, Any] = {}
        self.is_running = False
        
        # Estado de datos
        self.snia_data = None
        self.bao_data = None
        
        # Callbacks para notificar a la UI (observer pattern simplificado)
        self.on_log_message = lambda msg: None
        self.on_progress = lambda percent, msg="": None # Updated signature
        self.on_finished = lambda results: None
        self.on_error = lambda error: None
        
        # Cargar datos por defecto al inicio
        self._load_default_data()

    def _load_default_data(self):
        """Carga los datasets incluidos en el paquete."""
        import os
        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        data_dir = os.path.join(base_dir, "data")
        
        # 1. Pantheon+
        snia_path = os.path.join(data_dir, "pantheon_plus.csv")
        if os.path.exists(snia_path):
            self.load_snia_data(snia_path, {'z': 'zcmb', 'mb': 'mb', 'dmb': 'dmb'})
            print(f"[CONTROLLER] {LanguageManager.get('msg_data_loaded')}")
        
        # 2. BAO SDSS
        bao_path = os.path.join(data_dir, "bao_sdss.csv")
        if os.path.exists(bao_path):
            # Cargar genérico, el runner se encarga de la lógica fina
            self.load_bao_data(bao_path, {'z': 'z', 'hz': 'dh_over_rs', 'err_hz': 'dm_over_rs'}) 
            print(f"[CONTROLLER] {LanguageManager.get('msg_data_loaded')}")

    # ── Gestión de Datos ──────────────────────────────────────────────────────
    
    def load_snia_data(self, file_path: str, mapping: Dict[str, str]):
        """Carga y normaliza datos de Supernovas."""
        import pandas as pd
        try:
            df_raw = pd.read_csv(file_path)
            # Guardamos el path para pasárselo al Runner luego
            if "snia" not in self.config.datasets:
                self.config.datasets.append("snia")
            # self.snia_data = normalize_snia_data(df_raw, mapping) # Ya no normalizamos aquí, dejamos que Likelihood lo haga
            self.log(f"✅ {LanguageManager.get('msg_data_detected')} {file_path}")
            return True
        except Exception as e:
            self.error(f"{LanguageManager.get('err_data_load')} {e}")
            return False

    def load_bao_data(self, file_path: str, mapping: Dict[str, str]):
        """Carga y normaliza datos BAO."""
        import pandas as pd
        try:
            # self.bao_data = normalize_bao_data(df_raw, mapping)
            if "bao" not in self.config.datasets:
                self.config.datasets.append("bao")
            self.log(f"✅ {LanguageManager.get('msg_data_detected')} {file_path}")
            return True
        except Exception as e:
            self.error(f"{LanguageManager.get('err_data_load')} {e}")
            return False

    # ── Configuración y Ejecución ─────────────────────────────────────────────

    def run_analysis(self):
        """
        Lanza el análisis en un hilo separado.
        """
        if self.is_running:
            self.log(f"⚠️ {LanguageManager.get('warn_analysis_running')}")
            return

        self.log(f"🚀 {LanguageManager.get('msg_analysis_start')}")
        self.is_running = True
        
        # 1. Configurar Runner
        # Asegurar que datasets no estén duplicados
        from dataclasses import replace
        new_datasets = list(set(self.config.datasets))
        self.config = replace(self.config, datasets=new_datasets)
        
        # Configurar sampler type basado en lo que diga la UI (o por defecto emcee)
        # Esto debería venir de update_config, pero por seguridad:
        # self.config.sampler_type se setea en update_config
        
        self.runner = AxonRunner(self.config)
        
        # 2. Crear Worker
        self.worker = AnalysisWorker(self.runner)
        
        # 3. Conectar señales
        self.worker.log.connect(self.log)
        self.worker.error.connect(self.error)
        self.worker.progress.connect(self._on_worker_progress)
        self.worker.finished.connect(self._on_worker_finished)
        self.worker.finished.connect(self.worker.deleteLater)
        
        # 4. Iniciar
        self.worker.start()

    def _on_worker_progress(self, percent, msg):
        """Callback interno de progreso."""
        if self.on_progress:
            self.on_progress(percent, msg)

    def _on_worker_finished(self, results_tuple):
        """Callback interno cuando termina el hilo."""
        lnZ = None
        if len(results_tuple) == 3:
            flat_samples, param_names, lnZ = results_tuple
        else:
            flat_samples, param_names = results_tuple
            
        self.is_running = False
        self.log(f"✅ {LanguageManager.get('msg_analysis_done')}")
        
        # Empaquetar resultados
        results = {
            "samples": flat_samples,
            "param_names": param_names
        }
        if lnZ is not None:
            results["lnZ"] = lnZ
            
        self.results = results
        
        if self.on_finished:
            self.on_finished(results)

    # ── Utilidades ────────────────────────────────────────────────────────────

    def log(self, msg: str):
        print(f"[AXON] {msg}")
        if self.on_log_message:
            self.on_log_message(msg)

    def error(self, msg: str):
        print(f"[ERROR] {msg}")
        if self.on_error:
            self.on_error(msg)
            

    def calculate_hz(self):
        """Calcula H(z) teórico para la GUI usando BoltzmannCode."""
        try:
            from axon.core.boltzmann import BoltzmannCode
            import numpy as np
            
            # Usar parámetros actuales o defaults
            params = {
                'H0': 67.4,
                'Om': 0.315,
                'Obh2': 0.0224,
                'Och2': 0.120,
                'w': -1.0,
                'wa': 0.0
            }
            
            bz = BoltzmannCode()
            bz.set_params(params)
            
            z = np.linspace(0, 2.5, 100)
            res = bz.get_background(z)
            return z, res['H']
        except Exception as e:
            self.error(f"{LanguageManager.get('err_hz_calc')} {e}")
            return None, None

    def update_config(self, **kwargs):
        """Actualiza la configuración global."""
        # dataclasses.replace crea una nueva instancia
        from dataclasses import replace
        
        # Filtramos kwargs para separar AxonConfig vs SamplerConfig
        axon_keys = {}
        sampler_keys = {}
        
        for k, v in kwargs.items():
            if hasattr(self.config, k):
                axon_keys[k] = v
            elif hasattr(self.config.sampler, k):
                sampler_keys[k] = v
        
        # Actualizar SamplerConfig primero si es necesario
        new_sampler = self.config.sampler
        if sampler_keys:
            new_sampler = replace(self.config.sampler, **sampler_keys)
            
        # Actualizar AxonConfig
        # Incluimos el nuevo sampler si cambió o si hay cambios en AxonConfig
        if sampler_keys or axon_keys:
            self.config = replace(self.config, sampler=new_sampler, **axon_keys)
            
        self.log(f"⚙️ {LanguageManager.get('msg_config_updated')}")

    # ── Helpers de UI ─────────────────────────────────────────────────────────

    def log(self, message: str):
        """Envía mensajes al log de la UI."""
        print(f"[CONTROLLER] {message}")
        if self.on_log_message:
            self.on_log_message(message)

    def error(self, message: str):
        """Envía errores a la UI."""
        print(f"[ERROR] {message}")
        if self.on_error:
            self.on_error(message)
