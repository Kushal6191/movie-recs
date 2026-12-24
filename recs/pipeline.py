"""Tune on validation, refit on train + validation, score the test period once."""

from __future__ import annotations

import itertools
import json
from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from .als import ImplicitALS
from .baselines import EASE, DemographicPopularity, ItemKNN, ItemMean, Popularity, PureSVD, Random
from .data import Dims
from .evaluate import RankEval, RatingEval, item_tiers, rank_eval, rating_eval, relevant_matrix, val_ndcg
from .explicit import BiasedMF, BiasModel, GlobalMean, MeanBy
from .interactions import Interactions
from .split import Split, merge_history
from . import metrics as M

GRIDS: dict[str, dict[str, list]] = {
    "item_mean": {"damping": [1, 5, 10, 25, 50, 100, 200]},
    "item_knn": {"k": [10, 20, 50, 100, 200, 400, 800], "shrinkage": [0, 10, 50]},
    "pure_svd": {"factors": [5, 10, 20, 50, 100]},
    "als": {"factors": [8, 16, 32, 64], "reg": [1, 10, 50, 200], "alpha": [1, 5, 20, 60]},
    "ease": {"reg": [10, 100, 500, 1000, 3000]},
    "biased_mf": {"factors": [8, 16, 32], "reg": [0.02, 0.05, 0.1, 0.2, 0.5, 1, 2]},
}
BETAS = [0.0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.8, 1.0]
BETA_TOLERANCE = 0.95
DEMO_SHRINKAGE = [5, 20, 100, 500, 2000]
SEED_MISSING = 4242
ALS_ITERATIONS = 15
BIAS_DAMPING = 10.0

CONSTRUCTORS = {
    "item_mean": lambda p: ItemMean(**p),
    "item_knn": lambda p: ItemKNN(**p),
    "pure_svd": lambda p: PureSVD(**p),
    "als": lambda p: ImplicitALS(iterations=ALS_ITERATIONS, **p),
    "ease": lambda p: EASE(**p),
    "biased_mf": lambda p: BiasedMF(iterations=ALS_ITERATIONS, damping=BIAS_DAMPING, **p),
}
CONSTRUCTORS["biased_mf_ndcg"] = CONSTRUCTORS["biased_mf"]  # same family, configuration chosen on validation NDCG@10
GRID_OF = {"biased_mf_ndcg": "biased_mf"}
NONPERSONAL = ("item_mean", "biased_mf", "biased_mf_ndcg")  # evaluated directly for every user: no popularity fallback
T3_ELIGIBLE = ("item_mean", "pure_svd", "als", "ease", "als_poppen", "biased_mf_ndcg")  # models selected on validation NDCG@10
DEMO_MISSING_FRACTION = 0.5


def grid_points(name: str) -> list[dict]:
    g = GRIDS[GRID_OF.get(name, name)]
    return [dict(zip(g, v)) for v in itertools.product(*g.values())]


def popularity_penalty(scores: np.ndarray, counts: np.ndarray, beta: float) -> np.ndarray:
    """Divide non-negative scores by count^beta (negative scores are clipped to 0 first)."""
    return np.maximum(scores, 0.0) / np.maximum(counts, 1.0)[None, :] ** beta


@dataclass
class Tuned:
    """Everything chosen on validation, plus the validation log."""

    params: dict[str, dict]
    beta: float
    demo_shrinkage: float | None
    log: pd.DataFrame
    val_ndcg: dict[str, float]
    baseline: str  # better of popularity / item_knn on validation


def _frames(split: Split, dims: Dims, which: str) -> tuple[Interactions, pd.DataFrame]:
    if which == "val":
        return Interactions.from_frame(split.train, dims.n_users, dims.n_items), split.val
    hist = merge_history(split.train, split.val)
    return Interactions.from_frame(hist, dims.n_users, dims.n_items), split.test


def tune(split: Split, dims: Dims, users: pd.DataFrame, log=print) -> Tuned:
    """Choose every hyperparameter on the validation period, fitting on train only. Never reads test."""
    hist, target = Interactions.from_frame(split.train, dims.n_users, dims.n_items), split.val
    tiers = item_tiers(hist)
    pop = hist.item_counts
    rows, best, val_scores = [], {}, {}

    def record(model_name, params, ndcg, recall, extra=None):
        rows.append({"protocol": split.name, "model": model_name, "params": json.dumps(params, sort_keys=True), "val_ndcg10": ndcg, "val_recall10": recall, **(extra or {})})

    pop_ev = rank_eval(Popularity().fit(hist).score_matrix(), hist, target, tiers, fallback=pop)
    record("popularity", {}, val_ndcg(pop_ev), float(M.recall_at_k(pop_ev.hits, pop_ev.n_rel).mean()))
    val_scores["popularity"] = val_ndcg(pop_ev)
    rnd_ev = rank_eval(Random().fit(hist).score_matrix(), hist, target, tiers)
    record("random", {}, val_ndcg(rnd_ev), float(M.recall_at_k(rnd_ev.hits, rnd_ev.n_rel).mean()))
    val_scores["random"] = val_ndcg(rnd_ev)

    for name in ("item_mean", "item_knn", "pure_svd", "als", "ease"):
        top, top_params = -1.0, None
        for p in grid_points(name):
            sc = CONSTRUCTORS[name](p).fit(hist).score_matrix()
            ev = rank_eval(sc, hist, target, tiers, fallback=None if name in NONPERSONAL else pop)
            n, r = val_ndcg(ev), float(M.recall_at_k(ev.hits, ev.n_rel).mean())
            record(name, p, n, r)
            if n > top:
                top, top_params = n, p
        best[name], val_scores[name] = top_params, top
        log(f"  [{split.name}] {name}: val NDCG@10 {top:.4f} with {top_params}")

    # explicit model: pick by validation RMSE; its ranking quality is only reported
    top_rmse, top_params, top_nd, nd_params = np.inf, None, -1.0, None
    for p in grid_points("biased_mf"):
        m = CONSTRUCTORS["biased_mf"](p).fit(hist)
        re = rating_eval(m, hist, target)
        rm = M.rmse(re.sse.sum(), int(re.n.sum()))
        ev = rank_eval(m.score_matrix(), hist, target, tiers, fallback=None)
        nd = val_ndcg(ev)
        record("biased_mf", p, nd, float(M.recall_at_k(ev.hits, ev.n_rel).mean()), {"val_rmse": rm})
        if rm < top_rmse:
            top_rmse, top_params = rm, p
        if nd > top_nd:
            top_nd, nd_params = nd, p
    best["biased_mf"], best["biased_mf_ndcg"], val_scores["biased_mf_ndcg"] = top_params, nd_params, top_nd
    log(f"  [{split.name}] biased_mf: val RMSE {top_rmse:.4f} with {top_params}")

    # popularity penalty on the tuned ALS: largest beta that keeps >= 95% of the beta=0 validation NDCG@10 among
    # users WITH history (cold users get the popularity ranking either way, so including them dilutes the cost)
    als_sc = CONSTRUCTORS["als"](best["als"]).fit(hist).score_matrix()
    per_beta, overall = [], []
    for b in BETAS:
        ev = rank_eval(popularity_penalty(als_sc, pop, b), hist, target, tiers, fallback=pop)
        warm = ev.hist_n >= 1
        nd_warm = float(M.ndcg_at_k(ev.hits[warm], ev.n_rel[warm]).mean()) if warm.any() else val_ndcg(ev)
        per_beta.append(nd_warm)
        record("als_poppen", {"beta": b}, val_ndcg(ev), float(M.recall_at_k(ev.hits, ev.n_rel).mean()),
               {"val_ndcg10_warm": nd_warm, "val_coverage10": float(len(np.unique(ev.serve_top)) / hist.catalog.sum())})
        overall.append(val_ndcg(ev))
    ok = [b for b, v in zip(BETAS, per_beta) if v >= BETA_TOLERANCE * per_beta[0]]
    beta = max(ok)
    val_scores["als_poppen"] = overall[BETAS.index(beta)]

    # demographic cold-start shrinkage: choose on the validation users with no history
    demo = None
    cold = hist.user_counts == 0
    if (np.isin(target["user"].to_numpy(), np.flatnonzero(cold))).any():
        top = -1.0
        for s in DEMO_SHRINKAGE:
            sc = DemographicPopularity(users, s).fit(hist).score_matrix()
            ev = rank_eval(sc, hist, target, tiers, fallback=None)  # the model's own cold-user ranking, not popularity
            mask = ev.hist_n == 0
            n = float(M.ndcg_at_k(ev.hits[mask], ev.n_rel[mask]).mean())
            record("demographic_popularity", {"shrinkage": s}, n, float(M.recall_at_k(ev.hits[mask], ev.n_rel[mask]).mean()), {"note": "cold validation users only"})
            if n > top:
                top, demo = n, s
        log(f"  [{split.name}] demographic popularity: shrinkage {demo}")

    baseline = "item_knn" if val_scores["item_knn"] > val_scores["popularity"] else "popularity"
    log(f"  [{split.name}] beta {beta}; better baseline on validation: {baseline}")
    return Tuned(best, beta, demo, pd.DataFrame(rows), val_scores, baseline)


@dataclass
class TestResult:
    """Output of the single test-period evaluation for one protocol."""

    split: Split
    hist: Interactions
    tiers: np.ndarray
    rank: dict[str, RankEval]
    rating: dict[str, RatingEval]
    off_catalog_relevant: int
    n_relevant: int
    models: dict = field(default_factory=dict)
    target: pd.DataFrame = None


RANK_MODELS = ("random", "popularity", "item_mean", "item_knn", "pure_svd", "als", "ease", "biased_mf", "als_poppen")


def final_test(split: Split, dims: Dims, users: pd.DataFrame, tuned: Tuned) -> TestResult:
    """Refit on train + validation with the validated settings and evaluate the test period."""
    hist, target = _frames(split, dims, "test")
    tiers = item_tiers(hist)
    pop = hist.item_counts
    rank: dict[str, RankEval] = {}
    models = {}

    def ev(name, scores, fallback=pop):
        rank[name] = rank_eval(scores, hist, target, tiers, fallback=fallback)

    ev("random", Random().fit(hist).score_matrix(), fallback=None)
    ev("popularity", Popularity().fit(hist).score_matrix())
    for name in ("item_mean", "item_knn", "pure_svd", "als", "ease", "biased_mf", "biased_mf_ndcg"):
        if name == "biased_mf_ndcg" and tuned.params[name] == tuned.params["biased_mf"]:
            models[name] = models["biased_mf"]
        else:
            models[name] = CONSTRUCTORS[name](tuned.params[name]).fit(hist)
        ev(name, models[name].score_matrix(), fallback=None if name in NONPERSONAL else pop)
    als_scores = models["als"].score_matrix()
    ev("als_poppen", popularity_penalty(als_scores, pop, tuned.beta))
    if tuned.demo_shrinkage is not None:
        demo = DemographicPopularity(users, tuned.demo_shrinkage).fit(hist)
        demo_scores = demo.score_matrix()
        ev("demographic_popularity", demo_scores, fallback=demo_scores)
        ev("als_demo", als_scores, fallback=demo_scores)
        ev("pop_demo", Popularity().fit(hist).score_matrix(), fallback=demo_scores)
        # demographics unavailable for a random half of the users: those users get the global share instead
        miss = np.random.default_rng(SEED_MISSING).random(len(users)) < DEMO_MISSING_FRACTION
        masked = users.copy()
        masked.loc[miss, ["age", "gender"]] = np.nan
        demo_m = DemographicPopularity(masked, tuned.demo_shrinkage).fit(hist).score_matrix()
        ev("als_demo_missing50", als_scores, fallback=demo_m)
    rating: dict[str, RatingEval] = {}
    for name, m in (("global_mean", GlobalMean()), ("item_mean", MeanBy("item")), ("user_mean", MeanBy("user")), ("bias", BiasModel(BIAS_DAMPING))):
        rating[name] = rating_eval(m.fit(hist), hist, target)
    rating["biased_mf"] = rating_eval(models["biased_mf"], hist, target)
    _, off = relevant_matrix(target, hist.catalog, dims.n_users, dims.n_items)
    n_rel = int((target["rating"] >= 4).sum())
    return TestResult(split, hist, tiers, rank, rating, off, n_rel, models, target)


ABLATION_SEEDS = [11, 12, 13, 14]


def als_ablations(split: Split, dims: Dims, tuned: Tuned) -> pd.DataFrame:
    """Vary one ALS choice at a time on the validation period (fit on train only). Nothing here reads test."""
    from .stats import UserBootstrap, ci

    hist, target = Interactions.from_frame(split.train, dims.n_users, dims.n_items), split.val
    tiers = item_tiers(hist)
    pop = hist.item_counts
    base = dict(tuned.params["als"])
    cache: dict[str, RankEval] = {}

    def run(variant: str, setting, params: dict, data: Interactions = hist, **extra):
        p = {**base, **params}
        model = ImplicitALS(iterations=extra.pop("iterations", ALS_ITERATIONS), **p, **extra).fit(data)
        # the user's own history for exclusion is always the full train history, even if training dropped low ratings
        cache[f"{variant}={setting}"] = rank_eval(model.score_matrix(), hist, target, tiers, fallback=pop)

    run("default", "tuned", {})
    ref = cache["default=tuned"]
    for f in (8, 16, 32, 64, 128):
        run("factors", f, {"factors": f})
    for r in (0.1, 1, 10, 50, 200):
        run("reg", r, {"reg": r})
    for a in (1, 5, 20, 60, 200):
        run("alpha", a, {"alpha": a})
    for it in (1, 3, 5, 15, 30):
        run("iterations", it, {}, iterations=it)
    run("weighting", "rating/3", {}, weighting="rating")
    run("training data", "ratings >= 4 only", {}, data=hist.filtered(hist.ratings >= 4))
    for sd in ABLATION_SEEDS:
        run("init seed", sd, {}, seed=sd)

    boot = UserBootstrap(len(ref.users), stream=7)
    ref_ndcg = M.ndcg_at_k(ref.hits, ref.n_rel)
    rows = []
    for key, ev in cache.items():
        variant, setting = key.split("=", 1)
        nd = M.ndcg_at_k(ev.hits, ev.n_rel)
        d = boot.means(nd - ref_ndcg)
        lo, hi = ci(d)
        rows.append({
            "protocol": split.name, "variant": variant, "setting": setting,
            "val_ndcg10": float(nd.mean()), "val_recall10": float(M.recall_at_k(ev.hits, ev.n_rel).mean()),
            "catalog_coverage10": float(len(np.unique(ev.serve_top)) / hist.catalog.sum()),
            "delta_ndcg_vs_default": float((nd - ref_ndcg).mean()), "delta_ci_low": lo, "delta_ci_high": hi,
            "is_default": bool(variant == "default" or (variant in base and str(base[variant]) == setting)
                               or (variant == "iterations" and setting == str(ALS_ITERATIONS))),
        })
    return pd.DataFrame(rows)
