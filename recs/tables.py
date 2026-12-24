"""Turn per-user test results into tables with bootstrap intervals over users.

Every interval is a percentile interval of a user bootstrap with B = 10,000 resamples, and the resample indices
depend only on the set of users, so two tables on the same population are paired and agree with each other.
These intervals describe sampling variation of the users for ONE fixed split, tuned configuration and seed; they do
not include variation from tuning, initialisation, or the choice of split (see the seed and split robustness tables).
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from . import metrics as M
from .evaluate import SEGMENT_BINS, TIER_NAMES, RankEval, bin_label, relevant_and_off, segment_masks
from .pipeline import T3_ELIGIBLE, TestResult, Tuned
from .stats import UserBootstrap, ci, n_invalid, relative_change

SEGMENTS = ("all", "cold", "sparse", "established", "warm")
TARGET_MARGIN = 1.10


def boot_for(users: np.ndarray) -> UserBootstrap:
    return UserBootstrap.for_users(users)


def all_segments(hist_n: np.ndarray) -> dict[str, np.ndarray]:
    segs = segment_masks(hist_n)
    for lo, hi in SEGMENT_BINS:
        segs[bin_label(lo, hi)] = (hist_n >= lo) & (hist_n <= hi)
    return segs


def _check_same_users(rank: dict[str, RankEval]) -> RankEval:
    ref = next(iter(rank.values()))
    for ev in rank.values():
        assert np.array_equal(ev.users, ref.users), "models were scored on different users"
        assert np.array_equal(ev.serve_users, ref.serve_users), "models served different users"
    return ref


def per_user_metrics(res: TestResult) -> dict[str, dict[str, np.ndarray]]:
    """model -> metric -> per-user array, for the users that have an eligible relevant held-out item."""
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


def ranking_table(res: TestResult, label: str) -> pd.DataFrame:
    """Accuracy metrics average over evaluable users; coverage is computed over ALL served users of the segment."""
    ref = _check_same_users(res.rank)
    pum = per_user_metrics(res)
    segs = all_segments(ref.hist_n)
    serve_segs = all_segments(ref.serve_hist_n)
    n_cat = int(res.hist.catalog.sum())
    rows = []
    for seg, mask in segs.items():
        n = int(mask.sum())
        if n == 0:
            continue
        boot = boot_for(ref.users[mask])
        for model, ev in res.rank.items():
            for metric in ("ndcg10", "recall10", "map10", "hit10", "novelty_bits", "head_share"):
                v = pum[model][metric][mask]
                lo, hi = ci(boot.means(v)) if n > 1 else (np.nan, np.nan)
                rows.append((label, model, seg, metric, float(v.mean()), lo, hi, n))
            top = ev.serve_top[serve_segs[seg]]
            # no interval: coverage counts distinct items, which a user bootstrap biases downward
            rows.append((label, model, seg, "coverage10", len(np.unique(top)) / n_cat, np.nan, np.nan, int(serve_segs[seg].sum())))
    return pd.DataFrame(rows, columns=["protocol", "model", "segment", "metric", "value", "ci_low", "ci_high", "n_users"])


# which of the three kinds of information each rating predictor needs (used for its own fallback rate)
NEEDS = {"global_mean": (), "item_mean": ("item",), "user_mean": ("user",), "bias": ("user", "item"), "biased_mf": ("user", "item")}


def rating_table(res: TestResult, label: str) -> pd.DataFrame:
    any_ev = next(iter(res.rating.values()))
    segs = all_segments(any_ev.hist_n)
    rows = []
    for seg in SEGMENTS:
        mask = segs[seg]
        if mask.sum() == 0:
            continue
        boot = boot_for(any_ev.users[mask])
        for model, ev in res.rating.items():
            sse, n = ev.sse[mask], ev.n[mask]
            lo, hi = ci(boot.rmse(sse, n))
            share = {"user": ev.n_user_known[mask].sum() / n.sum(), "item": ev.n_item_known[mask].sum() / n.sum(), "both": ev.n_both_known[mask].sum() / n.sum()}
            need = NEEDS[model]
            full = {"user": ev.n_user_known[mask], "item": ev.n_item_known[mask]}
            if len(need) == 0:
                fallback = 0.0
            elif len(need) == 2:
                fallback = 1 - share["both"]
            else:
                fallback = 1 - full[need[0]].sum() / n.sum()
            rows.append((label, model, seg, M.rmse(sse.sum(), int(n.sum())), lo, hi, int(mask.sum()), int(n.sum()),
                         share["user"], share["item"], share["both"], float(fallback)))
    return pd.DataFrame(rows, columns=["protocol", "model", "segment", "rmse", "ci_low", "ci_high", "n_users", "n_ratings",
                                       "share_user_known", "share_item_known", "share_both_known", "share_predictions_using_fallback"])


RMSE_PAIRS = (("bias", "item_mean"), ("biased_mf", "bias"), ("biased_mf", "item_mean"))


def rmse_diff_table(res: TestResult, label: str) -> pd.DataFrame:
    """Paired bootstrap of the RMSE difference (first minus second); negative favours the first model."""
    any_ev = next(iter(res.rating.values()))
    segs = all_segments(any_ev.hist_n)
    rows = []
    for seg in ("all", "cold", "warm"):
        mask = segs[seg]
        if mask.sum() < 2:
            continue
        boot = boot_for(any_ev.users[mask])
        for a, b in RMSE_PAIRS:
            ea, eb = res.rating[a], res.rating[b]
            ra, rb = boot.rmse(ea.sse[mask], ea.n[mask]), boot.rmse(eb.sse[mask], eb.n[mask])
            lo, hi = ci(ra - rb)
            va, vb = M.rmse(ea.sse[mask].sum(), int(ea.n[mask].sum())), M.rmse(eb.sse[mask].sum(), int(eb.n[mask].sum()))
            rows.append((label, seg, a, b, int(mask.sum()), va, vb, va - vb, lo, hi))
    return pd.DataFrame(rows, columns=["protocol", "segment", "model_a", "model_b", "n_users", "rmse_a", "rmse_b", "diff", "ci_low", "ci_high"])


def tier_table(res: TestResult, label: str) -> pd.DataFrame:
    """Pooled hit rate: relevant items retrieved / relevant items, summed over users; interval by user bootstrap."""
    ref = _check_same_users(res.rank)
    segs = segment_masks(ref.hist_n)
    rows = []
    for seg in ("all", "warm"):
        mask = segs[seg]
        if mask.sum() == 0:
            continue
        boot = boot_for(ref.users[mask])
        for model, ev in res.rank.items():
            for t, tname in enumerate(TIER_NAMES):
                num, den = ev.tier_hits[mask, t], ev.tier_rel[mask, t]
                if den.sum() == 0:
                    continue
                lo, hi = ci(boot.ratio_of_sums(num, den))
                rows.append((label, model, seg, tname, float(num.sum() / den.sum()), lo, hi, int(den.sum())))
    return pd.DataFrame(rows, columns=["protocol", "model", "segment", "tier", "hit_rate10", "ci_low", "ci_high", "n_relevant"])


def _ndcg(res: TestResult, model: str) -> np.ndarray:
    ev = res.rank[model]
    return M.ndcg_at_k(ev.hits, ev.n_rel)


def target_rows(res: TestResult, tuned: Tuned, label: str, challenger: str, criterion: str, segment: str,
                baseline: str | None = None, descriptive: bool = False) -> dict:
    """Paired comparison of challenger against the validation-chosen better baseline."""
    base = baseline or tuned.baseline
    ref = _check_same_users(res.rank)
    mask = segment_masks(ref.hist_n)[segment]
    boot = boot_for(ref.users[mask])
    a, b = _ndcg(res, challenger)[mask], _ndcg(res, base)[mask]
    ma, mb = boot.means(a), boot.means(b)
    rel = relative_change(ma, mb)
    rel_lo, rel_hi = ci(rel)
    mar_lo, mar_hi = ci(ma - TARGET_MARGIN * mb)
    ratio = float(a.mean() / b.mean())
    verdict = "descriptive only" if descriptive else ("met (strict)" if mar_lo > 0 else ("met on point estimate only" if ratio >= TARGET_MARGIN else "not met"))
    return {
        "protocol": label, "criterion": criterion, "segment": segment, "challenger": challenger, "baseline": base,
        "n_users": int(mask.sum()), "ndcg10_challenger": float(a.mean()), "ndcg10_baseline": float(b.mean()),
        "relative_improvement": ratio - 1, "rel_ci_low": rel_lo, "rel_ci_high": rel_hi,
        "margin_mean": float((a - TARGET_MARGIN * b).mean()), "margin_ci_low": mar_lo, "margin_ci_high": mar_hi,
        "invalid_resamples": n_invalid(rel), "verdict": verdict,
    }


def best_challenger(tuned: Tuned) -> str:
    """T3: the eligible model with the best VALIDATION NDCG@10 (ties go to the earlier model in T3_ELIGIBLE)."""
    cand = {k: tuned.val_ndcg[k] for k in T3_ELIGIBLE if k in tuned.val_ndcg}
    return max(cand, key=lambda k: (cand[k], -T3_ELIGIBLE.index(k)))  # ties: the earlier model in the eligible list


def best_on_test(res: TestResult) -> str:
    """Descriptive only: the eligible model with the best TEST NDCG@10. Not a selection."""
    cand = {k: float(_ndcg(res, k).mean()) for k in T3_ELIGIBLE if k in res.rank}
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
        boot = boot_for(ref.users[mask])
        base = _ndcg(res, "popularity")[mask]
        mb = boot.means(base)
        for model in res.rank:
            if model == "popularity":
                continue
            a = _ndcg(res, model)[mask]
            rel = relative_change(boot.means(a), mb)
            lo, hi = ci(rel)
            rows.append((label, model, seg, int(mask.sum()), float(a.mean()), float(base.mean()),
                         float(a.mean() / base.mean() - 1) if base.mean() > 0 else np.nan, lo, hi, n_invalid(rel)))
    return pd.DataFrame(rows, columns=["protocol", "model", "segment", "n_users", "ndcg10", "ndcg10_popularity", "relative_vs_popularity", "ci_low", "ci_high", "invalid_resamples"])


PAIRS = (
    [("als", m) for m in ("item_knn", "pure_svd", "ease", "popularity", "biased_mf_ndcg")]
    + [("pop_demo", "popularity"), ("pop_demo", "als"), ("als_demo", "popularity"), ("als_demo", "pop_demo"), ("als_demo", "als"), ("als_demo_missing50", "als_demo"), ("als_demo_missing50", "popularity")]
)


def paired_table(res: TestResult, label: str) -> pd.DataFrame:
    """NDCG@10 difference (a minus b), paired bootstrap over the same users."""
    ref = _check_same_users(res.rank)
    segs = segment_masks(ref.hist_n)
    rows = []
    for seg in ("all", "cold", "warm"):
        mask = segs[seg]
        if mask.sum() < 2:
            continue
        boot = boot_for(ref.users[mask])
        for a_name, b_name in PAIRS:
            if a_name not in res.rank or b_name not in res.rank:
                continue
            a, b = _ndcg(res, a_name)[mask], _ndcg(res, b_name)[mask]
            lo, hi = ci(boot.means(a - b))
            rows.append((label, seg, a_name, b_name, int(mask.sum()), float(a.mean()), float(b.mean()), float((a - b).mean()), lo, hi))
    return pd.DataFrame(rows, columns=["protocol", "segment", "model_a", "model_b", "n_users", "ndcg10_a", "ndcg10_b", "diff", "ci_low", "ci_high"])


def penalty_table(res: TestResult, label: str) -> pd.DataFrame:
    """ALS with and without the popularity penalty, per segment, with paired intervals (overall hides the warm-user cost)."""
    ref = _check_same_users(res.rank)
    pum = per_user_metrics(res)
    segs = all_segments(ref.hist_n)
    serve_segs = all_segments(ref.serve_hist_n)
    n_cat = int(res.hist.catalog.sum())
    rows = []
    for seg in ("all", "cold", "warm", "sparse", "established"):
        mask = segs[seg]
        if mask.sum() < 2:
            continue
        boot = boot_for(ref.users[mask])
        a, b = pum["als_poppen"], pum["als"]
        d_nd = a["ndcg10"][mask] - b["ndcg10"][mask]
        d_nov = a["novelty_bits"][mask] - b["novelty_bits"][mask]
        rel = relative_change(boot.means(a["ndcg10"][mask]), boot.means(b["ndcg10"][mask]))
        cov = lambda m: len(np.unique(res.rank[m].serve_top[serve_segs[seg]])) / n_cat
        rows.append((label, seg, int(mask.sum()), float(b["ndcg10"][mask].mean()), float(a["ndcg10"][mask].mean()), float(d_nd.mean()), *ci(boot.means(d_nd)),
                     float(a["ndcg10"][mask].mean() / b["ndcg10"][mask].mean() - 1) if b["ndcg10"][mask].mean() > 0 else np.nan, *ci(rel),
                     float(b["novelty_bits"][mask].mean()), float(a["novelty_bits"][mask].mean()), *ci(boot.means(d_nov)), cov("als"), cov("als_poppen")))
    return pd.DataFrame(rows, columns=["protocol", "segment", "n_users", "ndcg10_als", "ndcg10_penalised", "ndcg10_diff", "diff_ci_low", "diff_ci_high",
                                       "relative_change", "rel_ci_low", "rel_ci_high", "novelty_als", "novelty_penalised", "novelty_diff_ci_low",
                                       "novelty_diff_ci_high", "coverage10_als", "coverage10_penalised"])


SENS_MODELS = ("popularity", "item_knn", "pure_svd", "als", "ease", "als_poppen", "als_demo")


def sensitivity_table(res: TestResult, label: str) -> pd.DataFrame:
    """NDCG@10 under other readings of 'relevant' and other user populations (observed ratings reflect exposure, so
    the direction of any bias in the main metric is unknown; these show how much the ordering depends on it)."""
    ref = _check_same_users(res.rank)
    rel, _ = relevant_and_off(res.target, res.hist.catalog, res.hist.n_users, res.hist.n_items)
    nonhead = rel & (res.tiers != 0)[None, :]
    su = ref.serve_users
    variants = {}
    n_rel = ref.serve_n_rel
    variants["main (eligible positives)"] = (n_rel > 0, None, n_rel)
    nh_n = nonhead[su].sum(1)
    variants["positives on mid and tail items only"] = (nh_n > 0, nonhead, nh_n)
    variants["off-catalog positives counted as unreachable"] = (n_rel + ref.serve_n_off > 0, None, n_rel + ref.serve_n_off)
    for name, lo, hi in (("1-2 eligible positives", 1, 2), ("3-9 eligible positives", 3, 9), ("10+ eligible positives", 10, 10**9)):
        variants[name] = ((n_rel >= lo) & (n_rel <= hi), None, n_rel)
    rows = []
    for vname, (mask, relmat, nrel) in variants.items():
        if mask.sum() < 2:
            continue
        boot = boot_for(su[mask])
        for model in SENS_MODELS:
            if model not in res.rank:
                continue
            ev = res.rank[model]
            hits = ev.serve_hits if relmat is None else np.take_along_axis(relmat[su], ev.serve_top, axis=1)
            v = M.ndcg_at_k(hits[mask], nrel[mask])
            lo_, hi_ = ci(boot.means(v))
            rows.append((label, vname, model, int(mask.sum()), float(v.mean()), lo_, hi_))
    return pd.DataFrame(rows, columns=["protocol", "variant", "model", "n_users", "ndcg10", "ci_low", "ci_high"])


def eligibility_table(res: TestResult, label: str) -> pd.DataFrame:
    """Who is in the evaluation: users and ratings at each stage, by history segment."""
    ref = _check_same_users(res.rank)
    hn = ref.serve_hist_n
    segs = segment_masks(hn)
    n_pos = (res.target["rating"] >= 4).groupby(res.target["user"]).sum().reindex(ref.serve_users, fill_value=0).to_numpy()
    stages = {
        "users with any held-out rating": np.ones(len(hn), bool),
        "... with at least one positive (rating 4 or 5)": n_pos > 0,
        "... with at least one eligible positive (item in catalog): scored": ref.serve_n_rel > 0,
        "... positives all off catalog: not scored": (n_pos > 0) & (ref.serve_n_rel == 0),
        "... no positive at all: not scored": n_pos == 0,
    }
    rows = []
    for stage, m in stages.items():
        rows.append((label, "users", stage, *[int((m & segs[s]).sum()) for s in ("all", "cold", "sparse", "established")]))
    t = res.target
    rows.append((label, "ratings", "held-out ratings", len(t), *[int(np.isin(t["user"], ref.serve_users[segs[s]]).sum()) for s in ("cold", "sparse", "established")]))
    pos = t[t["rating"] >= 4]
    rows.append((label, "ratings", "positive held-out ratings", len(pos), *[int(np.isin(pos["user"], ref.serve_users[segs[s]]).sum()) for s in ("cold", "sparse", "established")]))
    off = pos[~res.hist.catalog[pos["item"].to_numpy()]]
    rows.append((label, "ratings", "positives on off-catalog items (unreachable)", len(off), *[int(np.isin(off["user"], ref.serve_users[segs[s]]).sum()) for s in ("cold", "sparse", "established")]))
    return pd.DataFrame(rows, columns=["protocol", "unit", "stage", "all", "cold", "sparse", "established"])


def per_user_table(res: TestResult, label: str) -> pd.DataFrame:
    """Per-user paired outcomes (NDCG@10 per model) for the scored users; derived statistics only, no ratings."""
    ref = _check_same_users(res.rank)
    df = pd.DataFrame({"protocol": label, "user": ref.users + 1, "history_ratings": ref.hist_n, "eligible_positives": ref.n_rel})
    for model in res.rank:
        df[f"ndcg10_{model}"] = _ndcg(res, model)
    return df


def data_summary_row(res: TestResult, tuned: Tuned, label: str, dims_users: int, dims_items: int) -> dict:
    ref = _check_same_users(res.rank)
    segs = segment_masks(ref.hist_n)
    sizes = res.split.sizes()
    return {
        "protocol": label, "train_ratings": sizes["train"], "val_ratings": sizes["val"], "test_ratings": sizes["test"],
        "catalog_items_at_test": int(res.hist.catalog.sum()),
        "test_users_scored": len(ref.users), "cold": int(segs["cold"].sum()), "sparse": int(segs["sparse"].sum()),
        "established": int(segs["established"].sum()),
        "test_users_served": len(ref.serve_users),
        "relevant_test_ratings": res.n_relevant, "relevant_off_catalog": res.off_catalog_relevant,
        "share_relevant_off_catalog": res.off_catalog_relevant / max(res.n_relevant, 1),
        "tuned_baseline": tuned.baseline, "tuned_beta": tuned.beta,
    }
