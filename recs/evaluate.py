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
SEGMENT_BINS = ((0, 0), (1, 19), (20, 49), (50, 10**9))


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
    """Ranking outcomes.

    The `serve_*` arrays cover the whole serving population (every user with at least one held-out rating);
    the plain arrays are the evaluable subset (users with at least one relevant item in the catalog), which is
    what every accuracy metric averages over.
    """

    users: np.ndarray
    hist_n: np.ndarray
    n_rel: np.ndarray
    top: np.ndarray        # (n, K) recommended item ids
    hits: np.ndarray       # (n, K) bool
    tier_hits: np.ndarray  # (n, 3) relevant items retrieved, by item tier
    tier_rel: np.ndarray   # (n, 3) relevant items, by item tier
    serve_users: np.ndarray = None
    serve_hist_n: np.ndarray = None
    serve_top: np.ndarray = None
    serve_hits: np.ndarray = None
    serve_n_rel: np.ndarray = None   # eligible positives (rating >= 4, item in catalog)
    serve_n_off: np.ndarray = None   # positives on items outside the catalog (unreachable)

    def per_user(self) -> dict[str, np.ndarray]:
        return {
            "ndcg": M.ndcg_at_k(self.hits, self.n_rel),
            "recall": M.recall_at_k(self.hits, self.n_rel),
            "map": M.ap_at_k(self.hits, self.n_rel),
            "hit": M.hit_rate_at_k(self.hits, self.n_rel),
        }


def relevant_matrix(target: pd.DataFrame, catalog: np.ndarray, n_users: int, n_items: int) -> tuple[np.ndarray, int]:
    """Boolean user x item matrix of relevant (rating >= 4) catalog items; also the count dropped as off-catalog."""
    rel, off = relevant_and_off(target, catalog, n_users, n_items)
    return rel, int(off.sum())


def relevant_and_off(target: pd.DataFrame, catalog: np.ndarray, n_users: int, n_items: int) -> tuple[np.ndarray, np.ndarray]:
    """Relevant catalog matrix and, per user, the number of positives on items outside the catalog."""
    pos = target[target["rating"] >= REL_THRESHOLD]
    u, i = pos["user"].to_numpy(), pos["item"].to_numpy()
    in_cat = catalog[i]
    rel = np.zeros((n_users, n_items), dtype=bool)
    rel[u[in_cat], i[in_cat]] = True
    off = np.bincount(u[~in_cat], minlength=n_users)
    return rel, off


def rank_eval(scores: np.ndarray, hist: Interactions, target: pd.DataFrame, tiers: np.ndarray,
              fallback: np.ndarray | None = None, k: int = K) -> RankEval:
    """Rank the whole catalog for every serving user and score the top k.

    Items the user already rated in `hist` and items outside the catalog are never recommended; a user with fewer
    than k such candidates is an error (no masked item can ever appear in a list). Users with no history use
    `fallback` (a score vector or a full user x item matrix) when given.
    """
    rel, off = relevant_and_off(target, hist.catalog, hist.n_users, hist.n_items)
    serve = np.unique(target["user"].to_numpy())
    s = np.array(scores[serve], dtype=float)
    cold = hist.user_counts[serve] == 0
    if fallback is not None and cold.any():
        fb = np.asarray(fallback, dtype=float)
        s[cold] = fb if fb.ndim == 1 else fb[serve[cold]]
    s[hist.binary[serve].toarray().astype(bool)] = -np.inf
    s[:, ~hist.catalog] = -np.inf
    if (np.isfinite(s).sum(1) < k).any():
        raise ValueError(f"a user has fewer than {k} recommendable items")
    top = np.argsort(-s, axis=1, kind="stable")[:, :k]
    assert np.isfinite(np.take_along_axis(s, top, axis=1)).all(), "a masked item reached a top-k list"
    rel_s = rel[serve]
    hits = np.take_along_axis(rel_s, top, axis=1)
    n_rel = rel_s.sum(1)
    ev = n_rel > 0
    tier_hits = np.zeros((len(serve), 3))
    tier_rel = np.zeros((len(serve), 3))
    for t in range(3):
        in_tier = tiers == t
        tier_rel[:, t] = rel_s[:, in_tier].sum(1)
        tier_hits[:, t] = (hits & in_tier[top]).sum(1)
    hn = hist.user_counts[serve]
    return RankEval(serve[ev], hn[ev], n_rel[ev], top[ev], hits[ev], tier_hits[ev], tier_rel[ev],
                    serve, hn, top, hits, n_rel, off[serve])


@dataclass
class RatingEval:
    users: np.ndarray
    sse: np.ndarray          # per-user sum of squared errors
    n: np.ndarray            # per-user number of test ratings
    hist_n: np.ndarray
    n_user_known: np.ndarray  # per-user count of test ratings whose user has history
    n_item_known: np.ndarray  # ... whose item is in the catalog
    n_both_known: np.ndarray  # ... where both are known


def rating_eval(model, hist: Interactions, target: pd.DataFrame) -> RatingEval:
    u = target["user"].to_numpy()
    i = target["item"].to_numpy()
    r = target["rating"].to_numpy(float)
    err2 = (model.predict(u, i) - r) ** 2
    uk, ik = hist.user_counts[u] > 0, hist.catalog[i]
    users = np.unique(u)
    pos = np.searchsorted(users, u)
    cnt = lambda w: np.bincount(pos, weights=w.astype(float), minlength=len(users))
    return RatingEval(users, cnt(err2), cnt(np.ones(len(u))), hist.user_counts[users], cnt(uk), cnt(ik), cnt(uk & ik))


def val_ndcg(ev: RankEval) -> float:
    return float(M.ndcg_at_k(ev.hits, ev.n_rel).mean())
