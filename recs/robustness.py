"""Protocol B robustness: other tie-break seeds (between-split variation) and a split that keeps timestamp groups whole.

The configuration tuned for protocol B is reused without re-tuning, so these rows show how much the headline
comparison moves with the split alone.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from . import SEED
from . import metrics as M
from .data import Dims
from .pipeline import Tuned, final_test
from .split import check_no_leakage, user_temporal_split
from .stats import ci, relative_change
from .tables import boot_for

TIE_SEEDS = [SEED + i for i in range(6)]  # the first is the protocol B split itself
ROBUST_MODELS = ("popularity", "item_knn", "pure_svd", "als", "ease")


def protocol_b_robustness(ratings: pd.DataFrame, users: pd.DataFrame, dims: Dims, tuned: Tuned, name: str = "user_temporal") -> pd.DataFrame:
    variants = [(f"random ties, seed {s}", s, False) for s in TIE_SEEDS] + [("timestamp groups kept whole", SEED, True)]
    rows = []
    for vname, seed, grouped in variants:
        sp = user_temporal_split(ratings, 0.1, 0.2, name, seed=seed, group_ties=grouped)
        check_no_leakage(sp, per_user=True, strict_per_user=grouped)
        res = final_test(sp, dims, users, tuned)
        ref = res.rank["popularity"]
        nd = {m: M.ndcg_at_k(res.rank[m].hits, res.rank[m].n_rel) for m in ROBUST_MODELS}
        boot = boot_for(ref.users)
        r_knn = relative_change(boot.means(nd["als"]), boot.means(nd["item_knn"]))
        r_pop = relative_change(boot.means(nd["als"]), boot.means(nd["popularity"]))
        rows.append((name, vname, seed, grouped, len(ref.users), *[float(nd[m].mean()) for m in ROBUST_MODELS],
                     float(nd["als"].mean() / nd["item_knn"].mean() - 1), *ci(r_knn),
                     float(nd["als"].mean() / nd["popularity"].mean() - 1), *ci(r_pop)))
    cols = ["protocol", "variant", "seed", "grouped", "scored_users", *[f"ndcg10_{m}" for m in ROBUST_MODELS],
            "als_vs_knn", "als_vs_knn_ci_low", "als_vs_knn_ci_high", "als_vs_popularity", "als_vs_pop_ci_low", "als_vs_pop_ci_high"]
    return pd.DataFrame(rows, columns=cols)
