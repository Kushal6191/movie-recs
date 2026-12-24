"""Forward-chaining evaluation: the test period is cut into consecutive windows; for each window every model is refit
on ALL ratings that precede the window (train, validation and earlier test windows) and is scored on that window.

So a user who is cold in the first window carries the ratings made in earlier windows into later ones, and every
recommendation uses only information that existed before its window started. Hyperparameters are the ones tuned on
validation for protocol A (no re-tuning). Within a window a user's own earlier ratings are not used (history ends
at the window start), which is conservative for users who rate in sessions.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from . import metrics as M
from .baselines import DemographicPopularity, Popularity
from .data import Dims
from .evaluate import item_tiers, rank_eval
from .interactions import Interactions
from .pipeline import CONSTRUCTORS, Tuned
from .split import Split
from .stats import ci, relative_change
from .tables import boot_for

N_WINDOWS = 6
BUCKETS = ((0, 0), (1, 5), (6, 19), (20, 49), (50, 10**9))
FC_MODELS = ("popularity", "item_knn", "pure_svd", "als", "ease", "demographic_popularity", "als_demo")


def bucket_label(lo: int, hi: int) -> str:
    return f"{lo}" if lo == hi else (f"{lo}+" if hi >= 10**9 else f"{lo}-{hi}")


def window_edges(test_ts: np.ndarray, n: int = N_WINDOWS) -> list[int]:
    """Timestamps t_0 < ... < t_n such that window j holds ratings with t_j < ts <= t_{j+1}; equal counts, cuts between timestamps."""
    ts = np.sort(test_ts)
    return [int(ts[0]) - 1] + [int(ts[min(len(ts) * (j + 1) // n, len(ts)) - 1]) for j in range(n)]


def forward_chain(ratings: pd.DataFrame, split: Split, dims: Dims, users: pd.DataFrame, tuned: Tuned) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Returns (per user-window outcomes, window description)."""
    t_val_end = int(split.val["ts"].max())
    test = ratings[ratings["ts"] > t_val_end]
    edges = window_edges(test["ts"].to_numpy())
    edges[0] = t_val_end  # the first window starts right after validation
    units, wins = [], []
    for j in range(N_WINDOWS):
        lo, hi = edges[j], edges[j + 1]
        target = test[(test["ts"] > lo) & (test["ts"] <= hi)]
        if target.empty or (j > 0 and hi <= lo):
            continue
        hist = Interactions.from_frame(ratings[ratings["ts"] <= lo], dims.n_users, dims.n_items)
        tiers, pop = item_tiers(hist), hist.item_counts
        demo = DemographicPopularity(users, tuned.demo_shrinkage).fit(hist).score_matrix()
        als = CONSTRUCTORS["als"](tuned.params["als"]).fit(hist).score_matrix()
        scores = {
            "popularity": (Popularity().fit(hist).score_matrix(), pop),
            "item_knn": (CONSTRUCTORS["item_knn"](tuned.params["item_knn"]).fit(hist).score_matrix(), pop),
            "pure_svd": (CONSTRUCTORS["pure_svd"](tuned.params["pure_svd"]).fit(hist).score_matrix(), pop),
            "als": (als, pop),
            "ease": (CONSTRUCTORS["ease"](tuned.params["ease"]).fit(hist).score_matrix(), pop),
            "demographic_popularity": (demo, demo),
            "als_demo": (als, demo),
        }
        evs = {m: rank_eval(sc, hist, target, tiers, fallback=fb) for m, (sc, fb) in scores.items()}
        ref = evs["popularity"]
        df = pd.DataFrame({"window": j + 1, "user": ref.users + 1, "prior_ratings": ref.hist_n, "eligible_positives": ref.n_rel})
        for m, ev in evs.items():
            df[f"ndcg10_{m}"] = M.ndcg_at_k(ev.hits, ev.n_rel)
        units.append(df)
        wins.append({"window": j + 1, "starts_after": pd.to_datetime(lo, unit="s").date().isoformat(), "ends": pd.to_datetime(hi, unit="s").date().isoformat(),
                     "held_out_ratings": len(target), "scored_users": len(ref.users)})
    return pd.concat(units, ignore_index=True), pd.DataFrame(wins)


def forward_table(units: pd.DataFrame, label: str = "chrono_60_10_30") -> pd.DataFrame:
    """NDCG@10 by number of prior ratings. Units are (user, window) pairs; intervals resample USERS (clusters)."""
    rows = []
    buckets = [(bucket_label(lo, hi), lo, hi) for lo, hi in BUCKETS] + [("all", 0, 10**9)]
    for name, lo, hi in buckets:
        u = units[(units["prior_ratings"] >= lo) & (units["prior_ratings"] <= hi)]
        if u.empty:
            continue
        ids, inv = np.unique(u["user"].to_numpy(), return_inverse=True)
        cnt = np.bincount(inv, minlength=len(ids)).astype(float)
        boot = boot_for(ids)
        sums, means = {}, {}
        for m in FC_MODELS:
            s = np.bincount(inv, weights=u[f"ndcg10_{m}"].to_numpy(), minlength=len(ids))
            sums[m] = s
            means[m] = boot.ratio_of_sums(s, cnt)
        pop_point = u["ndcg10_popularity"].mean()
        for m in FC_MODELS:
            point = float(u[f"ndcg10_{m}"].mean())
            rel = relative_change(means[m], means["popularity"])
            lo_, hi_ = ci(means[m])
            rl, rh = ci(rel)
            rows.append((label, name, m, len(u), len(ids), point, lo_, hi_,
                         float(point / pop_point - 1) if (m != "popularity" and pop_point > 0) else np.nan, rl if m != "popularity" else np.nan, rh if m != "popularity" else np.nan))
    return pd.DataFrame(rows, columns=["protocol", "prior_ratings", "model", "n_user_windows", "n_users", "ndcg10", "ci_low", "ci_high",
                                       "relative_vs_popularity", "rel_ci_low", "rel_ci_high"])
