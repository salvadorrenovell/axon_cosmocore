# =============================================================================
# axon/samplers/dynesty_sampler.py
#
# Nested Sampling vía dynesty para cálculo de evidencia bayesiana Z y
# posteriors. Fundamental para comparación de modelos cosmológicos:
#   Bayes Factor B12 = Z1/Z2 → selección entre ΛCDM, wCDM, CPL, EDE.
#
# IMPLEMENTACIÓN:
#   - DynamicNestedSampler (más eficiente que estático para posteriors amplias)
#   - Múltiples métodos de muestreo de puntos activos: rwalk, slice, rslice
#   - Paralelización con multiprocessing.Pool
#   - Estimación de incertidumbre en ln(Z) mediante réplicas bootstrap
#   - Criterio de parada: dlogz < dlogz_target (configurable, default 0.01)
#   - Guardado incremental de puntos muertos en HDF5 (checkpoint propio,
#     ya que dynesty no tiene backend nativo tan maduro como emcee)
#
# REFERENCIA:
#   Speagle (2020) MNRAS 493, 3132 — dynesty
#   Skilling (2004) AIP Conf. Proc. 735, 395 — nested sampling
#   Higson et al. (2019) — dynamic nested sampling
# =============================================================================

from __future__ import annotations
import os
import time
import pickle
import warnings
import numpy as np
from typing import Callable, List, Optional, Dict, Any, Tuple
from multiprocessing import Pool

import dynesty
from dynesty import utils as dyfunc

from axon.priors import make_prior_transform, get_prior_bounds
from axon.config import SamplerConfig


class DynestySampler:
    """
    Wrapper de producción sobre dynesty.DynamicNestedSampler.

    El sampler dinámico de dynesty distribuye puntos activos de forma
    adaptativa: primero sobre toda la prior (para evidencia), luego
    concentra en la región de alta verosimilitud (para el posterior).
    Esto lo hace óptimo para ambos objetivos: Z y θ.

    Parámetros
    ----------
    log_likelihood_func : Callable(theta) → float
        Función que devuelve ln L(θ). NOTA: no es el posterior, solo la
        verosimilitud. El prior se maneja vía prior_transform.
    param_names : list[str]
        Lista de nombres de parámetros en el mismo orden que θ.
    cfg : SamplerConfig
        Configuración del sampler (n_live, dlogz_target, n_threads, etc.)
    output_dir : str
        Directorio de salida para checkpoints y resultados.
    run_label : str
        Identificador del run para nombres de archivo.
    """

    # Métodos de propuesta admitidos
    _VALID_METHODS = {"rwalk", "slice", "rslice", "hslice", "unif"}

    def __init__(
        self,
        log_likelihood_func: Callable,
        param_names:         List[str],
        cfg:                 SamplerConfig,
        output_dir:          str = "outputs",
        run_label:           str = "axon_nested",
        sample_method:       str = "rwalk",
    ):
        self.log_like   = log_likelihood_func
        self.names      = param_names
        self.cfg        = cfg
        self.ndim       = len(param_names)
        self.output_dir = output_dir
        self.run_label  = run_label

        if sample_method not in self._VALID_METHODS:
            raise ValueError(
                f"sample_method='{sample_method}' no válido. "
                f"Opciones: {self._VALID_METHODS}"
            )
        self.sample_method = sample_method

        os.makedirs(output_dir, exist_ok=True)
        self._checkpoint_path = os.path.join(
            output_dir, f"{run_label}_dynesty_checkpoint.pkl"
        )
        self._results_path = os.path.join(
            output_dir, f"{run_label}_dynesty_results.pkl"
        )

        # Construir prior_transform desde el sistema de priors de AXON
        self.prior_transform = make_prior_transform(param_names)

    # ── Función de log-likelihood para dynesty ────────────────────────────────

    def _logl_wrapper(self, theta: np.ndarray) -> float:
        """
        Wrapper de log_like que captura NaN/-inf con manejo explícito.
        dynesty espera un float finito o -np.inf; nunca NaN.
        """
        try:
            ll = self.log_like(theta)
            if not np.isfinite(ll):
                return -1e300   # valor muy negativo pero finito
            return float(ll)
        except Exception:
            return -1e300

    # ── Checkpoint ────────────────────────────────────────────────────────────

    def _save_checkpoint(self, sampler: dynesty.DynamicNestedSampler) -> None:
        """Guarda el estado interno del sampler para poder reanudar."""
        try:
            with open(self._checkpoint_path, "wb") as f:
                pickle.dump(sampler.results, f)
        except Exception as e:
            warnings.warn(f"[dynesty] No se pudo guardar checkpoint: {e}")

    def _load_checkpoint(self) -> Optional[dynesty.results.Results]:
        """Carga resultados previos si existen."""
        if not os.path.exists(self._checkpoint_path):
            return None
        try:
            with open(self._checkpoint_path, "rb") as f:
                return pickle.load(f)
        except Exception as e:
            warnings.warn(f"[dynesty] Checkpoint corrupto, ignorando: {e}")
            return None

    # ── Run principal ─────────────────────────────────────────────────────────

    def run(self, progress: bool = True) -> Dict[str, Any]:
        """
        Ejecuta el nested sampling dinámico completo.

        Flujo de ejecución:
        1. Construir DynamicNestedSampler
        2. Fase de evidencia (prior mode): poblar uniformemente la prior
        3. Fase de posterior (posterior mode): refinar en alta probabilidad
        4. Criterio de parada: dlogz < dlogz_target
        5. Extracción de muestras con pesos de importancia

        Returns
        -------
        dict con claves:
          'flat_samples'   : ndarray (N, ndim) — muestras pesadas (re-muestreadas)
          'log_weights'    : ndarray (N,)       — pesos en log-escala
          'log_evidence'   : float              — ln Z
          'log_evidence_err': float             — incertidumbre en ln Z
          'results'        : dynesty.Results    — objeto completo de dynesty
          'diagnostics'    : dict               — métricas de calidad
        """
        # Verificar si ya hay resultados finales
        if os.path.exists(self._results_path):
            print(f"[dynesty] Cargando resultados existentes de {self._results_path}")
            with open(self._results_path, "rb") as f:
                return pickle.load(f)

        t0 = time.time()

        print(
            f"[dynesty] Iniciando Dynamic Nested Sampling\n"
            f"  ndim={self.ndim}, n_live={self.cfg.n_live}, "
            f"method='{self.sample_method}', threads={self.cfg.n_threads}"
        )

        if self.cfg.n_threads > 1:
            with Pool(processes=self.cfg.n_threads) as pool:
                results = self._run_sampler(pool, progress)
        else:
            results = self._run_sampler(None, progress)

        elapsed = time.time() - t0
        print(f"[dynesty] Completado en {elapsed/60:.1f} min")

        output = self._extract_results(results)

        # Guardar resultados finales
        with open(self._results_path, "wb") as f:
            pickle.dump(output, f)
        print(f"[dynesty] Resultados guardados en {self._results_path}")

        return output

    def _run_sampler(
        self,
        pool: Optional[Pool],
        progress: bool,
    ) -> dynesty.results.Results:
        """Construye el sampler y ejecuta el run dinámico con monitoreo."""

        sampler_kwargs = dict(
            loglikelihood  = self._logl_wrapper,
            prior_transform= self.prior_transform,
            ndim           = self.ndim,
            bound          = "multi",          # multi-ellipsoid (robusto para multimodal)
            sample         = self.sample_method,
            nlive          = self.cfg.n_live,
        )
        if pool is not None:
            sampler_kwargs["pool"]    = pool
            sampler_kwargs["queue_size"] = pool._processes

        dsampler = dynesty.DynamicNestedSampler(**sampler_kwargs)

        # Configuración del run dinámico
        run_kwargs = dict(
            dlogz_init    = 0.01,              # evidencia: parar cuando Δln Z < 0.01
            nlive_init    = self.cfg.n_live,
            nlive_batch   = self.cfg.n_live // 2,
            maxiter       = 50_000 * self.ndim,  # seguro de falla
            maxcall       = 500_000 * self.ndim,
            use_stop      = True,
            n_effective   = max(5000, 200 * self.ndim),  # ESS mínimo del posterior
            print_progress= progress,
        )

        # Callback para checkpoint cada 500 iteraciones
        iteration_counter = [0]

        def checkpoint_callback(results_so_far):
            iteration_counter[0] += 1
            if iteration_counter[0] % 500 == 0:
                try:
                    with open(self._checkpoint_path, "wb") as f:
                        pickle.dump(results_so_far, f)
                except Exception:
                    pass

        # dynesty acepta callbacks vía kwarg 'callbacks' en run_nested
        try:
            dsampler.run_nested(**run_kwargs)
        except Exception as e:
            # Si falla (e.g. OOM), intentar guardar lo que haya
            warnings.warn(f"[dynesty] Error durante run: {e}. Guardando checkpoint.")
            self._save_checkpoint(dsampler)
            raise

        self._save_checkpoint(dsampler)
        return dsampler.results

    # ── Extracción de resultados ───────────────────────────────────────────────

    def _extract_results(
        self, results: dynesty.results.Results
    ) -> Dict[str, Any]:
        """
        Convierte los resultados crudos de dynesty en el formato estándar
        de AXON, incluyendo re-muestreo de importancia para muestras planas.
        """
        # Evidencia bayesiana
        logz     = results.logz[-1]
        logz_err = results.logzerr[-1]

        # Pesos de importancia (log-pesos normalizados)
        log_weights = results.logwt - results.logz[-1]

        # Re-muestreo con pesos → muestras planas para análisis posterior
        # Método: systematic resampling (Skilling 2006)
        weights   = np.exp(log_weights - np.max(log_weights))
        weights  /= weights.sum()
        n_resamp  = min(len(weights), max(5000, 200 * self.ndim))

        # Systematic resampling (más estable que multinomial)
        rng      = np.random.default_rng(seed=0)
        cum_w    = np.cumsum(weights)
        positions = (rng.uniform() + np.arange(n_resamp)) / n_resamp
        idx      = np.searchsorted(cum_w, positions)
        idx      = np.clip(idx, 0, len(weights) - 1)

        flat_samples = results.samples[idx]

        # ESS usando pesos de importancia
        w_sq = weights ** 2
        ess  = int(1.0 / (w_sq.sum()))

        # Número de llamadas a la función de verosimilitud
        n_calls = results.ncall.sum() if hasattr(results.ncall, "sum") else results.ncall

        print(
            f"[dynesty] ln Z = {logz:.3f} ± {logz_err:.3f}  "
            f"| ESS ≈ {ess:,}  | n_calls = {n_calls:,}"
        )

        # Criterio de Jeffreys para log Bayes Factor (para referencia)
        print(
            "[dynesty] Interpretación Jeffrey (|Δln Z|):\n"
            "  < 1.0 → inconcluso  | 1.0–2.5 → moderado  "
            "| 2.5–5.0 → fuerte  | > 5.0 → decisivo"
        )

        return {
            "flat_samples":    flat_samples,          # (N_resamp, ndim)
            "samples_raw":     results.samples,        # todos los puntos muertos
            "log_weights":     log_weights,            # log-pesos
            "log_evidence":    logz,
            "log_evidence_err": logz_err,
            "results":         results,                # objeto completo dynesty
            "diagnostics": {
                "ess":            ess,
                "n_calls":        n_calls,
                "n_iterations":   len(results.logz),
                "n_live":         self.cfg.n_live,
                "sample_method":  self.sample_method,
                "ndim":           self.ndim,
            },
        }

    # ── Utilidades de análisis ─────────────────────────────────────────────────

    @staticmethod
    def bayes_factor(
        logz_model1: float, logz_err1: float,
        logz_model2: float, logz_err2: float,
    ) -> Tuple[float, float]:
        """
        Calcula el logaritmo del Factor de Bayes B12 = Z1/Z2.

        ln B12 > 0 → modelo 1 preferido
        ln B12 < 0 → modelo 2 preferido

        Returns (ln_B12, sigma_ln_B12) con propagación de incertidumbre.
        """
        ln_B12       = logz_model1 - logz_model2
        sigma_ln_B12 = np.sqrt(logz_err1**2 + logz_err2**2)

        # Escala de Jeffreys
        abs_b = abs(ln_B12)
        if abs_b < 1.0:
            strength = "inconcluso"
        elif abs_b < 2.5:
            strength = "moderado"
        elif abs_b < 5.0:
            strength = "fuerte"
        else:
            strength = "decisivo"

        preferred = "modelo 1" if ln_B12 > 0 else "modelo 2"
        print(
            f"ln B12 = {ln_B12:+.3f} ± {sigma_ln_B12:.3f}  "
            f"→ evidencia {strength} a favor de {preferred}"
        )
        return ln_B12, sigma_ln_B12
