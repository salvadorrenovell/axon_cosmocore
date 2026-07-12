# =============================================================================
# axon/pipeline/runner.py
#
# Orquestador principal de AXON COSMOCORE.
#
# El Runner conecta todos los módulos en un pipeline reproducible:
#
#   AxonRunner
#     ├── load_data()          → carga likelihoods y datos observacionales
#     ├── setup_posterior()    → construye ln(posterior) = ln(L) + ln(prior)
#     ├── run_mcmc()           → EmceeSampler
#     ├── run_nested()         → DynestySampler (evidencia + posterior)
#     ├── run_comparison()     → múltiples modelos → Bayes Factors
#     ├── analyze()            → convergencia, estadísticas, correlaciones
#     ├── plot()               → corner, trace, hubble, evidencias
#     └── export()             → HDF5, JSON, LaTeX, CSV
#
# DISEÑO:
#   - Un run = una instancia de AxonRunner con una AxonConfig
#   - Reproducibilidad: semilla aleatoria fijada, config serializada
#   - Logging: archivo + consola con timestamps
#   - Error handling: checkpoints frecuentes para HPC donde los jobs fallan
#
# USO TÍPICO:
#   from axon import AxonRunner, AxonConfig, SamplerConfig
#
#   cfg = AxonConfig(
#       model="CPL",
#       sampler_type="emcee",
#       sampler=SamplerConfig(n_walkers=64, n_steps=5000, n_burn=1000),
#       datasets=["snia", "bao"],
#       output_dir="outputs/CPL_run",
#   )
#   runner = AxonRunner(cfg)
#   results = runner.run_all()
# =============================================================================

from __future__ import annotations
import os
import sys
import time
import logging
import datetime
import warnings
import traceback
import numpy as np
from typing import Callable, Dict, List, Optional, Tuple

from axon.config import AxonConfig, SamplerConfig
from axon.core.priors import PriorManager
from axon.core.boltzmann import BoltzmannCode
from axon.likelihoods.snia import PantheonLikelihood
from axon.likelihoods.bao import BAOLikelihood
import emcee
try:
    import dynesty
except ImportError:
    dynesty = None

# ── Utilidades ────────────────────────────────────────────────────────────────

def _setup_logger(output_dir: str, run_label: str) -> logging.Logger:
    """Configura logger dual (archivo + consola)."""
    logger = logging.getLogger("AxonRunner")
    logger.setLevel(logging.INFO)
    logger.handlers = []

    formatter = logging.Formatter(
        "%(asctime)s | %(levelname)s | %(message)s",
        datefmt="%H:%M:%S"
    )
    
    # Crear directorio si no existe
    os.makedirs(output_dir, exist_ok=True)

    # Archivo
    log_file = os.path.join(output_dir, f"{run_label}.log")
    fh = logging.FileHandler(log_file, mode="w", encoding="utf-8")
    fh.setFormatter(formatter)
    logger.addHandler(fh)

    # Consola
    ch = logging.StreamHandler(sys.stdout)
    ch.setFormatter(formatter)
    logger.addHandler(ch)

    return logger


# ── Runner ────────────────────────────────────────────────────────────────────

class AxonRunner:
    def __init__(self, config: AxonConfig):
        self.cfg = config
        self.logger = _setup_logger(config.output_dir, config.model)
        self.boltzmann = BoltzmannCode(config.model)
        self.prior_manager = PriorManager()
        self.likelihoods = []
        
        # Setup Priors (Default to Flat LCDM for now)
        # TODO: Permitir configuración desde config.yaml o GUI
        self._setup_default_priors()

    def _setup_default_priors(self):
        """Define priors estándar para LCDM/wCDM."""
        # H0 ~ N(73.04, 1.04) [SH0ES] o Flat [50, 90]
        # Usamos Flat conservador por defecto
        self.prior_manager.add_uniform("H0", 50.0, 90.0)
        self.prior_manager.add_uniform("Om", 0.1, 0.5)
        
        # Si el modelo tiene w0/wa
        if self.cfg.model in ["wCDM", "CPL"]:
            self.prior_manager.add_uniform("w0", -2.0, 0.0)
            if self.cfg.model == "CPL":
                self.prior_manager.add_uniform("wa", -2.0, 2.0)

    def load_data(self):
        """Carga los datasets configurados."""
        self.logger.info("Cargando datos observacionales...")
        try:
            if "snia" in self.cfg.datasets:
                sn = PantheonLikelihood()
                # Cargar datos usando controller logic o path directo
                # Aquí asumimos que controller ya pasó los datos o leemos de disco
                # Por simplicidad en runner, leemos directo de axon/data
                import pandas as pd
                base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
                data_path = os.path.join(base_dir, "data", "pantheon_plus.csv")
                if os.path.exists(data_path):
                    df = pd.read_csv(data_path)
                    # Normalizar nombres
                    if 'zcmb' in df.columns: df['z'] = df['zcmb']
                    if 'mu' in df.columns: df['mb'] = df['mu']
                    if 'mu_err' in df.columns: df['dmb'] = df['mu_err']
                    sn.set_data(df)
                    self.likelihoods.append(sn)
                    self.logger.info("Pantheon+ cargado.")
            
            if "bao" in self.cfg.datasets:
                bao = BAOLikelihood()
                base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
                data_path = os.path.join(base_dir, "data", "bao_sdss.csv")
                if os.path.exists(data_path):
                    df = pd.read_csv(data_path)
                    bao.set_data(df)
                    self.likelihoods.append(bao)
                    self.logger.info("BAO SDSS cargado.")
                    
        except Exception as e:
            self.logger.error(f"Error cargando datos: {e}")
            raise

    def log_posterior(self, theta, param_names):
        """
        Calcula ln P(theta|D) = ln L(D|theta) + ln Prior(theta)
        """
        # Convertir array theta a dict
        params = dict(zip(param_names, theta))
        
        # 1. Priors
        lp = self.prior_manager.log_prior(params)
        if not np.isfinite(lp):
            return -np.inf
            
        # 2. Boltzmann (Background)
        # Actualizar parámetros en BoltzmannCode
        try:
            self.boltzmann.set_params(params)
        except Exception:
            return -np.inf
            
        # 3. Likelihoods
        ll = 0.0
        for lik in self.likelihoods:
            val = lik.loglike(self.boltzmann, params)
            if not np.isfinite(val):
                return -np.inf
            ll += val
            
        return lp + ll

    def run(self, progress_callback: Optional[Callable[[float, str], None]] = None):
        """Ejecuta el sampler configurado (MCMC o Nested)."""
        if self.cfg.sampler_type == "dynesty":
            return self.run_nested(progress_callback)
            
        # Default MCMC
        self.load_data()
        
        # Definir parámetros libres según modelo
        param_names = ["H0", "Om"]
        if self.cfg.model in ["wCDM", "CPL"]:
            param_names.append("w0")
        if self.cfg.model == "CPL":
            param_names.append("wa")
            
        ndim = len(param_names)
        nwalkers = self.cfg.sampler.n_walkers
        nsteps = self.cfg.sampler.n_steps
        
        # Estado inicial (Ball alrededor de fiducial o sample de prior)
        # Usamos sample de prior manager
        initial_state = np.zeros((nwalkers, ndim))
        priors_guess = self.prior_manager.get_initial_guess(nwalkers)
        
        for i, name in enumerate(param_names):
            if name in priors_guess:
                initial_state[:, i] = priors_guess[name]
            else:
                # Fallback si no hay prior definido (no debería pasar)
                initial_state[:, i] = np.random.rand(nwalkers)
                
        self.logger.info(f"Iniciando MCMC: {nwalkers} walkers, {nsteps} steps, {ndim} params")
        
        # Configurar Backend HDF5 para checkpointing
        backend_filename = os.path.join(self.cfg.output_dir, "chain.h5")
        backend = emcee.backends.HDFBackend(backend_filename)
        # Resetear backend si se inicia de nuevo, o cargar si se reanuda (TODO: implementar resume)
        backend.reset(nwalkers, ndim)
        
        sampler = emcee.EnsembleSampler(
            nwalkers, ndim, self.log_posterior, args=[param_names], backend=backend
        )
        
        # Ejecución con reporte de progreso custom
        start = time.time()
        # sampler.run_mcmc(initial_state, nsteps, progress=True)
        for i, _ in enumerate(sampler.sample(initial_state, iterations=nsteps)):
            if progress_callback and (i + 1) % 10 == 0:
                progress = (i + 1) / nsteps * 100
                elapsed = time.time() - start
                rate = (i + 1) / elapsed
                remaining = (nsteps - (i + 1)) / rate if rate > 0 else 0
                msg = f"MCMC Iteration: {i+1}/{nsteps} | Rate: {rate:.2f} it/s | ETA: {remaining:.1f} s"
                progress_callback(progress, msg)
                
        end = time.time()
        
        self.logger.info(f"MCMC finalizado en {end - start:.2f} s")
        self.logger.info(f"Checkpoint guardado en: {backend_filename}")
        
        # Procesar resultados
        # Descartar burn-in
        discard = self.cfg.sampler.n_burn
        flat_samples = sampler.get_chain(discard=discard, flat=True)
        # Guardar log_probs para análisis (MAP)
        self.log_probs = sampler.get_log_prob(discard=discard, flat=True)
        
        return flat_samples, param_names

    def ptform(self, u):
        """Transformada de prior para Dynesty (Unit Cube -> Physical Space)."""
        # u está en [0, 1]
        x = np.zeros_like(u)
        # Asumimos que los params están en self.param_names_dynesty
        for i, name in enumerate(self.param_names_dynesty):
            prior = self.prior_manager.priors.get(name)
            if prior is None:
                # Default [0,1] si no hay prior
                x[i] = u[i]
            elif hasattr(prior, 'low') and hasattr(prior, 'high'):
                # Uniforme
                x[i] = prior.low + u[i] * (prior.high - prior.low)
            elif hasattr(prior, 'mu') and hasattr(prior, 'sigma'):
                # Gaussiano (ppf)
                from scipy.stats import norm
                x[i] = norm.ppf(u[i], loc=prior.mu, scale=prior.sigma)
            else:
                x[i] = u[i]
        return x

    def loglike_dynesty(self, theta):
        """Log-Likelihood para Dynesty (separado del Prior)."""
        params = dict(zip(self.param_names_dynesty, theta))
        try:
            self.boltzmann.set_params(params)
            ll = 0.0
            for lik in self.likelihoods:
                val = lik.loglike(self.boltzmann, params)
                if not np.isfinite(val): return -1e30
                ll += val
            return ll
        except:
            return -1e30

    def run_nested(self):
        """Ejecuta Nested Sampling con Dynesty para obtener Evidencia."""
        if dynesty is None:
            raise ImportError("Dynesty no está instalado.")
            
        self.load_data()
        
        # Definir parámetros
        self.param_names_dynesty = ["H0", "Om"]
        if self.cfg.model in ["wCDM", "CPL"]: self.param_names_dynesty.append("w0")
        if self.cfg.model == "CPL": self.param_names_dynesty.append("wa")
        # Añadir nuisance si existen (TODO)
        
        ndim = len(self.param_names_dynesty)
        
        self.logger.info(f"Iniciando Nested Sampling (Dynesty): {ndim} params")
        
        sampler = dynesty.NestedSampler(
            self.loglike_dynesty,
            self.ptform,
            ndim,
            nlive=self.cfg.sampler.n_live
        )
        
        sampler.run_nested(print_progress=True, dlogz=self.cfg.sampler.dlogz_target)
        res = sampler.results
        
        # Resultados
        samples = res.samples # equal weighted? No, need resample
        weights = np.exp(res.logwt - res.logz[-1])
        samples_equal = dynesty.utils.resample_equal(samples, weights)
        
        self.logger.info(f"Evidencia ln(Z): {res.logz[-1]:.2f} +/- {res.logzerr[-1]:.2f}")
        
        return samples_equal, self.param_names_dynesty, res.logz[-1]
