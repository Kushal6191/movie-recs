"""Markdown tables generated from the result frames, so the README and report never hand-copy numbers."""

from __future__ import annotations

import pandas as pd

from .plots import LABELS

PRIMARY, SENSITIVITY, SECONDARY = "chrono_60_10_30", "chrono_70_10_20", "user_temporal"
PROTOCOL_LABEL = {PRIMARY: "A: chronological 60/10/30 (primary)", SENSITIVITY: "A': chronological 70/10/20 (sensitivity)", SECONDARY: "B: per-user holdout, randomised timestamp ties (secondary)"}
MAIN = ["random", "popularity", "item_mean", "item_knn", "pure_svd", "als", "ease", "biased_mf", "biased_mf_ndcg", "als_poppen", "demographic_popularity", "pop_demo", "als_demo", "als_demo_missing50"]


def _row(df: pd.DataFrame, **kw):
    m = pd.Series(True, index=df.index)
    for k, v in kw.items():
        m &= df[k] == v
    sub = df[m]
    return sub.iloc[0] if len(sub) else None


def ci_text(v: float, lo: float, hi: float, d: int = 3) -> str:
    return f"{v:.{d}f} ({lo:.{d}f} to {hi:.{d}f})"


def md_table(header: list[str], rows: list[list[str]], align: str | None = None) -> str:
    align = align or "l" + "r" * (len(header) - 1)
    sep = ["---:" if a == "r" else ":---" for a in align]
    lines = ["| " + " | ".join(header) + " |", "| " + " | ".join(sep) + " |"]
    lines += ["| " + " | ".join(r) + " |" for r in rows]
    return "\n".join(lines)


def ranking_block(metrics: pd.DataFrame, protocol: str, segment: str = "all") -> str:
    sub = metrics[(metrics.protocol == protocol) & (metrics.segment == segment)]
    rows = []
    for m in MAIN:
        r = {k: _row(sub, model=m, metric=k) for k in ("ndcg10", "recall10", "map10", "coverage10", "novelty_bits", "head_share")}
        if r["ndcg10"] is None:
            continue
        rows.append([LABELS[m], ci_text(r["ndcg10"].value, r["ndcg10"].ci_low, r["ndcg10"].ci_high),
                     ci_text(r["recall10"].value, r["recall10"].ci_low, r["recall10"].ci_high),
                     f"{r['map10'].value:.3f}", f"{r['coverage10'].value:.3f}", f"{r['novelty_bits'].value:.2f}", f"{r['head_share'].value:.2f}"])
    return md_table(["Model", "NDCG@10 (95% CI)", "Recall@10 (95% CI)", "MAP@10", "Coverage@10", "Novelty (bits)", "Head share"], rows)


def segment_block(metrics: pd.DataFrame, protocol: str) -> str:
    sub = metrics[(metrics.protocol == protocol) & (metrics.metric == "ndcg10")]
    segs = ["cold", "sparse", "established"]
    ns = {s: int(_row(sub, model="popularity", segment=s).n_users) if _row(sub, model="popularity", segment=s) is not None else 0 for s in segs}
    head = ["Model"] + [f"{s.capitalize()} (n={ns[s]})" for s in segs]
    rows = []
    for m in MAIN[1:]:
        cells = []
        for s in segs:
            r = _row(sub, model=m, segment=s)
            cells.append(ci_text(r.value, r.ci_low, r.ci_high) if r is not None else "n/a")
        if any(c != "n/a" for c in cells):
            rows.append([LABELS[m], *cells])
    return md_table(head, rows)


def target_block(targets: pd.DataFrame) -> str:
    rows = []
    for t in targets.itertuples():
        rows.append([PROTOCOL_LABEL[t.protocol].split(":")[0], t.criterion.split(" ")[0], t.segment, f"{LABELS[t.challenger]} vs {LABELS[t.baseline]}",
                     str(t.n_users), f"{t.ndcg10_challenger:.3f} / {t.ndcg10_baseline:.3f}",
                     f"{t.relative_improvement * 100:+.1f}% ({t.rel_ci_low * 100:+.1f}% to {t.rel_ci_high * 100:+.1f}%)",
                     f"{t.margin_ci_low:+.3f} to {t.margin_ci_high:+.3f}", t.verdict])
    return md_table(["Protocol", "Criterion", "Users", "Comparison", "n", "NDCG@10 (challenger / baseline)", "Relative change (95% CI)", "CI of NDCG - 1.10 x baseline", "Verdict"],
                    rows, "lllllrrrl")


def rmse_block(rmse: pd.DataFrame, protocol: str) -> str:
    sub = rmse[rmse.protocol == protocol]
    names = {"global_mean": "Global mean", "item_mean": "Item mean", "user_mean": "User mean", "bias": "Damped user + item bias", "biased_mf": "Biased matrix factorization"}
    rows = []
    for m, label in names.items():
        cells = []
        for s in ("all", "cold", "warm"):
            r = _row(sub, model=m, segment=s)
            cells.append(ci_text(r.rmse, r.ci_low, r.ci_high) if r is not None else "n/a")
        rows.append([label, *cells])
    a = _row(sub, model="bias", segment="all")
    return md_table(["Model", "All test ratings", "Cold users", "Warm users"], rows), a


def tier_block(tiers: pd.DataFrame, protocol: str, segment: str = "all") -> str:
    sub = tiers[(tiers.protocol == protocol) & (tiers.segment == segment)]
    rows = []
    for m in ("popularity", "item_knn", "als", "ease", "als_poppen"):
        cells = []
        for t in ("head", "mid", "tail"):
            r = _row(sub, model=m, tier=t)
            cells.append(ci_text(r.hit_rate10, r.ci_low, r.ci_high) if r is not None else "n/a")
        rows.append([LABELS[m], *cells])
    return md_table(["Model", "Head items", "Mid items", "Tail items"], rows)


def summary_block(summary: pd.DataFrame) -> str:
    rows = []
    for r in summary.itertuples():
        rows.append([PROTOCOL_LABEL[r.protocol], f"{r.train_ratings:,} / {r.val_ratings:,} / {r.test_ratings:,}", f"{r.catalog_items_at_test:,}",
                     str(r.test_users_scored), f"{r.cold} / {r.sparse} / {r.established}", f"{r.share_relevant_off_catalog * 100:.1f}%"])
    return md_table(["Protocol", "Ratings train / val / test", "Catalog at test", "Scored test users", "Cold / sparse / established", "Relevant test ratings off catalog"],
                    rows, "llrrrr")


def _pct(x: float) -> str:
    return f"{x * 100:+.1f}%"


def policy_block(vs_pop: pd.DataFrame, paired: pd.DataFrame, protocol: str) -> str:
    rows = []
    names = {"popularity": "Global popularity for everyone", "als": "ALS for users with history, popularity for cold users",
             "pop_demo": "Popularity for users with history, demographic popularity for cold users",
             "als_demo": "ALS for users with history, demographic popularity for cold users",
             "als_demo_missing50": "As above, but age and gender missing for a random half of the users"}
    for m, label in names.items():
        cells = []
        for seg in ("all", "cold", "warm"):
            if m == "popularity":
                r = _row(vs_pop, protocol=protocol, model="als", segment=seg)
                cells.append(f"{r.ndcg10_popularity:.3f}" if r is not None else "n/a")
            else:
                r = _row(vs_pop, protocol=protocol, model=m, segment=seg)
                cells.append(f"{r.ndcg10:.3f} ({_pct(r.relative_vs_popularity)}; {_pct(r.ci_low)} to {_pct(r.ci_high)})" if r is not None else "n/a")
        rows.append([label, *cells])
    return md_table(["Policy (NDCG@10, change vs popularity with 95% CI)", "All scored users", "Cold users", "Users with history"], rows)


def paired_block(paired: pd.DataFrame, protocol: str, segment: str = "all") -> str:
    sub = paired[(paired.protocol == protocol) & (paired.segment == segment)]
    rows = [[f"{LABELS[r.model_a]} minus {LABELS[r.model_b]}", f"{r.ndcg10_a:.3f} / {r.ndcg10_b:.3f}", ci_text(r.diff, r.ci_low, r.ci_high),
             "resolved" if (r.ci_low > 0 or r.ci_high < 0) else "unresolved"] for r in sub.itertuples()]
    return md_table(["Paired comparison", "NDCG@10 (a / b)", "Difference (95% CI)", "Ordering"], rows, "lrrl")


def penalty_block(penalty: pd.DataFrame, protocol: str) -> str:
    sub = penalty[penalty.protocol == protocol]
    rows = [[r.segment, str(r.n_users), f"{r.ndcg10_als:.3f}", f"{r.ndcg10_penalised:.3f}", f"{_pct(r.relative_change)} ({_pct(r.rel_ci_low)} to {_pct(r.rel_ci_high)})",
             f"{r.novelty_als:.2f} / {r.novelty_penalised:.2f}", f"{r.coverage10_als:.3f} / {r.coverage10_penalised:.3f}"] for r in sub.itertuples()]
    return md_table(["Users", "n", "NDCG@10 ALS", "NDCG@10 penalised", "Change (95% CI)", "Novelty bits ALS / penalised", "Coverage@10 ALS / penalised"], rows, "lrrrrrr")


def eligibility_block(elig: pd.DataFrame, protocol: str) -> str:
    sub = elig[elig.protocol == protocol]
    rows = [[f"{r.unit}: {r.stage}", *[f"{int(v):,}" for v in (r.all, r.cold, r.sparse, r.established)]] for r in sub.itertuples()]
    return md_table(["Stage", "All", "Cold", "Sparse", "Established"], rows)


def forward_block(forward: pd.DataFrame) -> str:
    rows = []
    for b in forward.prior_ratings.unique():
        sub = forward[forward.prior_ratings == b]
        p = _row(sub, model="popularity")
        cells = [f"{_row(sub, model=m).ndcg10:.3f}" for m in ("popularity", "item_knn", "ease", "als", "als_demo")]
        a = _row(sub, model="als")
        rows.append([b, f"{int(p.n_user_windows)} / {int(p.n_users)}", *cells, f"{_pct(a.relative_vs_popularity)} ({_pct(a.rel_ci_low)} to {_pct(a.rel_ci_high)})"])
    return md_table(["Prior ratings", "User-windows / users", "Popularity", "Item-kNN", "EASE", "ALS", "ALS + demographic", "ALS vs popularity (95% CI)"], rows, "lrrrrrrr")


def robustness_block(rob: pd.DataFrame) -> str:
    rows = [[r.variant, str(r.scored_users), f"{r.ndcg10_popularity:.3f}", f"{r.ndcg10_item_knn:.3f}", f"{r.ndcg10_als:.3f}",
             f"{_pct(r.als_vs_knn)} ({_pct(r.als_vs_knn_ci_low)} to {_pct(r.als_vs_knn_ci_high)})",
             f"{_pct(r.als_vs_popularity)} ({_pct(r.als_vs_pop_ci_low)} to {_pct(r.als_vs_pop_ci_high)})"] for r in rob.itertuples()]
    return md_table(["Split variant", "Users", "Popularity", "Item-kNN", "ALS", "ALS vs kNN", "ALS vs popularity"], rows, "lrrrrrr")


def sensitivity_block(sens: pd.DataFrame, protocol: str) -> str:
    sub = sens[sens.protocol == protocol]
    models = tuple(m for m in ("popularity", "item_knn", "ease", "als", "als_demo") if m in set(sub.model))
    rows = []
    for v in sub.variant.unique():
        s = sub[sub.variant == v]
        rows.append([v, str(int(s.n_users.iloc[0])), *[ci_text(_row(s, model=m).ndcg10, _row(s, model=m).ci_low, _row(s, model=m).ci_high) for m in models]])
    return md_table(["Evaluation variant", "n", *[LABELS[m] for m in models]], rows, "lr" + "r" * len(models))


def rmse_diff_block(rd: pd.DataFrame, protocol: str) -> str:
    sub = rd[(rd.protocol == protocol) & (rd.segment == "all")]
    names = {"bias": "Damped bias model", "item_mean": "Item mean", "biased_mf": "Biased MF"}
    rows = [[f"{names[r.model_a]} minus {names[r.model_b]}", f"{r.rmse_a:.3f} / {r.rmse_b:.3f}", ci_text(r.diff, r.ci_low, r.ci_high),
             "resolved" if (r.ci_low > 0 or r.ci_high < 0) else "unresolved"] for r in sub.itertuples()]
    return md_table(["Paired RMSE comparison (all test ratings)", "RMSE (a / b)", "Difference (95% CI)", "Ordering"], rows, "lrrl")


def readme_blocks(T: dict) -> str:
    from .headline import headline_block

    rm, _ = rmse_block(T["rmse"], PRIMARY)
    blocks = {
        "headline": headline_block(T),
        "summary": summary_block(T["summary"]),
        "eligibility_a": eligibility_block(T["eligibility"], PRIMARY),
        "ranking_a": ranking_block(T["metrics"], PRIMARY),
        "segments_a": segment_block(T["metrics"], PRIMARY),
        "targets": target_block(T["targets"]),
        "policies_a": policy_block(T["vs_pop"], T["paired"], PRIMARY),
        "paired_a": paired_block(T["paired"], PRIMARY),
        "forward": forward_block(T["forward"]),
        "penalty_a": penalty_block(T["penalty"], PRIMARY),
        "sensitivity_a": sensitivity_block(T["sensitivity"], PRIMARY),
        "rmse_a": rm,
        "rmse_diff_a": rmse_diff_block(T["rmse_diff"], PRIMARY),
        "tiers_a": tier_block(T["tiers"], PRIMARY),
        "ranking_b": ranking_block(T["metrics"], SECONDARY),
        "robustness_b": robustness_block(T["robustness"]),
    }
    return "\n\n".join(f"<!-- BEGIN {k} -->\n{v}\n<!-- END {k} -->" for k, v in blocks.items()) + "\n"


def report_md(T: dict, tuned) -> str:
    summary, metrics, rmse, tiers, targets, ablation = T["summary"], T["metrics"], T["rmse"], T["tiers"], T["targets"], T["ablation"]
    out = ["# Generated results report", "", "Everything below is written by `python run.py`; do not edit by hand.", ""]
    out += ["## Splits", "", summary_block(summary), ""]
    out += ["## Settings chosen on validation", ""]
    for n, t in tuned.items():
        out += [f"**{PROTOCOL_LABEL[n]}**: better baseline on validation = {LABELS[t.baseline]}; popularity penalty beta = {t.beta}; "
                f"demographic shrinkage = {t.demo_shrinkage}.", ""]
        rows = [[LABELS[m], str(p), f"{t.val_ndcg[m]:.4f}"] for m, p in t.params.items() if m in t.val_ndcg]
        out += [md_table(["Model", "Chosen parameters", "Validation NDCG@10"], rows, "llr"), ""]
    out += ["## Success criteria", "", target_block(targets), ""]
    for p in (PRIMARY, SENSITIVITY, SECONDARY):
        out += [f"## {PROTOCOL_LABEL[p]}", "", "### Who is evaluated", "", eligibility_block(T["eligibility"], p), ""]
        out += ["### Ranking, all scored users", "", ranking_block(metrics, p), ""]
        out += ["### Segments by history size", "", segment_block(metrics, p), ""]
        out += ["### Serving policies", "", policy_block(T["vs_pop"], T["paired"], p), ""]
        out += ["### Paired NDCG@10 differences, all scored users", "", paired_block(T["paired"], p), ""]
        out += ["### Popularity penalty by user segment", "", penalty_block(T["penalty"], p), ""]
        out += ["### Evaluation sensitivity", "", sensitivity_block(T["sensitivity"], p), ""]
        out += ["### Hit rate@10 by item tier", "", tier_block(tiers, p), ""]
        t, _ = rmse_block(rmse, p)
        out += ["### RMSE", "", t, "", rmse_diff_block(T["rmse_diff"], p), ""]
    out += ["## Forward chaining over the protocol A test period", "", forward_block(T["forward"]), ""]
    out += ["### Windows", "", md_table(["Window", "After", "Until", "Held-out ratings", "Scored users"],
            [[str(r.window), r.starts_after, r.ends, str(r.held_out_ratings), str(r.scored_users)] for r in T["forward_windows"].itertuples()], "lllrr"), ""]
    out += ["## Protocol B robustness", "", robustness_block(T["robustness"]), ""]
    out += ["## ALS ablations (validation, protocol A)", ""]
    rows = [[r.variant, str(r.setting) + (" (default)" if r.is_default else ""), f"{r.val_ndcg10:.4f}", f"{r.catalog_coverage10:.3f}",
             f"{r.delta_ndcg_vs_default:+.4f} ({r.delta_ci_low:+.4f} to {r.delta_ci_high:+.4f})"] for r in ablation.itertuples()]
    out += [md_table(["Variant", "Setting", "Val NDCG@10", "Coverage@10", "Change vs tuned (95% CI)"], rows, "llrrr"), ""]
    return "\n".join(out)
