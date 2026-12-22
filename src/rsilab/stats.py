"""Paired statistics to decide whether one model beats another on the same items."""

from dataclasses import dataclass
from math import sqrt
from statistics import NormalDist

import numpy as np

_z = NormalDist().inv_cdf


@dataclass(frozen=True)
class Paired:
    """Candidate minus base, in percentage points."""

    diff: float
    lower: float
    upper: float
    items: int
    clusters: int


def paired_bootstrap(
    base: np.ndarray,
    candidate: np.ndarray,
    clusters: list[str] | None = None,
    alpha: float = 0.05,
    draws: int = 10_000,
    seed: int = 0,
) -> Paired:
    """Paired cluster bootstrap; `lower` and `upper` are one-sided bounds at level 1 - alpha.

    Inputs: score per item (mean over samples) or an item x sample matrix.
    """
    base, candidate = np.asarray(base, float), np.asarray(candidate, float)
    if base.shape[0] != candidate.shape[0]:
        raise ValueError("base and candidate need the same items")
    delta = _item_mean(candidate) - _item_mean(base)
    labels = (
        np.arange(len(delta)) if clusters is None else np.unique(clusters, return_inverse=True)[1]
    )
    if len(labels) != len(delta):
        raise ValueError("one cluster label per item")
    sums = np.bincount(labels, weights=delta)
    sizes = np.bincount(labels).astype(float)
    rng = np.random.default_rng(seed)
    k = len(sums)
    means = np.empty(draws)
    for start in range(0, draws, 500):
        pick = rng.integers(0, k, size=(min(500, draws - start), k))
        means[start : start + len(pick)] = sums[pick].sum(1) / sizes[pick].sum(1)
    low, high = np.quantile(means, [alpha, 1 - alpha])
    return Paired(float(100 * delta.mean()), float(100 * low), float(100 * high), len(delta), k)


def _item_mean(x: np.ndarray) -> np.ndarray:
    return x if x.ndim == 1 else x.mean(axis=1)


def mde(items: int, discordance: float, alpha: float = 0.05, power: float = 0.8) -> float:
    """Minimum detectable effect in pp (McNemar, one-sided, one answer per item)."""
    return 100 * (_z(1 - alpha) + _z(power)) * sqrt(discordance / items)


def discordance(base: np.ndarray, candidate: np.ndarray) -> float:
    """Share of items that exactly one of the two solves."""
    return float(np.mean(np.asarray(base, bool) != np.asarray(candidate, bool)))
