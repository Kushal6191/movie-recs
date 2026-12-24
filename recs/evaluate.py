"""Ranking and rating evaluation against a held-out frame, with per-user results kept for bootstrapping."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from . import metrics as M
from .interactions import Interactions

K = 10
REL_THRESHOLD = 4
TIER_NAMES = ("head", "mid", "tail")
SEGMENT_BINS = ((0, 0), (1, 4), (5, 19), (20, 49), (50, 10**9))


def segment_masks(hist_n: np.ndarray) -> dict[str, np.ndarray]:
    """Cold: 0 ratings in the fitted history. Sparse: 1-19. Established: 20+. Warm: 1+."""
    return {
        "all": np.ones(len(hist_n), bool),
        "cold": hist_n == 0,
        "sparse": (hist_n >= 1) & (hist_n <= 19),
        "established": hist_n >= 20,
        "warm": hist_n >= 1,
    }


def bin_label(lo: int, hi: int) -> str:
    return f"hist_{lo}" if lo == hi else (f"hist_{lo}+" if hi >= 10**9 else f"hist_{lo}-{hi}")


def item_tiers(hist: Interactions) -> np.ndarray:
    """0 head (top 20% of catalog items by rating count), 2 tail (bottom 50%), 1 mid; -1 outside the catalog."""
    counts = hist.item_counts
    cat = np.flatnonzero(counts > 0)
    order = cat[np.lexsort((cat, -counts[cat]))]  # most rated first, ties by item index
    n = len(order)
    tier = np.full(hist.n_items, -1, dtype=int)
    n_head, n_tail = int(np.ceil(0.2 * n)), int(np.floor(0.5 * n))
    ranks = np.arange(n)
    tier[order] = np.where(ranks < n_head, 0, np.where(ranks >= n - n_tail, 2, 1))
    return tier


@dataclass
class RankEval:
    """Per-user ranking outcomes for the users that have at least one relevant catalog item."""

    users: np.ndarray
    hist_n: np.ndarray
    n_rel: np.ndarray
    top: np.ndarray        # (n, K) recommended item ids
    hits: np.ndarray       # (n, K) bool
    tier_hits: np.ndarray  # (n, 3) relevant items retrieved, by item tier
    tier_rel: np.ndarray   # (n, 3) relevant items, by item tier

    def per_user(self) -> dict[str, np.ndarray]:
        return {
            "ndcg": M.ndcg_at_k(self.hits, self.n_rel),
            "recall": M.recall_at_k(self.hits, self.n_rel),
            "map": M.ap_at_k(self.hits, self.n_rel),
            "hit": M.hit_rate_at_k(self.hits, self.n_rel),
        }


def relevant_matrix(target: pd.DataFrame, catalog: np.ndarray, n_users: int, n_items: int) -> tuple[np.ndarray, int]:
    """Boolean user x item matrix of relevant (rating >= 4) catalog items; also the count dropped as off-catalog."""
    pos = target[target["rating"] >= REL_THRESHOLD]
    in_cat = catalog[pos["item"].to_numpy()]
    rel = np.zeros((n_users, n_items), dtype=bool)
    rel[pos["user"].to_numpy()[in_cat], pos["item"].to_numpy()[in_cat]] = True
    return rel, int((~in_cat).sum())


def rank_eval(scores: np.ndarray, hist: Interactions, target: pd.DataFrame, tiers: np.ndarray,
              fallback: np.ndarray | None = None, k: int = K) -> RankEval:
    """Rank the whole catalog for every user with a relevant held-out item and score the top k.

    Items the user already rated in `hist` and items outside the catalog are never recommended.
    Users with no history use `fallback` (a score vector or a full user x item matrix) when given.
    """
    rel, _ = relevant_matrix(target, hist.catalog, hist.n_users, hist.n_items)
    users = np.flatnonzero(rel.any(1))
    s = np.array(scores[users], dtype=float)
    cold = hist.user_counts[users] == 0
    if fallback is not None and cold.any():
        fb = np.asarray(fallback, dtype=float)
        s[cold] = fb if fb.ndim == 1 else fb[users[cold]]
    seen = hist.binary[users].toarray().astype(bool)
    s[seen] = -np.inf
    s[:, ~hist.catalog] = -np.inf
    top = np.argsort(-s, axis=1, kind="stable")[:, :k]
    rel_u = rel[users]
    hits = np.take_along_axis(rel_u, top, axis=1)
    tier_hits = np.zeros((len(users), 3))
    tier_rel = np.zeros((len(users), 3))
    for t in range(3):
        in_tier = tiers == t
        tier_rel[:, t] = rel_u[:, in_tier].sum(1)
        tier_hits[:, t] = (hits & in_tier[top]).sum(1)
    return RankEval(users, hist.user_counts[users], rel_u.sum(1), top, hits, tier_hits, tier_rel)


@dataclass
class RatingEval:
    users: np.ndarray
    sse: np.ndarray      # per-user sum of squared errors
    n: np.ndarray        # per-user number of test ratings
    hist_n: np.ndarray
    covered: np.ndarray  # per-user number of test ratings whose user and item are both known (no fallback needed)


def rating_eval(model, hist: Interactions, target: pd.DataFrame) -> RatingEval:
    u = target["user"].to_numpy()
    i = target["item"].to_numpy()
    r = target["rating"].to_numpy(float)
    pred = model.predict(u, i)
    err2 = (pred - r) ** 2
    both = (hist.user_counts[u] > 0) & hist.catalog[i]
    users = np.unique(u)
    pos = np.searchsorted(users, u)
    return RatingEval(
        users,
        np.bincount(pos, weights=err2, minlength=len(users)),
        np.bincount(pos, minlength=len(users)).astype(float),
        hist.user_counts[users],
        np.bincount(pos, weights=both.astype(float), minlength=len(users)),
    )


def val_ndcg(ev: RankEval) -> float:
    return float(M.ndcg_at_k(ev.hits, ev.n_rel).mean())
