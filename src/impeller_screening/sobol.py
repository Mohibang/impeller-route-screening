"""Variance-based (Sobol) sensitivity indices, written out in numpy.

Sampling follows Saltelli et al. (2010): two independent matrices A and B and,
for each factor i, a matrix AB_i equal to A with column i taken from B.

First-order index S_i: Saltelli et al. (2010) estimator.
Total-order index ST_i: Jansen (1999) estimator.
Confidence intervals: bootstrap over the N base rows.

Reference: Saltelli, A., Annoni, P., Azzini, I., Campolongo, F., Ratto, M.,
Tarantola, S. (2010). Variance based sensitivity analysis of model output.
Computer Physics Communications 181, 259-270.
"""

from __future__ import annotations

from typing import Callable

import numpy as np


def saltelli_matrices(n: int, k: int, rng: np.random.Generator):
    """Uniform [0, 1) design: A, B (n x k) and AB (k x n x k)."""
    a = rng.random((n, k))
    b = rng.random((n, k))
    ab = np.repeat(a[None, :, :], k, axis=0)
    for i in range(k):
        ab[i, :, i] = b[:, i]
    return a, b, ab


def indices(f_a: np.ndarray, f_b: np.ndarray, f_ab: np.ndarray,
            n_boot: int = 200, rng: np.random.Generator | None = None) -> dict:
    """Sobol indices from model outputs on A, B and each AB_i."""
    rng = rng or np.random.default_rng(0)
    k, n = f_ab.shape

    def _est(idx):
        fa, fb, fab = f_a[idx], f_b[idx], f_ab[:, idx]
        var = np.var(np.concatenate([fa, fb]), ddof=1)
        s1 = np.mean(fb * (fab - fa), axis=1) / var
        st = 0.5 * np.mean((fa - fab) ** 2, axis=1) / var
        return s1, st

    s1, st = _est(np.arange(n))
    boot = [_est(rng.integers(0, n, n)) for _ in range(n_boot)]
    s1_b = np.array([x[0] for x in boot])
    st_b = np.array([x[1] for x in boot])
    return {
        "S1": s1,
        "ST": st,
        "S1_ci": 1.96 * s1_b.std(axis=0, ddof=1),
        "ST_ci": 1.96 * st_b.std(axis=0, ddof=1),
    }


def analyse(model: Callable[[np.ndarray], np.ndarray], k: int, n: int,
            rng: np.random.Generator, n_boot: int = 200) -> dict:
    """Run the full design through `model`, which maps (m x k) uniforms to outputs."""
    a, b, ab = saltelli_matrices(n, k, rng)
    f_a = model(a)
    f_b = model(b)
    f_ab = np.stack([model(ab[i]) for i in range(k)])
    return indices(f_a, f_b, f_ab, n_boot=n_boot, rng=rng)
