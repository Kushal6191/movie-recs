"""Bootstrap over users. One shared index matrix per user population makes every comparison paired."""

from __future__ import annotations

import zlib

import numpy as np

from . import SEED

N_BOOT = 10_000


class UserBootstrap:
    """Resample the users of a population B times; reuse for every model so differences are paired."""

    def __init__(self, n_users: int, n_boot: int = N_BOOT, seed: int = SEED, stream: int = 0):
        self.n = n_users
        rng = np.random.default_rng([seed, stream])
        self.idx = rng.integers(0, n_users, size=(n_boot, n_users), dtype=np.int32) if n_users else np.zeros((n_boot, 0), np.int32)

    @classmethod
    def for_users(cls, user_ids: np.ndarray, n_boot: int = N_BOOT, seed: int = SEED) -> "UserBootstrap":
        """Index matrix determined by the set of users alone: identical populations always get identical resamples,
        whatever the segment or table that asked for them."""
        ids = np.sort(np.asarray(user_ids, dtype=np.int64))
        return cls(len(ids), n_boot, seed, stream=zlib.crc32(ids.tobytes()))

    def means(self, values: np.ndarray) -> np.ndarray:
        return np.asarray(values, dtype=float)[self.idx].mean(axis=1)

    def ratio_of_sums(self, num: np.ndarray, den: np.ndarray) -> np.ndarray:
        """Per-resample sum(num) / sum(den); resamples with a zero denominator are NaN (callers drop them via ci())."""
        n = np.asarray(num, float)[self.idx].sum(1)
        d = np.asarray(den, float)[self.idx].sum(1)
        with np.errstate(divide="ignore", invalid="ignore"):
            return np.where(d > 0, n / np.where(d > 0, d, 1.0), np.nan)

    def rmse(self, sse: np.ndarray, n: np.ndarray) -> np.ndarray:
        return np.sqrt(self.ratio_of_sums(sse, n))


def ci(samples: np.ndarray, level: float = 0.95) -> tuple[float, float]:
    """Percentile interval; NaN resamples (zero denominators) are dropped, and an all-NaN input gives (nan, nan)."""
    x = np.asarray(samples, dtype=float)
    x = x[~np.isnan(x)]
    if len(x) == 0:
        return float("nan"), float("nan")
    a = (1 - level) / 2
    lo, hi = np.quantile(x, [a, 1 - a])
    return float(lo), float(hi)


def relative_change(mean_a: np.ndarray, mean_b: np.ndarray) -> np.ndarray:
    """Per-resample mean_a / mean_b - 1, NaN where the baseline mean is zero."""
    with np.errstate(divide="ignore", invalid="ignore"):
        return np.where(mean_b > 0, mean_a / np.where(mean_b > 0, mean_b, 1.0) - 1.0, np.nan)


def n_invalid(samples: np.ndarray) -> int:
    return int(np.isnan(np.asarray(samples, dtype=float)).sum())
