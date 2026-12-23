# =============================================================================
# axon/samplers/dynesty_sampler.py
#
# Nested Sampling vía dynesty para cálculo de evidencia bayesiana Z y
# posteriors. Fundamental para comparación de modelos cosmológicos:
#   Bayes Factor B12 = Z1/Z2 → selección entre ΛCDM, wCDM, CPL, EDE.
#
# API de compatibilidad. Resultados numéricos en NPZ y objeto dynesty en memoria.
# No importa sesiones serializadas ni reanuda automáticamente.
#
# REFERENCIA:
#   Speagle (2020) MNRAS 493, 3132 — dynesty
#   Skilling (2004) AIP Conf. Proc. 735, 395 — nested sampling
#   Higson et al. (2019) — dynamic nested sampling
# =============================================================================

from __future__ import annotations
import os
import time
import tempfile
import numpy as np
from typing import Callable, List, Optional, Dict, Any, Tuple
from multiprocessing import Pool

import dynesty


from axon.priors import make_prior_transform
from axon.config import SamplerConfig
from axon.run_integrity import validate_label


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
        Directorio de salida para resultados NPZ.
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
        validate_label(run_label)
        self.run_label  = run_label

        if sample_method not in self._VALID_METHODS:
            raise ValueError(
                f"sample_method='{sample_method}' no válido. "
                f"Opciones: {self._VALID_METHODS}"
            )
        self.sample_method = sample_method

        os.makedirs(output_dir, exist_ok=True)
        self._legacy_path = os.path.join(output_dir, f"{run_label}_dynesty_results.pkl")
        self._results_path = os.path.join(output_dir, f"{run_label}_dynesty_results.npz")

        # Construir prior_transform desde el sistema de priors de AXON
        self.prior_transform = make_prior_transform(param_names)

    # ── Función de log-likelihood para dynesty ────────────────────────────────

    def _logl_wrapper(self, theta: np.ndarray) -> float:
        """
        Wrapper de log_like que captura NaN/-inf con manejo explícito.
        dynesty espera un float finito o -np.inf; nunca NaN.
        """
        ll = float(self.log_like(theta))
        if np.isnan(ll) or np.isposinf(ll):
            raise ArithmeticError('Invalid log likelihood')
        return ll

    def __getstate__(self):
        # The prior transform is a local closure, unnecessary to worker likelihoods.
        return {k:v for k,v in vars(self).items() if k != 'prior_transform'}

    def __setstate__(self, state):
        self.__dict__.update(state)
        self.prior_transform = make_prior_transform(self.names)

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
        if any(os.path.lexists(p) for p in (self._legacy_path, self._results_path)):
            raise FileExistsError('Resultados existentes. Elige otra etiqueta o carpeta.')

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

        # Publish a complete, non-executable archive without replacing a concurrent run.
        with tempfile.TemporaryDirectory(dir=self.output_dir) as tmp:
            archive = os.path.join(tmp, 'results.npz')
            np.savez(archive, parameters=np.asarray(self.names, dtype=str),
                     **{k:output[k] for k in ('flat_samples','samples_raw','log_weights',
                                             'log_evidence','log_evidence_err')})
            if os.name == 'nt':
                os.rename(archive, self._results_path)  # refuses to overwrite on Windows
            else:
                os.link(archive, self._results_path)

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
            bound          = self.cfg.dynesty_bound,
            sample         = self.sample_method,
            nlive          = self.cfg.n_live,
        )
        if pool is not None:
            sampler_kwargs["pool"]    = pool
            sampler_kwargs["queue_size"] = pool._processes

        dsampler = dynesty.DynamicNestedSampler(**sampler_kwargs)

        # Configuración del run dinámico
        run_kwargs = dict(
            dlogz_init    = self.cfg.dlogz_target,
            nlive_init    = self.cfg.n_live,
            nlive_batch   = self.cfg.n_live // 2,
            maxiter       = 50_000 * self.ndim,  # seguro de falla
            maxcall       = 500_000 * self.ndim,
            use_stop      = True,
            n_effective   = max(5000, 200 * self.ndim),  # ESS mínimo del posterior
            print_progress= progress,
        )

        dsampler.run_nested(**run_kwargs)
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
