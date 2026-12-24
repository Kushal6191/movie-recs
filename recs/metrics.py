"""Ranking and rating metrics. Ranking metrics take a boolean hit matrix (users x k) and relevant counts."""

from __future__ import annotations

import numpy as np


def _discounts(k: int) -> np.ndarray:
    return 1.0 / np.log2(np.arange(2, k + 2))


def ndcg_at_k(hits: np.ndarray, n_rel: np.ndarray) -> np.ndarray:
    """Binary-gain NDCG@k per user. Ideal DCG puts min(n_rel, k) hits first."""
    hits = np.asarray(hits, dtype=float)
    k = hits.shape[1]
    d = _discounts(k)
    dcg = hits @ d
    ideal_len = np.minimum(np.asarray(n_rel), k)
    idcg = np.concatenate([[0.0], np.cumsum(d)])[ideal_len]
    with np.errstate(divide="ignore", invalid="ignore"):
        out = np.where(idcg > 0, dcg / idcg, 0.0)
    return out


def recall_at_k(hits: np.ndarray, n_rel: np.ndarray) -> np.ndarray:
    n_rel = np.asarray(n_rel, dtype=float)
    with np.errstate(divide="ignore", invalid="ignore"):
        return np.where(n_rel > 0, np.asarray(hits, dtype=float).sum(1) / n_rel, 0.0)


def ap_at_k(hits: np.ndarray, n_rel: np.ndarray) -> np.ndarray:
    """Average precision@k normalised by min(n_rel, k), so a perfect list scores 1."""
    hits = np.asarray(hits, dtype=float)
    k = hits.shape[1]
    prec = np.cumsum(hits, axis=1) / np.arange(1, k + 1)
    num = (prec * hits).sum(1)
    den = np.minimum(np.asarray(n_rel), k).astype(float)
    with np.errstate(divide="ignore", invalid="ignore"):
        return np.where(den > 0, num / den, 0.0)


def hit_rate_at_k(hits: np.ndarray, n_rel: np.ndarray) -> np.ndarray:
    return (np.asarray(hits).sum(1) > 0).astype(float)


def rmse(err_sq_sum: float, n: int) -> float:
    return float(np.sqrt(err_sq_sum / n)) if n else float("nan")


def novelty_bits(items: np.ndarray, item_share: np.ndarray) -> np.ndarray:
    """Mean self-information, -log2(share of users who rated the item), of each user's recommended items."""
    return (-np.log2(item_share[items])).mean(axis=1)


def head_share(items: np.ndarray, is_head: np.ndarray) -> np.ndarray:
    return is_head[items].mean(axis=1)


def gini(counts: np.ndarray) -> float:
    """Gini coefficient of exposure counts (0 = every catalog item shown equally often)."""
    x = np.sort(np.asarray(counts, dtype=float))
    if x.sum() == 0:
        return 0.0
    n = len(x)
    return float((2 * np.arange(1, n + 1) - n - 1).dot(x) / (n * x.sum()))
