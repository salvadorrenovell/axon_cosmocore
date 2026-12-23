# SPDX-License-Identifier: GPL-3.0-only
"""Isolated HDF5 postprocessing benchmark. No Planck data or persistent chains."""

import os

for key in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
    os.environ[key] = "1"

from axon.pipeline.runner import retained_samples
from types import SimpleNamespace
import emcee
import numpy as np
import tempfile
import tracemalloc
import time
import gc
from pathlib import Path


def main():
    print(
        "0 = legacy, 1 = optimized. Median [MiB traced, CPU seconds], individual runs"
    )
    with tempfile.TemporaryDirectory() as d:
        h = emcee.backends.HDFBackend(str(Path(d) / "data.h5"))
        h.reset(32, 8)
        h.grow(4096, None)
        with h.open("a") as f:
            group = f[h.name]
            group.attrs["iteration"] = 4096
            rng = np.random.default_rng(42)
            for i in range(0, 4096, 256):
                group["chain"][i : i + 256] = rng.normal(size=(256, 32, 8))

        def read(new):
            if new:
                chain, flat = retained_samples(h, SimpleNamespace(n_burn=0, n_thin=1))
                tau = emcee.autocorr.integrated_time(chain, tol=0)
            else:
                flat = h.get_chain(flat=True)
                tau = h.get_autocorr_time(tol=0)
                chain = h.get_chain()
            return flat.sum(), chain.sum(), tau

        results = {0: [], 1: []}
        for k in [0, 1, 1, 0, 0, 1]:
            gc.collect()
            tracemalloc.start()
            t = time.process_time()
            out = read(k)
            dt = time.process_time() - t
            peak = tracemalloc.get_traced_memory()[1]
            tracemalloc.stop()
            if not k:
                ref = out
            else:
                for a, b in zip(out, ref):
                    np.testing.assert_array_equal(a, b)
            results[k].append((peak / 2**20, dt))
        for k, r in results.items():
            print(k, np.median(r, axis=0), r)


if __name__ == "__main__":
    main()
