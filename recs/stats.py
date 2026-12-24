"""Bootstrap over users. One shared index matrix per user set makes model comparisons paired."""

from __future__ import annotations

import numpy as np

from . import SEED

N_BOOT = 2000


class UserBootstrap:
    """Resample the users of a segment B times; reuse for every model so differences are paired."""

    def __init__(self, n_users: int, n_boot: int = N_BOOT, seed: int = SEED, stream: int = 0):
        self.n = n_users
        self.idx = np.random.default_rng([seed, stream]).integers(0, n_users, size=(n_boot, n_users)) if n_users else np.zeros((n_boot, 0), int)

    def means(self, values: np.ndarray) -> np.ndarray:
        return np.asarray(values, dtype=float)[self.idx].mean(axis=1)

    def ratio_of_sums(self, num: np.ndarray, den: np.ndarray) -> np.ndarray:
        return np.asarray(num, float)[self.idx].sum(1) / np.asarray(den, float)[self.idx].sum(1)

    def rmse(self, sse: np.ndarray, n: np.ndarray) -> np.ndarray:
        return np.sqrt(self.ratio_of_sums(sse, n))


def ci(samples: np.ndarray, level: float = 0.95) -> tuple[float, float]:
    a = (1 - level) / 2
    lo, hi = np.quantile(samples, [a, 1 - a])
    return float(lo), float(hi)
