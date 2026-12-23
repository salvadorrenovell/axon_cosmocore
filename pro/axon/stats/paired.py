"""Paired importance reweighting on a common parameter support."""
import numpy as np
from scipy.special import softmax


def engine_weights(log_weights, baseline, alternative):
    """Update posterior weights when only likelihood terms change.

    Rows must refer to the same proposals, in the same order. Columns
    are additive log likelihoods, with unchanged priors and Jacobians.
    """
    lw, ref, alt = (np.asarray(x, dtype=float) for x in
                    (log_weights, baseline, alternative))
    if (lw.ndim != 1 or ref.ndim != 2 or ref.shape != alt.shape or
            len(lw) != len(ref) or len(lw) < 2 or ref.shape[1] == 0):
        raise ValueError("Unpaired weights or log likelihoods")
    if any(not np.isfinite(a).all() for a in (lw, ref, alt)):
        raise ValueError("Non-finite log weights or likelihoods")
    with np.errstate(over='raise', invalid='raise'):
        delta = alt - ref
        return softmax(lw), softmax(lw + delta.sum(axis=1)), delta


def paired_intervals(standardized, original, updated, groups, draws, seed):
    """Pointwise percentile intervals, resampling whole pairs within strata."""
    x = np.asarray(standardized, float)
    groups = np.asarray(groups)
    if x.ndim != 2 or not x.size or groups.shape != (len(x),) or draws < 2:
        raise ValueError("Invalid sample or strata")
    if not np.isfinite(x).all():
        raise ValueError("Non-finite standardized values")
    rng = np.random.default_rng(seed)
    buckets = [np.flatnonzero(groups == g) for g in np.unique(groups)]
    if not buckets or min(map(len, buckets)) < 2 or sum(map(len, buckets)) != len(x):
        raise ValueError("Incomplete strata")
    indices = np.concatenate([rng.choice(b, size=(draws, len(b))) for b in buckets], axis=1)
    y = x[indices]
    def moments(weights):
        w = np.asarray(weights, float)
        if w.shape != (len(x),) or not np.isfinite(w).all() or np.any(w < 0):
            raise ValueError("Invalid weights")
        u = w[indices]
        total = u.sum(axis=1, keepdims=True)
        if np.any(total <= 0):
            raise ValueError("No bootstrap weight")
        u /= total
        avg = np.einsum('bi,bij->bj', u, y)
        variance = np.einsum('bi,bij->bj', u, (y - avg[:, None, :]) ** 2)
        return avg, np.sqrt(variance)
    z0, s0 = moments(original)
    z1, s1 = moments(updated)
    if np.any(s0 <= 0):
        raise ValueError("No variation in bootstrap sample")
    return tuple(np.quantile(a, [.025, .975], axis=0).T for a in (z1-z0, s1/s0-1))
