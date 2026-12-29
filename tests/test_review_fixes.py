"""Regression tests for the independent review: one or more per confirmed finding."""

import ast
import io
import tokenize
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from recs import metrics as M
from recs.baselines import DemographicPopularity, ItemMean, Popularity
from recs.data import Dims
from recs.evaluate import item_tiers, rank_eval, rating_eval, relevant_and_off
from recs.explicit import BiasedMF, BiasModel
from recs.interactions import Interactions
from recs.split import Split, boundary_ties, check_no_leakage, user_temporal_split
from recs.stats import UserBootstrap, ci, n_invalid, relative_change

from conftest import frame

ROOT = Path(__file__).resolve().parent.parent


def synthetic_users(n_users=40, per_user=32, seed=0):
    """Users with many tied timestamps (several ratings per second), like MovieLens."""
    rng = np.random.default_rng(seed)
    rows = []
    for u in range(n_users):
        items = rng.choice(60, per_user, replace=False)
        t0 = 1000 + 10 * u
        for j, i in enumerate(items):
            rows.append((u, int(i), int(rng.integers(1, 6)), t0 + j // 4))  # groups of 4 ratings share a timestamp (test_frac 0.2 of 30 = 6 cuts a group)
    return frame(rows)


# ---- M7: leakage checker ---------------------------------------------------------------------------

def test_leakage_checker_catches_train_later_than_validation_per_user():
    train = frame([(0, 0, 4, 5), (0, 1, 4, 6)])      # train is LATER than validation for user 0
    val = frame([(0, 2, 4, 1)])
    test = frame([(0, 3, 4, 9)])
    with pytest.raises(AssertionError, match="train rating is later than a val"):
        check_no_leakage(Split("bad", train, val, test), per_user=True)


def test_leakage_checker_rejects_empty_partitions_and_shared_pairs():
    ok = frame([(0, 0, 4, 1)])
    with pytest.raises(AssertionError, match="empty"):
        check_no_leakage(Split("e", ok, ok.iloc[0:0], frame([(0, 1, 4, 3)])))
    with pytest.raises(AssertionError, match="two parts"):
        check_no_leakage(Split("d", frame([(0, 0, 4, 1)]), frame([(0, 0, 4, 2)]), frame([(0, 1, 4, 3)])))


def test_global_split_requires_strict_ordering_and_per_user_ties_depend_on_strictness():
    a, b, c = frame([(0, 0, 4, 1)]), frame([(1, 1, 4, 1)]), frame([(2, 2, 4, 2)])
    with pytest.raises(AssertionError):
        check_no_leakage(Split("tie", a, b, c))  # train and validation share a timestamp
    tied = Split("t", frame([(0, 0, 4, 1)]), frame([(0, 1, 4, 1)]), frame([(0, 2, 4, 2)]))
    check_no_leakage(tied, per_user=True)  # random tie-break: non-strict is fine
    with pytest.raises(AssertionError):
        check_no_leakage(tied, per_user=True, strict_per_user=True)


# ---- H6: timestamp-group split ---------------------------------------------------------------------

def test_grouped_split_never_separates_a_timestamp_group():
    df = synthetic_users()
    sp = user_temporal_split(df, 0.1, 0.2, group_ties=True)
    check_no_leakage(sp, per_user=True, strict_per_user=True)
    assert boundary_ties(sp) == 0
    for u, g in df.groupby("user"):
        parts = {n: set(p[p.user == u]["ts"]) for n, p in (("train", sp.train), ("val", sp.val), ("test", sp.test))}
        assert not (parts["train"] & parts["val"] or parts["val"] & parts["test"] or parts["train"] & parts["test"])


def test_random_tie_split_depends_on_seed_but_not_on_row_order():
    df = synthetic_users()
    a = user_temporal_split(df, 0.1, 0.2, seed=1)
    b = user_temporal_split(df.sample(frac=1, random_state=5), 0.1, 0.2, seed=1)
    c = user_temporal_split(df, 0.1, 0.2, seed=2)
    key = lambda s: sorted(zip(s.test.user, s.test.item))
    assert key(a) == key(b) and key(a) != key(c)


# ---- M8: rank_eval cannot surface masked items ------------------------------------------------------

def test_rank_eval_rejects_users_with_fewer_than_k_candidates():
    hist = Interactions.from_frame(frame([(0, 0, 5, 1), (0, 1, 5, 2), (0, 2, 5, 3), (1, 3, 4, 4), (1, 4, 4, 5)]), 2, 5)
    target = frame([(0, 3, 5, 9)])  # user 0 saw 3 of 5 items: only 2 candidates, k=3 is impossible
    with pytest.raises(ValueError, match="fewer than 3"):
        rank_eval(np.ones((2, 5)), hist, target, item_tiers(hist), k=3)


# ---- M1: item mean evaluated for every user, not replaced by popularity -----------------------------

def test_item_mean_ranking_differs_from_popularity_for_cold_users():
    # item 0 is most popular but low rated, item 1 less popular but loved
    rows = [(u, 0, 2, u) for u in range(5)] + [(u, 1, 5, 10 + u) for u in range(2)] + [(0, 2, 3, 30), (5, 3, 3, 31)]
    hist = Interactions.from_frame(frame(rows), 7, 4)
    target = frame([(6, 1, 5, 99)])  # user 6 is cold
    pop = Popularity().fit(hist).score_matrix()
    mean = ItemMean(damping=1).fit(hist).score_matrix()
    ev_direct = rank_eval(mean, hist, target, item_tiers(hist), fallback=None, k=2)
    ev_fallback = rank_eval(mean, hist, target, item_tiers(hist), fallback=pop[0], k=2)
    assert ev_direct.top[0].tolist() != ev_fallback.top[0].tolist()
    assert ev_direct.top[0][0] == 1 and ev_fallback.top[0][0] == 0


def test_pipeline_evaluates_non_personalised_models_without_the_popularity_fallback():
    from recs.pipeline import NONPERSONAL

    assert set(NONPERSONAL) == {"item_mean", "biased_mf", "biased_mf_ndcg"}


# ---- M6: explicit MF defaults and ranking scores -----------------------------------------------------

def test_biased_mf_default_does_not_collapse_to_the_bias_model(toy):
    df, inter = toy
    mf = BiasedMF(factors=4).fit(inter)
    bias = BiasModel(10.0).fit(inter)
    assert BiasedMF().reg < 1.0
    assert not np.allclose(mf.score_matrix(), bias.score_matrix())


def test_score_matrices_are_unclipped_but_predictions_are_clipped():
    df = frame([(0, 0, 5, 1), (1, 0, 5, 2), (2, 0, 5, 3), (0, 1, 5, 4), (1, 1, 5, 5), (2, 1, 5, 6), (3, 0, 5, 7)])
    inter = Interactions.from_frame(df, 4, 2)
    m = BiasModel(damping=0.001).fit(inter)
    m.b_i = np.array([3.0, 2.0])  # force raw scores above 5
    m.b_u = np.zeros(4)
    raw = m.score_matrix()
    assert raw.max() > 5 and m.predict(np.array([0]), np.array([0]))[0] == 5.0
    assert len(np.unique(raw[0])) == 2  # items are still ranked, not tied at the clip


# ---- M4: bootstrap -----------------------------------------------------------------------------------

def test_identical_populations_get_identical_resamples():
    ids = np.array([5, 3, 9, 1, 7])
    a, b = UserBootstrap.for_users(ids, n_boot=50), UserBootstrap.for_users(ids[::-1].copy(), n_boot=50)
    assert np.array_equal(a.idx, b.idx)
    assert not np.array_equal(a.idx, UserBootstrap.for_users(np.array([5, 3, 9, 1, 8]), n_boot=50).idx)


def test_zero_denominator_resamples_are_nan_and_dropped():
    boot = UserBootstrap(3, n_boot=1)
    boot.idx = np.array([[0, 0, 0]])
    r = boot.ratio_of_sums(np.array([1.0, 2.0, 3.0]), np.array([0.0, 1.0, 1.0]))
    assert np.isnan(r).all() and n_invalid(r) == 1 and np.isnan(ci(r)).all()
    assert np.isnan(relative_change(np.array([1.0]), np.array([0.0]))).all()
    assert ci(np.array([np.nan, 1.0, 3.0]))[0] == pytest.approx(1.05)


def test_default_resample_count_is_ten_thousand():
    from recs.stats import N_BOOT

    assert N_BOOT == 10_000


# ---- L1 / L2: headline module ------------------------------------------------------------------------

def fstring_quote_reuse(src: str) -> list[int]:
    """Lines where a string literal inside an f-string replacement field uses the f-string's own quote.
    Legal on Python 3.12+, a SyntaxError on 3.11, so the project must not contain it (L1)."""
    import sys

    if sys.version_info < (3, 12):
        compile(src, "<src>", "exec")  # on 3.11 the offending code simply fails to compile
        return []
    bad, stack = [], []
    for t in tokenize.generate_tokens(io.StringIO(src).readline):
        if t.type == tokenize.FSTRING_START:
            stack.append(t.string[-1])
        elif t.type == tokenize.FSTRING_END:
            stack.pop()
        elif t.type == tokenize.STRING and stack and t.string[-1] == stack[-1]:
            bad.append(t.start[0])
    return bad


def test_fstring_checker_detects_the_original_bug():
    import sys

    bad = 'x = f"{r["diff"]:+.3f}"\n'
    ok = "x = f\"{r['diff']:+.3f}\"\n"
    if sys.version_info >= (3, 12):
        assert fstring_quote_reuse(bad) == [1]
    else:
        with pytest.raises(SyntaxError):
            fstring_quote_reuse(bad)
    assert fstring_quote_reuse(ok) == []


def test_no_source_file_reuses_an_fstring_quote():
    for p in list((ROOT / "recs").glob("*.py")) + list((ROOT / "app").glob("*.py")) + list((ROOT / "tests").glob("*.py")) + [ROOT / "run.py"]:
        if p.name == "test_review_fixes.py":
            continue  # contains the bad snippet on purpose
        assert fstring_quote_reuse(p.read_text()) == [], p.name


def test_sources_compile_under_python_311_if_available():
    import shutil
    import subprocess

    exe = shutil.which("python3.11")
    if exe is None:
        pytest.skip("python3.11 not installed here (CI runs the whole suite on 3.11)")
    r = subprocess.run([exe, "-m", "py_compile", *map(str, (ROOT / "recs").glob("*.py"))], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr


def test_headline_helpers_derive_their_wording_from_numbers():
    from recs.headline import cold_arithmetic, ordering, vs_target

    assert "above" in vs_target(0.2, 0.12, 0.3) and "below" in vs_target(0.02, 0.0, 0.08)
    assert "contains" in vs_target(0.05, 0.01, 0.12) and "point estimate is below" in vs_target(0.05, 0.01, 0.12)
    assert "point estimate is above" in vs_target(0.3, 0.0, 0.6)
    assert "unresolved" in ordering(-0.1, 0.1) and "first" in ordering(0.01, 0.1) and "second" in ordering(-0.1, -0.01)
    a = cold_arithmetic(n_all=390, pop_all=0.2623, n_cold=269, pop_cold=0.3155)
    assert a["cold_user_share"] == pytest.approx(269 / 390)
    assert a["cold_ndcg_share"] == pytest.approx(269 * 0.3155 / (390 * 0.2623))
    need = (1.1 * 390 * 0.2623 - 269 * 0.3155) / (390 * 0.2623 - 269 * 0.3155) - 1  # needed warm sum, by hand
    assert a["required_warm_gain"] == pytest.approx(need) and 0.55 < need < 0.62


def committed_tables():
    r = ROOT / "results"
    names = {"summary": "data_summary", "metrics": "metrics", "rmse": "rmse", "rmse_diff": "rmse_paired_differences", "tiers": "item_tiers",
             "vs_pop": "vs_popularity", "paired": "paired_comparisons", "targets": "targets", "tuning": "tuning", "ablation": "ablation_als",
             "penalty": "popularity_penalty", "sensitivity": "sensitivity", "eligibility": "eligibility", "forward": "forward_chaining",
             "forward_windows": "forward_chaining_windows", "robustness": "protocol_b_robustness"}
    return {k: pd.read_csv(r / f"{v}.csv") for k, v in names.items()}


def test_headline_conclusions_flip_when_the_tables_flip():
    """L2: contradictory tables must give the opposite sentences, because nothing verbal is hard-coded."""
    from recs.headline import headline_block
    from recs.report import PRIMARY

    T = committed_tables()
    base = headline_block(T)
    t = T["targets"]
    m = (t.protocol == PRIMARY) & t.criterion.str.startswith("T1")
    t.loc[m, ["rel_ci_low", "rel_ci_high", "relative_improvement"]] = [0.12, 0.30, 0.20]
    flipped = headline_block(T)
    assert "the whole interval is above the target" in flipped and "the whole interval is above the target" not in base
    pen = T["penalty"]
    pm = (pen.protocol == PRIMARY) & (pen.segment == "warm")
    before = "exceeded the 5% tolerance" in base
    pen.loc[pm, "relative_change"] = -0.01 if before else -0.30
    assert ("exceeded the 5% tolerance" in headline_block(T)) != before
    T["forward"]["rel_ci_low"] = -1.0
    assert "No bucket with at least" in headline_block(T)


# ---- H5 / L3: eligibility and fallback accounting -----------------------------------------------------

def test_relevant_and_off_counts_unreachable_positives():
    hist = Interactions.from_frame(frame([(0, 0, 5, 1), (1, 1, 5, 2)]), 3, 4)
    target = frame([(0, 1, 5, 9), (0, 3, 5, 9), (0, 2, 2, 9), (2, 3, 4, 9)])  # items 2 and 3 are off catalog
    rel, off = relevant_and_off(target, hist.catalog, 3, 4)
    assert rel[0].nonzero()[0].tolist() == [1] and off.tolist() == [1, 0, 1]


def test_serving_population_includes_users_without_eligible_positives():
    hist = Interactions.from_frame(frame([(0, 0, 4, 1), (0, 1, 4, 2), (1, 2, 4, 3), (1, 3, 4, 4)]), 3, 6)
    target = frame([(0, 2, 5, 20), (1, 5, 2, 21), (2, 4, 1, 22)])  # users 1 and 2 have no eligible positive
    ev = rank_eval(np.random.default_rng(0).random((3, 6)), hist, target, item_tiers(hist), k=2)
    assert ev.serve_users.tolist() == [0, 1, 2] and ev.users.tolist() == [0]
    assert ev.serve_top.shape == (3, 2) and ev.serve_n_rel.tolist() == [1, 0, 0]


def test_rating_eval_reports_fallback_rates_not_just_coverage():
    hist = Interactions.from_frame(frame([(0, 0, 4, 1), (0, 1, 2, 2)]), 3, 3)
    ev = rating_eval(BiasModel(1.0).fit(hist), hist, frame([(0, 0, 5, 9), (0, 2, 1, 9), (2, 1, 3, 9)]))
    assert ev.n_both_known.sum() == 1 and ev.n_user_known.sum() == 2 and ev.n_item_known.sum() == 2


# ---- H2: forward chaining --------------------------------------------------------------------------

def _forward_inputs(ratings):
    from recs.pipeline import Tuned
    from recs.split import chronological_split

    users = pd.DataFrame({"user": range(40), "age": 20 + np.arange(40), "gender": np.where(np.arange(40) % 2, "F", "M"), "occupation": "x"})
    tuned = Tuned({"item_knn": {"k": 5, "shrinkage": 1.0}, "pure_svd": {"factors": 3}, "als": {"factors": 3, "reg": 1.0, "alpha": 1.0}, "ease": {"reg": 10.0}},
                  0.0, 20.0, pd.DataFrame(), {}, "popularity")
    return chronological_split(ratings, 0.5, 0.1), Dims(40, 60), users, tuned


def synthetic_time(n_users=40, per_user=25, seed=3):
    rng = np.random.default_rng(seed)
    rows = [(u, int(i), int(rng.integers(1, 6)), int(rng.integers(0, 600))) for u in range(n_users) for i in rng.choice(60, per_user, replace=False)]
    return frame(rows)


def test_forward_chaining_windows_use_only_earlier_ratings():
    from recs.forward import N_WINDOWS, forward_chain

    ratings = synthetic_time()
    sp, d, users, tuned = _forward_inputs(ratings)
    base, wins = forward_chain(ratings, sp, d, users, tuned)
    from recs.forward import window_edges

    t_val_end = int(sp.val["ts"].max())
    last_start = window_edges(ratings[ratings["ts"] > t_val_end]["ts"].to_numpy())[-2]
    assert len(wins) == N_WINDOWS
    scrambled = ratings.copy()
    late = scrambled["ts"] > last_start
    scrambled.loc[late, "rating"] = 6 - scrambled.loc[late, "rating"]  # rewrite the LAST window's labels only
    again, _ = forward_chain(scrambled, sp, d, users, tuned)
    pd.testing.assert_frame_equal(base[base["window"] < N_WINDOWS].reset_index(drop=True), again[again["window"] < N_WINDOWS].reset_index(drop=True))


def test_forward_prior_ratings_grow_with_the_window():
    from recs.forward import forward_chain

    ratings = synthetic_time()
    units, _ = forward_chain(ratings, *_forward_inputs(ratings))
    first = units[units.window == units.window.min()].set_index("user").prior_ratings
    last = units[units.window == units.window.max()].set_index("user").prior_ratings
    common = first.index.intersection(last.index)
    assert (last[common] >= first[common]).all() and (last[common] > first[common]).any()


def test_forward_table_buckets_cover_every_user_window_once():
    from recs.forward import BUCKETS, forward_chain, forward_table

    ratings = synthetic_time()
    units, _ = forward_chain(ratings, *_forward_inputs(ratings))
    pop = forward_table(units).query("model == 'popularity'")
    assert pop[pop.prior_ratings != "all"].n_user_windows.sum() == len(units) == pop[pop.prior_ratings == "all"].n_user_windows.iloc[0]
    assert len(BUCKETS) == 5


# ---- M3: missing demographics ----------------------------------------------------------------------------

def test_demographic_model_with_missing_demographics_equals_global_popularity(toy):
    df, inter = toy
    users = pd.DataFrame({"user": range(6), "age": [np.nan] * 6, "gender": [None] * 6})
    s = DemographicPopularity(users, 20.0).fit(inter).score_matrix()
    assert np.allclose(s, s[0]) and np.allclose(s[0], inter.item_counts / inter.item_counts.sum())


# ---- H3 / M2 -----------------------------------------------------------------------------------------------

def test_beta_rule_is_stated_on_warm_users_in_the_pipeline_source():
    src = (ROOT / "recs" / "pipeline.py").read_text()
    assert "val_ndcg10_warm" in src and "BETA_TOLERANCE" in src


def test_t3_is_selected_on_validation_among_eligible_models():
    from recs.pipeline import T3_ELIGIBLE, Tuned
    from recs.tables import best_challenger

    val = {"popularity": 0.9, "item_knn": 0.8, "als": 0.30, "ease": 0.31, "pure_svd": 0.2, "item_mean": 0.1, "als_poppen": 0.29, "biased_mf_ndcg": 0.05}
    assert best_challenger(Tuned({}, 0.0, None, pd.DataFrame(), val, "item_knn")) == "ease"  # baselines are never T3 challengers
    assert "popularity" not in T3_ELIGIBLE and "item_knn" not in T3_ELIGIBLE and "als_demo" not in T3_ELIGIBLE


def test_committed_targets_mark_best_on_test_as_descriptive_only():
    t = pd.read_csv(ROOT / "results" / "targets.csv")
    d = t[t.criterion.str.startswith("D1")]
    assert len(d) == 3 and (d.verdict == "descriptive only").all()
    assert not t[~t.criterion.str.startswith("D1")].verdict.eq("descriptive only").any()


def test_protocol_text_does_not_claim_the_router_was_pre_declared():
    text = (ROOT / "PROTOCOL.md").read_text()
    assert "in the original declared list" not in text.replace("not in the original declared list", "")


# ---- committed outputs for H4 / H6 / M4 / M1 / M5 --------------------------------------------------------

def test_committed_robustness_covers_seeds_and_the_grouped_variant():
    r = pd.read_csv(ROOT / "results" / "protocol_b_robustness.csv")
    assert (~r.grouped).sum() == 6 and r.grouped.sum() == 1 and r[~r.grouped].seed.nunique() == 6


def test_paired_outcomes_file_matches_the_scored_users():
    pu = pd.read_csv(ROOT / "results" / "per_user_ndcg.csv")
    summ = pd.read_csv(ROOT / "results" / "data_summary.csv").set_index("protocol")
    for proto, n in summ.test_users_scored.items():
        assert (pu.protocol == proto).sum() == n
    assert {"ndcg10_als", "ndcg10_popularity", "ndcg10_als_demo", "ndcg10_pop_demo"} <= set(pu.columns)


def test_item_mean_cold_results_no_longer_equal_popularity():
    m = pd.read_csv(ROOT / "results" / "metrics.csv")
    g = m[(m.protocol == "chrono_60_10_30") & (m.segment == "cold") & (m.metric == "ndcg10")].set_index("model").value
    assert g["item_mean"] != g["popularity"]


def test_same_users_get_the_same_interval_in_t1_and_t2_of_protocol_b():
    """M4: T1 (all) and T2 (warm) of protocol B are the same 909 users, so the CIs must coincide."""
    t = pd.read_csv(ROOT / "results" / "targets.csv")
    b = t[(t.protocol == "user_temporal") & t.criterion.str[:2].isin(["T1", "T2"])]
    assert b.n_users.nunique() == 1
    assert b.rel_ci_low.nunique() == 1 and b.rel_ci_high.nunique() == 1


def test_readme_never_reads_non_significance_as_equivalence():
    text = (ROOT / "docs" / "FULL_REPORT.md").read_text().lower()
    assert "level with pure" not in text and "not evidence that they are equivalent" in text
