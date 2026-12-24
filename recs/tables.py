"""Turn per-user test results into tables with bootstrap intervals over users."""

from __future__ import annotations

import numpy as np
import pandas as pd

from . import metrics as M
from .evaluate import SEGMENT_BINS, TIER_NAMES, RankEval, bin_label, segment_masks
from .pipeline import TestResult, Tuned
from .stats import UserBootstrap, ci

SEGMENTS = ("all", "cold", "sparse", "established", "warm")
RANK_METRICS = ("ndcg10", "recall10", "map10", "hit10", "coverage10", "novelty_bits", "head_share")
TARGET_MARGIN = 1.10
STREAMS = {name: i for i, name in enumerate(SEGMENTS + tuple(bin_label(*b) for b in SEGMENT_BINS) + ("rating_all",))}


def all_segments(hist_n: np.ndarray) -> dict[str, np.ndarray]:
    segs = segment_masks(hist_n)
    for lo, hi in SEGMENT_BINS:
        segs[bin_label(lo, hi)] = (hist_n >= lo) & (hist_n <= hi)
    return segs


def _check_same_users(rank: dict[str, RankEval]) -> RankEval:
    ref = next(iter(rank.values()))
    for ev in rank.values():
        assert np.array_equal(ev.users, ref.users), "models were scored on different users"
    return ref


def per_user_metrics(res: TestResult) -> dict[str, dict[str, np.ndarray]]:
    """model -> metric -> per-user array, for the users that have a relevant held-out item."""
    hist = res.hist
    active = (hist.user_counts > 0).sum()
    share = np.where(hist.catalog, hist.item_counts / max(active, 1), 1.0)
    is_head = res.tiers == 0
    out = {}
    for name, ev in res.rank.items():
        pu = ev.per_user()
        out[name] = {
            "ndcg10": pu["ndcg"], "recall10": pu["recall"], "map10": pu["map"], "hit10": pu["hit"],
            "novelty_bits": M.novelty_bits(ev.top, share), "head_share": M.head_share(ev.top, is_head),
        }
    return out


def ranking_table(res: TestResult, label: str, segments=None) -> pd.DataFrame:
    ref = _check_same_users(res.rank)
    pum = per_user_metrics(res)
    segs = all_segments(ref.hist_n)
    n_cat = int(res.hist.catalog.sum())
    rows = []
    for seg in segments or segs:
        mask = segs[seg]
        n = int(mask.sum())
        if n == 0:
            continue
        boot = UserBootstrap(n, stream=STREAMS[seg])
        for model, ev in res.rank.items():
            for metric in ("ndcg10", "recall10", "map10", "hit10", "novelty_bits", "head_share"):
                v = pum[model][metric][mask]
                lo, hi = ci(boot.means(v)) if n > 1 else (np.nan, np.nan)
                rows.append((label, model, seg, metric, float(v.mean()), lo, hi, n))
            top = ev.top[mask]
            cov = len(np.unique(top)) / n_cat
            # no interval: coverage counts distinct items, which a user bootstrap biases downward (duplicated users add no new items)
            lo = hi = np.nan
            rows.append((label, model, seg, "coverage10", cov, lo, hi, n))
    return pd.DataFrame(rows, columns=["protocol", "model", "segment", "metric", "value", "ci_low", "ci_high", "n_users"])


def rating_table(res: TestResult, label: str) -> pd.DataFrame:
    any_ev = next(iter(res.rating.values()))
    segs = all_segments(any_ev.hist_n)
    rows = []
    for seg in SEGMENTS:
        mask = segs[seg]
        if mask.sum() == 0:
            continue
        boot = UserBootstrap(int(mask.sum()), stream=STREAMS[seg] + 50)
        for model, ev in res.rating.items():
            sse, n, cov = ev.sse[mask], ev.n[mask], ev.covered[mask]
            lo, hi = ci(boot.rmse(sse, n))
            rows.append((label, model, seg, M.rmse(sse.sum(), int(n.sum())), lo, hi, int(mask.sum()), int(n.sum()), float(cov.sum() / n.sum())))
    return pd.DataFrame(rows, columns=["protocol", "model", "segment", "rmse", "ci_low", "ci_high", "n_users", "n_ratings", "share_user_and_item_known"])


def tier_table(res: TestResult, label: str) -> pd.DataFrame:
    ref = _check_same_users(res.rank)
    segs = segment_masks(ref.hist_n)
    rows = []
    for seg in ("all", "warm"):
        mask = segs[seg]
        if mask.sum() == 0:
            continue
        boot = UserBootstrap(int(mask.sum()), stream=STREAMS[seg] + 80)
        for model, ev in res.rank.items():
            for t, tname in enumerate(TIER_NAMES):
                num, den = ev.tier_hits[mask, t], ev.tier_rel[mask, t]
                if den.sum() == 0:
                    continue
                lo, hi = _safe_ratio_ci(boot, num, den)
                rows.append((label, model, seg, tname, float(num.sum() / den.sum()), lo, hi, int(den.sum())))
    return pd.DataFrame(rows, columns=["protocol", "model", "segment", "tier", "hit_rate10", "ci_low", "ci_high", "n_relevant"])


def _safe_ratio_ci(boot: UserBootstrap, num: np.ndarray, den: np.ndarray) -> tuple[float, float]:
    d = den[boot.idx].sum(1)
    ok = d > 0
    return ci(num[boot.idx].sum(1)[ok] / d[ok])


def target_rows(res: TestResult, tuned: Tuned, label: str, challenger: str, criterion: str, segment: str, baseline: str | None = None) -> dict:
    """Paired comparison of challenger against the validation-chosen better baseline."""
    base = baseline or tuned.baseline
    ref = _check_same_users(res.rank)
    mask = segment_masks(ref.hist_n)[segment]
    boot = UserBootstrap(int(mask.sum()), stream=STREAMS[segment])
    a = M.ndcg_at_k(res.rank[challenger].hits, res.rank[challenger].n_rel)[mask]
    b = M.ndcg_at_k(res.rank[base].hits, res.rank[base].n_rel)[mask]
    ma, mb = boot.means(a), boot.means(b)
    rel_lo, rel_hi = ci(ma / mb - 1)
    mar_lo, mar_hi = ci(ma - TARGET_MARGIN * mb)
    ratio = float(a.mean() / b.mean())
    verdict = "met (strict)" if mar_lo > 0 else ("met on point estimate only" if ratio >= TARGET_MARGIN else "not met")
    return {
        "protocol": label, "criterion": criterion, "segment": segment, "challenger": challenger, "baseline": base,
        "n_users": int(mask.sum()), "ndcg10_challenger": float(a.mean()), "ndcg10_baseline": float(b.mean()),
        "relative_improvement": ratio - 1, "rel_ci_low": rel_lo, "rel_ci_high": rel_hi,
        "margin_mean": float((a - TARGET_MARGIN * b).mean()), "margin_ci_low": mar_lo, "margin_ci_high": mar_hi,
        "verdict": verdict,
    }


def best_challenger(tuned: Tuned) -> str:
    cand = {k: v for k, v in tuned.val_ndcg.items() if k not in ("random", "popularity", "item_knn")}
    return max(cand, key=lambda k: (cand[k], k))


def comparison_table(res: TestResult, label: str) -> pd.DataFrame:
    """Every model against popularity, relative NDCG@10 change with a paired interval, per segment."""
    ref = _check_same_users(res.rank)
    segs = segment_masks(ref.hist_n)
    rows = []
    for seg in SEGMENTS:
        mask = segs[seg]
        if mask.sum() < 2:
            continue
        boot = UserBootstrap(int(mask.sum()), stream=STREAMS[seg])
        base = M.ndcg_at_k(res.rank["popularity"].hits, res.rank["popularity"].n_rel)[mask]
        mb = boot.means(base)
        for model, ev in res.rank.items():
            if model == "popularity":
                continue
            a = M.ndcg_at_k(ev.hits, ev.n_rel)[mask]
            lo, hi = ci(boot.means(a) / mb - 1) if base.mean() > 0 else (np.nan, np.nan)
            rows.append((label, model, seg, int(mask.sum()), float(a.mean()), float(base.mean()),
                         float(a.mean() / base.mean() - 1) if base.mean() > 0 else np.nan, lo, hi))
    return pd.DataFrame(rows, columns=["protocol", "model", "segment", "n_users", "ndcg10", "ndcg10_popularity", "relative_vs_popularity", "ci_low", "ci_high"])


def data_summary_row(res: TestResult, tuned: Tuned, label: str, dims_users: int, dims_items: int) -> dict:
    ref = _check_same_users(res.rank)
    segs = segment_masks(ref.hist_n)
    sizes = res.split.sizes()
    return {
        "protocol": label, "train_ratings": sizes["train"], "val_ratings": sizes["val"], "test_ratings": sizes["test"],
        "catalog_items_at_test": int(res.hist.catalog.sum()),
        "test_users_scored": len(ref.users), "cold": int(segs["cold"].sum()), "sparse": int(segs["sparse"].sum()),
        "established": int(segs["established"].sum()),
        "relevant_test_ratings": res.n_relevant, "relevant_off_catalog": res.off_catalog_relevant,
        "share_relevant_off_catalog": res.off_catalog_relevant / max(res.n_relevant, 1),
        "tuned_baseline": tuned.baseline, "tuned_beta": tuned.beta,
    }


def pairwise_als_table(res: TestResult, label: str) -> pd.DataFrame:
    """Implicit ALS minus every other model, NDCG@10, paired bootstrap over the same users."""
    ref = _check_same_users(res.rank)
    segs = segment_masks(ref.hist_n)
    rows = []
    for seg in ("all", "warm"):
        mask = segs[seg]
        if mask.sum() < 2:
            continue
        boot = UserBootstrap(int(mask.sum()), stream=STREAMS[seg] + 120)
        a = M.ndcg_at_k(res.rank["als"].hits, res.rank["als"].n_rel)[mask]
        for model, ev in res.rank.items():
            if model == "als":
                continue
            b = M.ndcg_at_k(ev.hits, ev.n_rel)[mask]
            lo, hi = ci(boot.means(a - b))
            rows.append((label, seg, model, int(mask.sum()), float(a.mean()), float(b.mean()), float((a - b).mean()), lo, hi))
    return pd.DataFrame(rows, columns=["protocol", "segment", "other_model", "n_users", "ndcg10_als", "ndcg10_other", "diff", "ci_low", "ci_high"])
