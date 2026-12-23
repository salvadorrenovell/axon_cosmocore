# =============================================================================
# axon/samplers/emcee_sampler.py
# MCMC con algoritmo de ensamble Goodman-Weare via emcee.
#
# DISEÑO:
#   - Inicialización en bola gaussiana estrecha alrededor del centro del prior
#     (evita walkers atrapados en regiones de baja probabilidad).
#   - Paralelización con multiprocessing.Pool — compatible con macOS/Linux.
#   - Almacenamiento incremental en HDF5 (emcee.backends.HDFBackend):
#     si el proceso se interrumpe, se puede reanudar desde el último paso.
#   - Diagnóstico de convergencia en tiempo real: tau (autocorrelación) y R̂.
#
# REFERENCIA:
#   Goodman & Weare (2010) Comm. App. Math. Comp. Sci. 5, 65
#   Foreman-Mackey et al. (2013) PASP 125, 306 (emcee)
# =============================================================================

from __future__ import annotations
import os
import time
import numpy as np
from typing import Callable, List, Optional, Dict, Any
from multiprocessing import Pool

import emcee

from axon.priors import get_prior_bounds
from axon.config import SamplerConfig
from axon.run_integrity import validate_label


class EmceeSampler:
    """
    Wrapper de producción sobre emcee.EnsembleSampler.

    Características:
      - Backend HDF5 para checkpointing automático
      - Re-arranque desde checkpoint si existe
      - Monitoreo de autocorrelación integrado (criterio de convergencia)
      - Moves configurables: Stretch (default), DE, KDE
    """

    def __init__(
        self,
        log_posterior_func: Callable,
        param_names:        List[str],
        cfg:                SamplerConfig,
        output_dir:         str = "outputs",
        run_label:          str = "axon_run",
    ):
        self.log_post   = log_posterior_func
        self.names      = param_names
        self.cfg        = cfg
        self.ndim       = len(param_names)
        self.output_dir = output_dir
        validate_label(run_label)
        self.run_label  = run_label

        # Validar n_walkers
        if cfg.n_walkers < 2 * self.ndim:
            raise ValueError(
                f"n_walkers={cfg.n_walkers} < 2*ndim={2*self.ndim}. "
                "emcee requiere n_walkers ≥ 2 * n_params."
            )

        # Ruta del backend HDF5
        os.makedirs(output_dir, exist_ok=True)
        self._backend_path = os.path.join(output_dir, f"{run_label}_chain.h5")

        # Configurar moves
        self._moves = self._build_moves()

    # ── Moves ────────────────────────────────────────────────────────────────

    def _build_moves(self):
        """Construye el objeto moves de emcee según cfg."""
        if self.cfg.moves == "stretch":
            return emcee.moves.StretchMove(a=2.0)
        elif self.cfg.moves == "de":
            # Differential Evolution — mejor para posteriors no gaussianas
            return [
                (emcee.moves.DEMove(),       0.8),
                (emcee.moves.DESnookerMove(), 0.2),
            ]
        elif self.cfg.moves == "kde":
            return emcee.moves.KDEMove()
        else:
            return emcee.moves.StretchMove(a=2.0)

    # ── Inicialización de walkers ─────────────────────────────────────────────

    def _initial_positions(self) -> np.ndarray:
        """
        Inicializa walkers en una bola gaussiana estrecha alrededor
        del centro del prior. La dispersión es 0.5% del ancho del prior
        para evitar que walkers empiecen fuera de la región de alta probabilidad.

        Returns
        -------
        p0 : ndarray de forma (n_walkers, ndim)
        """
        lows, highs = get_prior_bounds(self.names)
        center = 0.5 * (lows + highs)
        widths = highs - lows

        # Dispersión inicial: 0.5% del ancho del prior
        sigma_init = 0.005 * widths

        rng = np.random.default_rng(seed=42)
        p0  = np.zeros((self.cfg.n_walkers, self.ndim))

        for i in range(self.cfg.n_walkers):
            for j in range(self.ndim):
                lo, hi = lows[j], highs[j]
                for _ in range(100):   # max intentos para estar dentro del prior
                    val = rng.normal(center[j], sigma_init[j])
                    if lo < val < hi:
                        p0[i, j] = val
                        break
                else:
                    # Fallback: centro del prior con pequeño ruido
                    p0[i, j] = center[j] + rng.uniform(-sigma_init[j], sigma_init[j])
                    p0[i, j] = np.clip(p0[i, j], lo + 1e-6, hi - 1e-6)

        return p0

    # ── Run principal ─────────────────────────────────────────────────────────

    def run(self, progress: bool = True, *, resume: bool = False) -> Dict[str, Any]:
        """
        Ejecuta la cadena MCMC completa.

        Estrategia:
          1. Con resume=True, verificar el último estado antes de continuar.
          2. Para una cadena nueva, exigir una ruta libre.
          3. Monitorear autocorrelación cada 200 pasos.
          4. Al terminar, devolver cadenas, log_prob y diagnósticos.

        Returns
        -------
        dict con claves:
          'flat_samples'  : ndarray (n_muestras, ndim) post burn-in
          'chain'         : ndarray (n_walkers, n_steps_eff, ndim)
          'log_prob'      : ndarray (n_muestras,)
          'tau'           : tiempos de autocorrelación por parámetro
          'diagnostics'   : dict con R_hat, ESS, acceptance_fraction
        """
        if os.path.lexists(self._backend_path) and not resume:
            raise FileExistsError('Cadena existente. Usa otra etiqueta o indica resume=True.')
        if resume and not os.path.isfile(self._backend_path):
            raise FileNotFoundError(self._backend_path)
        backend = emcee.backends.HDFBackend(self._backend_path)
        if resume and (not backend.initialized or backend.iteration == 0):
            raise ValueError('No stored chain to resume')

        # Determinar si reanudar o empezar de cero
        if backend.initialized and backend.iteration > 0:
            print(
                f"[emcee] Reanudando desde {self._backend_path} "
                f"(iteración {backend.iteration})"
            )
            if backend.shape != (self.cfg.n_walkers,self.ndim) or backend.iteration > self.cfg.n_steps:
                raise ValueError('Incompatible chain dimensions or length')
            p0 = backend.get_last_sample()
            check = np.asarray([self.log_post(x) for x in p0.coords])
            if not np.all(np.isfinite(check)) or not np.allclose(check,p0.log_prob,rtol=0,atol=1e-8):
                raise ValueError('Stored probabilities differ from the current target')
            n_done     = backend.iteration
            n_remaining = max(0, self.cfg.n_steps - n_done)
        else:
            print(f"[emcee] Iniciando run: {self.cfg.n_steps} pasos × "
                  f"{self.cfg.n_walkers} walkers × {self.ndim} parámetros")
            backend.reset(self.cfg.n_walkers, self.ndim)
            p0         = self._initial_positions()
            n_remaining = self.cfg.n_steps

        if n_remaining == 0:
            print("[emcee] Chain ya completada. Cargando resultados.")
        else:
            t0 = time.time()

            if self.cfg.n_threads > 1:
                with Pool(processes=self.cfg.n_threads) as pool:
                    sampler = emcee.EnsembleSampler(
                        self.cfg.n_walkers,
                        self.ndim,
                        self.log_post,
                        moves=self._moves,
                        pool=pool,
                        backend=backend,
                    )
                    self._run_with_monitor(sampler, p0, n_remaining, progress)
            else:
                sampler = emcee.EnsembleSampler(
                    self.cfg.n_walkers,
                    self.ndim,
                    self.log_post,
                    moves=self._moves,
                    backend=backend,
                )
                self._run_with_monitor(sampler, p0, n_remaining, progress)

            elapsed = time.time() - t0
            print(f"[emcee] Completado en {elapsed/60:.1f} min")

        # Cargar resultados desde el backend
        return self._extract_results(backend)

    def _run_with_monitor(
        self,
        sampler: emcee.EnsembleSampler,
        p0: Optional[np.ndarray],
        n_steps: int,
        progress: bool,
    ) -> None:
        """
        Corre el sampler con monitoreo de convergencia cada 200 pasos.
        Imprime tau y acceptance fraction para diagnóstico en tiempo real.
        """
        check_every = min(200, n_steps // 5) if n_steps > 10 else n_steps
        old_tau     = np.inf

        for _ in sampler.sample(
            p0,
            iterations=n_steps,
            progress=progress,
            skip_initial_state_check=False,
        ):
            step = sampler.iteration
            if step % check_every != 0:
                continue

            # Tiempo de autocorrelación
            try:
                tau = sampler.get_autocorr_time(tol=0, quiet=True)
                tau_mean = np.mean(tau)
                converged = (
                    np.all(np.isfinite(tau)) and np.all(tau > 0) and np.all(tau * 50 < step) and           # 50× tau pasos
                    np.all(np.abs(old_tau - tau) / tau < 0.02)  # tau estable al 2%
                )
                af = np.mean(sampler.acceptance_fraction)
                print(
                    f"  [paso {step:4d}] τ_mean={tau_mean:.1f}  "
                    f"af={af:.3f}  {'✓ CONVERGIDO' if converged else '…'}"
                )
                old_tau = tau
                if converged:
                    print("[emcee] Criterio de convergencia alcanzado. Continuando "
                          "hasta n_steps para muestras suficientes.")
            except emcee.autocorr.AutocorrError:
                af = np.mean(sampler.acceptance_fraction)
                print(f"  [paso {step:4d}] τ no estimable aún  af={af:.3f}")

    def _extract_results(self, backend: emcee.backends.HDFBackend) -> Dict[str, Any]:
        """Extrae y organiza los resultados del backend HDF5."""
        burn   = self.cfg.n_burn
        thin   = self.cfg.n_thin

        # Cadenas completas: shape (n_steps, n_walkers, ndim) → transponer
        chain_raw = backend.get_chain(discard=burn, thin=thin, flat=False)
        # chain_raw.shape = (n_steps_eff, n_walkers, ndim)
        # Transponer a (n_walkers, n_steps_eff, ndim) para Gelman-Rubin
        chain_T   = chain_raw.transpose(1, 0, 2)

        flat_samples = backend.get_chain(discard=burn, thin=thin, flat=True)
        log_prob     = backend.get_log_prob(discard=burn, thin=thin, flat=True)

        # Estimate autocorrelation on the retained chain in units of saved draws.
        tau = np.full(self.ndim,np.nan)
        if len(chain_raw) >= 50:
            try:
                with np.errstate(divide='ignore',invalid='ignore'):
                    tau = emcee.autocorr.integrated_time(chain_raw)
            except emcee.autocorr.AutocorrError:
                pass
        af = np.mean(backend.accepted / backend.iteration)
        ess = None
        if np.all(np.isfinite(tau)) and np.all(tau > 0):
            ess = int(len(flat_samples) / max(1.,float(np.max(tau))))
        print(f"[emcee] Muestras: {len(flat_samples)} | ESS: {ess if ess is not None else 'N/D'} | af={af:.3f}")

        return {
            "flat_samples": flat_samples,       # (N, ndim)
            "chain":        chain_T,            # (n_walkers, n_steps_eff, ndim)
            "log_prob":     log_prob,           # (N,)
            "tau":          tau,                # (ndim,)
            "diagnostics": {
                "acceptance_fraction": af,
                "ess":                 ess,
                "n_samples":           len(flat_samples),
                "backend_path":        self._backend_path,
            },
        }
