"""Run every protocol and write all committed outputs (tables, charts, report) into one directory."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

from . import plots
from .data import RAW_DIR, dims, load_ratings, load_users
from .evaluate import SEGMENT_BINS, bin_label
from .pipeline import als_ablations, final_test, tune
from .split import Split, boundary_ties, check_no_leakage, chronological_split, tied_share, user_temporal_split
from .robustness import protocol_b_robustness
from .forward import forward_chain, forward_table
from .tables import (all_segments, best_challenger, best_on_test, comparison_table, data_summary_row, eligibility_table, paired_table,
                     penalty_table, per_user_table, ranking_table, rating_table, rmse_diff_table, sensitivity_table, target_rows, tier_table)

PRIMARY = "chrono_60_10_30"
SENSITIVITY = "chrono_70_10_20"
SECONDARY = "user_temporal"
OUT_FILES = (
    "data_summary.csv", "tuning.csv", "ablation_als.csv", "metrics.csv", "rmse.csv", "item_tiers.csv",
    "vs_popularity.csv", "paired_comparisons.csv", "rmse_paired_differences.csv", "popularity_penalty.csv", "sensitivity.csv", "eligibility.csv",
    "per_user_ndcg.csv", "forward_chaining.csv", "forward_chaining_windows.csv", "protocol_b_robustness.csv", "targets.csv", "chosen_settings.json", "report.md", "readme_blocks.md",
    "ndcg_segments.svg", "ndcg_user_temporal.svg", "accuracy_vs_coverage.svg", "ndcg_by_history.svg",
    "hit_rate_by_tier.svg", "ablation_als.svg",
)


def make_splits(ratings: pd.DataFrame) -> dict[str, Split]:
    splits = {
        PRIMARY: chronological_split(ratings, 0.6, 0.1, PRIMARY),
        SENSITIVITY: chronological_split(ratings, 0.7, 0.1, SENSITIVITY),
        SECONDARY: user_temporal_split(ratings, 0.1, 0.2, SECONDARY),
    }
    check_no_leakage(splits[PRIMARY])
    check_no_leakage(splits[SENSITIVITY])
    check_no_leakage(splits[SECONDARY], per_user=True)
    return splits


def build(out_dir: Path, raw_dir: Path = RAW_DIR, log=print) -> dict:
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    ratings = load_ratings(raw_dir)
    users = load_users(raw_dir)
    d = dims(ratings)
    splits = make_splits(ratings)

    from concurrent.futures import ProcessPoolExecutor
    import multiprocessing as mp

    jobs = [(name, sp, d, users, name, ratings) for name, sp in splits.items()]
    log("tuning on validation, then scoring the test period once per protocol")
    with ProcessPoolExecutor(max_workers=min(3, len(jobs)), mp_context=mp.get_context("spawn")) as pool:
        outs = list(pool.map(_run_protocol, jobs))
    tuned = {o[0]: o[1] for o in outs}
    results = {o[0]: o[2] for o in outs}
    ablation = next(o[3] for o in outs if o[3] is not None)
    fwd_units, fwd_windows = next(o[4] for o in outs if o[4] is not None)
    robust = next(o[5] for o in outs if o[5] is not None)
    for name in splits:
        log(f"  {name}: baseline on validation = {tuned[name].baseline}, beta = {tuned[name].beta}, params = {tuned[name].params}")

    summary = pd.DataFrame([data_summary_row(results[n], tuned[n], n, d.n_users, d.n_items) for n in splits])
    summary["boundary_tie_users"] = [boundary_ties(splits[n]) for n in splits]
    summary["share_ratings_tied_with_same_user"] = tied_share(ratings)
    metrics = pd.concat([ranking_table(results[n], n) for n in splits], ignore_index=True)
    rmse = pd.concat([rating_table(results[n], n) for n in splits], ignore_index=True)
    tiers = pd.concat([tier_table(results[n], n) for n in splits], ignore_index=True)
    vs_pop = pd.concat([comparison_table(results[n], n) for n in splits], ignore_index=True)
    paired = pd.concat([paired_table(results[n], n) for n in splits], ignore_index=True)
    rmse_diff = pd.concat([rmse_diff_table(results[n], n) for n in splits], ignore_index=True)
    penalty = pd.concat([penalty_table(results[n], n) for n in splits], ignore_index=True)
    sens = pd.concat([sensitivity_table(results[n], n) for n in splits], ignore_index=True)
    elig = pd.concat([eligibility_table(results[n], n) for n in splits], ignore_index=True)
    per_user = pd.concat([per_user_table(results[n], n) for n in splits], ignore_index=True)
    forward = forward_table(fwd_units)
    tuning = pd.concat([tuned[n].log for n in splits], ignore_index=True)

    targets = []
    for n in splits:
        t = tuned[n]
        targets.append(target_rows(results[n], t, n, "als", "T1 ALS vs better baseline, all users", "all"))
        targets.append(target_rows(results[n], t, n, "als", "T2 ALS vs better baseline, warm users", "warm"))
        targets.append(target_rows(results[n], t, n, best_challenger(t), "T3 best eligible model by validation vs better baseline, all users", "all"))
        targets.append(target_rows(results[n], t, n, best_on_test(results[n]), "D1 best eligible model on test (descriptive only), all users", "all", descriptive=True))
    targets = pd.DataFrame(targets)

    chosen = {n: {"params": tuned[n].params, "beta": tuned[n].beta, "demographic_shrinkage": tuned[n].demo_shrinkage,
                  "better_baseline_on_validation": tuned[n].baseline, "validation_ndcg10": tuned[n].val_ndcg} for n in splits}

    # ---- write -----------------------------------------------------------------------------------
    def write_csv(df: pd.DataFrame, name: str):
        df.to_csv(out_dir / name, index=False, float_format="%.6f")

    for df, name in ((summary, "data_summary.csv"), (tuning, "tuning.csv"), (ablation, "ablation_als.csv"), (metrics, "metrics.csv"),
                     (rmse, "rmse.csv"), (tiers, "item_tiers.csv"), (vs_pop, "vs_popularity.csv"), (paired, "paired_comparisons.csv"),
                     (rmse_diff, "rmse_paired_differences.csv"), (penalty, "popularity_penalty.csv"), (sens, "sensitivity.csv"), (elig, "eligibility.csv"),
                     (per_user, "per_user_ndcg.csv"), (forward, "forward_chaining.csv"), (fwd_windows, "forward_chaining_windows.csv"),
                     (robust, "protocol_b_robustness.csv"), (targets, "targets.csv")):
        write_csv(df, name)
    (out_dir / "chosen_settings.json").write_text(json.dumps(chosen, indent=2, sort_keys=True, default=_jsonable) + "\n")

    res_a = results[PRIMARY]
    segs_a = all_segments(next(iter(res_a.rank.values())).hist_n)
    ns = {k: int(v.sum()) for k, v in segs_a.items()}
    (out_dir / "ndcg_segments.svg").write_text(plots.ndcg_segments(metrics, PRIMARY, ns))
    ref_b = next(iter(results[SECONDARY].rank.values()))
    (out_dir / "ndcg_user_temporal.svg").write_text(plots.single_panel(metrics, SECONDARY, "all", "Test NDCG@10, per-user holdout, randomised timestamp ties (protocol B)", len(ref_b.users)))
    beta_sweep = tuning[(tuning.protocol == PRIMARY) & (tuning.model == "als_poppen")].copy()
    beta_sweep["beta"] = [json.loads(p)["beta"] for p in beta_sweep.params]
    (out_dir / "accuracy_vs_coverage.svg").write_text(plots.accuracy_vs_coverage(metrics, PRIMARY, beta_sweep))
    bins = [bin_label(*b) for b in SEGMENT_BINS]
    (out_dir / "ndcg_by_history.svg").write_text(plots.ndcg_by_history(metrics, PRIMARY, ["popularity", "item_knn", "als", "ease", "demographic_popularity"], bins, ns))
    tier_n = {t: int(tiers[(tiers.protocol == PRIMARY) & (tiers.segment == "all") & (tiers.tier == t) & (tiers.model == "popularity")].n_relevant.iloc[0]) for t in ("head", "mid", "tail")}
    (out_dir / "hit_rate_by_tier.svg").write_text(plots.tier_hit_rates(tiers, PRIMARY, ["popularity", "item_knn", "als", "ease", "als_poppen"], "all", tier_n))
    (out_dir / "ablation_als.svg").write_text(plots.ablation_chart(ablation))

    from .markdown import readme_blocks, report_md

    T = {"summary": summary, "metrics": metrics, "rmse": rmse, "rmse_diff": rmse_diff, "tiers": tiers, "vs_pop": vs_pop, "paired": paired, "targets": targets,
         "tuning": tuning, "ablation": ablation, "penalty": penalty, "sensitivity": sens, "eligibility": elig, "forward": forward,
         "forward_windows": fwd_windows, "robustness": robust}
    (out_dir / "readme_blocks.md").write_text(readme_blocks(T))
    (out_dir / "report.md").write_text(report_md(T, tuned))
    return {"summary": summary, "metrics": metrics, "rmse": rmse, "tiers": tiers, "vs_pop": vs_pop, "targets": targets,
            "ablation": ablation, "tables": T, "tuned": tuned, "results": results, "splits": splits}


def _run_protocol(job):
    """One worker: tune on validation, evaluate test once, and (primary protocol only) run the validation ablations."""
    from threadpoolctl import threadpool_limits

    name, sp, d, users, _, ratings = job
    with threadpool_limits(limits=1):
        t = tune(sp, d, users, log=lambda *a: None)
        r = final_test(sp, d, users, t)
        abl = als_ablations(sp, d, t) if name == PRIMARY else None
        fwd = forward_chain(ratings, sp, d, users, t) if name == PRIMARY else None
        rob = protocol_b_robustness(ratings, users, d, t, name) if name == SECONDARY else None
    return name, t, r, abl, fwd, rob


def _jsonable(o):
    if isinstance(o, (np.floating, np.integer)):
        return o.item()
    raise TypeError(type(o))
