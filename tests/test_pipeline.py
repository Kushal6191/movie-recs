"""End-to-end checks on real data (fast ones) and on the committed outputs."""

import json
import re
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from recs import metrics as M
from recs.data import dims, load_users
from recs.interactions import Interactions
from recs.pipeline import BETAS, CONSTRUCTORS, GRIDS, final_test, grid_points
from recs.report import OUT_FILES, PRIMARY, SECONDARY, SENSITIVITY, make_splits
from recs.split import Split, merge_history

ROOT = Path(__file__).resolve().parent.parent
RESULTS = ROOT / "results"
sys.path.insert(0, str(ROOT / "data"))
import fetch_data  # noqa: E402


def test_tune_never_touches_the_test_period(real_ratings, monkeypatch):
    """tune() must give identical answers whatever the test frame holds (empty, or poisoned with nonsense)."""
    import recs.pipeline as P

    sp = make_splits(real_ratings)[PRIMARY]
    blank = Split(sp.name, sp.train, sp.val, sp.test.iloc[0:0].copy())
    poisoned = Split(sp.name, sp.train, sp.val, pd.DataFrame({"user": [-1], "item": [-1], "rating": [99], "ts": [0]}))
    d, u = dims(real_ratings), load_users()
    # tiny grids keep this fast; the property under test does not depend on grid size
    monkeypatch.setattr(P, "GRIDS", {"item_mean": {"damping": [5]}, "item_knn": {"k": [50], "shrinkage": [10]}, "pure_svd": {"factors": [10]},
                                     "als": {"factors": [8], "reg": [10], "alpha": [5]}, "ease": {"reg": [500]}, "biased_mf": {"factors": [8], "reg": [0.1]}})
    monkeypatch.setattr(P, "DEMO_SHRINKAGE", [20])
    a, b = P.tune(blank, d, u, log=lambda *x: None), P.tune(poisoned, d, u, log=lambda *x: None)
    assert a.params == b.params and a.val_ndcg == b.val_ndcg and a.beta == b.beta and a.demo_shrinkage == b.demo_shrinkage


def test_final_fit_history_is_train_plus_validation_only(real_ratings):
    sp = make_splits(real_ratings)[PRIMARY]
    d = dims(real_ratings)
    hist = merge_history(sp.train, sp.val)
    inter = Interactions.from_frame(hist, d.n_users, d.n_items)
    test_pairs = set(zip(sp.test.user, sp.test.item))
    assert not test_pairs & set(zip(hist.user, hist.item))
    assert len(inter) == len(sp.train) + len(sp.val)
    assert set(np.flatnonzero(inter.catalog)) == set(hist.item)  # catalog = items rated before the test period


def test_als_on_real_data_is_deterministic(real_ratings):
    sp = make_splits(real_ratings)[PRIMARY]
    d = dims(real_ratings)
    tr = Interactions.from_frame(sp.train, d.n_users, d.n_items)
    kw = dict(factors=8, reg=10, alpha=5)
    a = CONSTRUCTORS["als"](kw).fit(tr).score_matrix()
    b = CONSTRUCTORS["als"](kw).fit(tr).score_matrix()
    assert np.array_equal(a, b)


def test_grids_are_what_the_protocol_says():
    assert GRIDS["als"] == {"factors": [8, 16, 32, 64], "reg": [1, 10, 50, 200], "alpha": [1, 5, 20, 60]}
    assert len(grid_points("als")) == 64 and BETAS[0] == 0.0 and BETAS[-1] == 1.0


# ---- committed outputs ------------------------------------------------------------------------------

def need_outputs():
    missing = [f for f in OUT_FILES if not (RESULTS / f).is_file()]
    assert not missing, f"missing committed outputs: {missing}"


def test_all_declared_outputs_are_committed():
    need_outputs()


def test_metric_intervals_are_ordered_and_values_are_in_range():
    need_outputs()
    m = pd.read_csv(RESULTS / "metrics.csv")
    with_ci = m[m.metric != "coverage10"]  # coverage is a point estimate: a user bootstrap would bias it downward
    assert (with_ci.ci_low <= with_ci.value + 1e-9).all() and (with_ci.value <= with_ci.ci_high + 1e-9).all()
    assert m[m.metric == "coverage10"].ci_low.isna().all()
    ranking = m[m.metric.isin(["ndcg10", "recall10", "map10", "hit10", "coverage10"])]
    assert ranking.value.between(0, 1).all()
    assert (m.n_users > 0).all()


def test_targets_verdicts_follow_the_declared_rule():
    need_outputs()
    t = pd.read_csv(RESULTS / "targets.csv")
    assert len(t) == 12 and set(t.protocol) == {PRIMARY, SENSITIVITY, SECONDARY}
    for r in t.itertuples():
        ratio = r.ndcg10_challenger / r.ndcg10_baseline
        assert ratio == pytest.approx(1 + r.relative_improvement, abs=1e-4)
        want = "met (strict)" if r.margin_ci_low > 0 else ("met on point estimate only" if ratio >= 1.10 else "not met")
        assert r.verdict == ("descriptive only" if r.criterion.startswith("D1") else want)


def test_chosen_settings_are_inside_the_declared_grids():
    need_outputs()
    chosen = json.loads((RESULTS / "chosen_settings.json").read_text())
    assert set(chosen) == {PRIMARY, SENSITIVITY, SECONDARY}
    for proto, c in chosen.items():
        for model, params in c["params"].items():
            assert params in grid_points(model), (proto, model)
        assert c["beta"] in BETAS


def test_tuning_log_has_one_row_per_grid_point():
    need_outputs()
    log = pd.read_csv(RESULTS / "tuning.csv")
    for proto in (PRIMARY, SENSITIVITY, SECONDARY):
        for model in ("als", "item_knn", "pure_svd", "ease", "item_mean", "biased_mf"):
            assert ((log.protocol == proto) & (log.model == model)).sum() == len(grid_points(model))


def test_validation_and_test_numbers_are_not_mixed():
    """tuning.csv holds validation numbers only; none of its columns is a test metric."""
    need_outputs()
    log = pd.read_csv(RESULTS / "tuning.csv")
    assert all(c.startswith(("val_", "protocol", "model", "params", "note")) for c in log.columns)
    abl = pd.read_csv(RESULTS / "ablation_als.csv")
    assert all(c.startswith(("val_", "protocol", "variant", "setting", "catalog", "delta", "is_default")) for c in abl.columns)


def test_first_run_record_is_kept_and_unchanged_in_shape():
    first = pd.read_csv(RESULTS / "first_run" / "targets.csv")
    assert len(first) == 9 and (RESULTS / "first_run" / "chosen_settings.json").is_file()


def test_readme_tables_are_the_generated_tables():
    need_outputs()
    blocks = (RESULTS / "readme_blocks.md").read_text()
    readme = (ROOT / "docs" / "FULL_REPORT.md").read_text()
    names = re.findall(r"<!-- BEGIN (\w+) -->", blocks)
    assert names
    embedded = re.findall(r"<!-- BEGIN (\w+) -->", readme)
    assert embedded, "README embeds no generated block"
    for name in embedded:
        pat = re.compile(rf"<!-- BEGIN {name} -->\n.*?\n<!-- END {name} -->", re.S)
        assert pat.search(blocks), name
        assert pat.search(readme).group(0) == pat.search(blocks).group(0), f"README block {name} is stale"


def test_committed_results_match_a_refit_of_the_chosen_settings(real_ratings):
    """Freshness check without re-tuning: refit the chosen settings on train+val, score the test period, compare to metrics.csv."""
    need_outputs()
    chosen = json.loads((RESULTS / "chosen_settings.json").read_text())[PRIMARY]
    sp = make_splits(real_ratings)[PRIMARY]
    d, users = dims(real_ratings), load_users()
    from recs.pipeline import Tuned

    t = Tuned(chosen["params"], chosen["beta"], chosen["demographic_shrinkage"], pd.DataFrame(), chosen["validation_ndcg10"], chosen["better_baseline_on_validation"])
    from threadpoolctl import threadpool_limits

    with threadpool_limits(limits=1):
        res = final_test(sp, d, users, t)
    m = pd.read_csv(RESULTS / "metrics.csv")
    m = m[(m.protocol == PRIMARY) & (m.segment == "all") & (m.metric == "ndcg10")].set_index("model").value
    for model, ev in res.rank.items():
        assert M.ndcg_at_k(ev.hits, ev.n_rel).mean() == pytest.approx(m[model], abs=2e-6), model


# ---- provenance and licence handling ---------------------------------------------------------------

def test_provenance_lists_every_checksum_in_the_fetch_script():
    text = (ROOT / "data" / "PROVENANCE.md").read_text()
    for name, (digest, size) in fetch_data.FILES.items():
        assert digest in text and f"{size:,}" in text, name
    for _repo, commit in fetch_data.MIRRORS:
        assert commit in text


def test_raw_data_is_not_tracked_by_git():
    out = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True)
    if out.returncode != 0:
        pytest.skip("not a git checkout")
    tracked = out.stdout.split()
    assert not any(f.startswith("data/raw/") or f.endswith(("u.data", "u.item", "u.user")) for f in tracked)
    assert "data/raw/" in (ROOT / ".gitignore").read_text()


def test_fetch_verification_rejects_a_modified_file(tmp_path):
    name, (_digest, size) = "u.user", fetch_data.FILES["u.user"]
    p = tmp_path / name
    p.write_bytes(b"x" * size)  # right size, wrong content
    assert not fetch_data.verify(p, name)
    p.write_bytes(b"short")
    assert not fetch_data.verify(p, name)
    assert not fetch_data.verify(tmp_path / "missing", name)


def test_real_files_match_pinned_checksums():
    from recs.data import RAW_DIR, data_available, require_data_env

    if not data_available():
        if require_data_env():
            pytest.fail("REQUIRE_DATA=1 but data/raw is missing")
        pytest.skip("data not fetched")
    for name in ("u.data", "u.item", "u.user"):
        assert fetch_data.verify(RAW_DIR / name, name)


def test_license_and_gitignore():
    lic = (ROOT / "LICENSE").read_text()
    assert lic.startswith("MIT License") and "Copyright (c) 2026 Kushal Swaraj Ankush" in lic


@pytest.mark.slow
def test_full_regeneration_matches_committed_outputs(tmp_path, real_ratings):
    import os

    if os.environ.get("RUN_SLOW") != "1":
        pytest.skip("set RUN_SLOW=1 to regenerate everything (roughly 6 to 15 minutes on two cores)")
    from threadpoolctl import threadpool_limits

    from recs.report import build

    with threadpool_limits(limits=1):
        build(tmp_path, log=lambda *a: None)
    for f in OUT_FILES:
        assert (tmp_path / f).read_bytes() == (RESULTS / f).read_bytes(), f


# ---- README claims that must stay true --------------------------------------------------------------

def test_readme_first_run_table_matches_the_kept_first_run():
    need_outputs()
    first = pd.read_csv(RESULTS / "first_run" / "targets.csv")
    final = pd.read_csv(RESULTS / "targets.csv")
    readme = (ROOT / "docs" / "FULL_REPORT.md").read_text()
    cell = lambda r: f"{r.relative_improvement * 100:+.1f}% ({r.rel_ci_low * 100:+.1f}% to {r.rel_ci_high * 100:+.1f}%)"
    for p, n in ((PRIMARY, "A"), (SENSITIVITY, "A'"), (SECONDARY, "B")):
        f = first[(first.protocol == p) & first.criterion.str.startswith("T1")].iloc[0]
        g = final[(final.protocol == p) & final.criterion.str.startswith("T1")].iloc[0]
        assert f"| {n} | {cell(f)} | {cell(g)} |" in readme


def test_readme_states_the_true_test_count():
    out = subprocess.run([sys.executable, "-m", "pytest", "--collect-only", "-q", "-p", "no:cacheprovider"], cwd=ROOT, capture_output=True, text=True)
    n = int(re.search(r"(\d+) tests? collected", out.stdout).group(1))
    assert f"{n} tests" in (ROOT / "docs" / "FULL_REPORT.md").read_text()


def test_readme_numbers_about_the_data_match_the_data(real_ratings):
    from recs.split import tied_share

    readme = (ROOT / "docs" / "FULL_REPORT.md").read_text()
    assert f"{tied_share(real_ratings) * 100:.1f}% of ratings share a timestamp" in readme
    assert "100,000 ratings" in readme and "943 users" in readme and "1,682 movies" in readme


def test_readme_discloses_the_first_run_commit():
    log = subprocess.run(["git", "log", "--format=%h %s"], cwd=ROOT, capture_output=True, text=True)
    if log.returncode != 0:
        pytest.skip("not a git checkout")
    short = re.search(r"git commit `([0-9a-f]{7})`", (ROOT / "docs" / "FULL_REPORT.md").read_text()).group(1)
    assert any(line.startswith(short) and "First full run" in line for line in log.stdout.splitlines())
