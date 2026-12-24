"""Markdown tables generated from the result frames, so the README and report never hand-copy numbers."""

from __future__ import annotations

import pandas as pd

from .plots import LABELS

PRIMARY, SENSITIVITY, SECONDARY = "chrono_60_10_30", "chrono_70_10_20", "user_temporal"
PROTOCOL_LABEL = {PRIMARY: "A: chronological 60/10/30 (primary)", SENSITIVITY: "A': chronological 70/10/20 (sensitivity)", SECONDARY: "B: per-user holdout by timestamp, ties random (secondary)"}
MAIN = ["random", "popularity", "item_mean", "item_knn", "pure_svd", "als", "ease", "biased_mf", "als_poppen", "demographic_popularity", "als_demo"]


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


def readme_blocks(metrics, rmse, summary, tiers, targets, vs_pop, tuning, ablation, vs_als) -> str:
    from .headline import headline_block

    rm, _ = rmse_block(rmse, PRIMARY)
    blocks = {
        "headline": headline_block(metrics, vs_pop, targets, tuning, summary, ablation, rmse, vs_als),
        "summary": summary_block(summary),
        "ranking_a": ranking_block(metrics, PRIMARY),
        "segments_a": segment_block(metrics, PRIMARY),
        "targets": target_block(targets),
        "rmse_a": rm,
        "tiers_a": tier_block(tiers, PRIMARY),
        "ranking_b": ranking_block(metrics, SECONDARY),
    }
    return "\n\n".join(f"<!-- BEGIN {k} -->\n{v}\n<!-- END {k} -->" for k, v in blocks.items()) + "\n"


def report_md(summary, tuned, metrics, rmse, tiers, vs_pop, targets, ablation, tuning) -> str:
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
        out += [f"## Ranking, {PROTOCOL_LABEL[p]}, all scored users", "", ranking_block(metrics, p), ""]
        out += [f"### Segments by history size, {PROTOCOL_LABEL[p]}", "", segment_block(metrics, p), ""]
        out += [f"### Hit rate@10 by item tier, {PROTOCOL_LABEL[p]}", "", tier_block(tiers, p), ""]
        t, _ = rmse_block(rmse, p)
        out += [f"### RMSE, {PROTOCOL_LABEL[p]}", "", t, ""]
    out += ["## ALS ablations (validation, protocol A)", ""]
    rows = [[r.variant, str(r.setting) + (" (default)" if r.is_default else ""), f"{r.val_ndcg10:.4f}", f"{r.catalog_coverage10:.3f}",
             f"{r.delta_ndcg_vs_default:+.4f} ({r.delta_ci_low:+.4f} to {r.delta_ci_high:+.4f})"] for r in ablation.itertuples()]
    out += [md_table(["Variant", "Setting", "Val NDCG@10", "Coverage@10", "Change vs tuned (95% CI)"], rows, "llrrr"), ""]
    return "\n".join(out)
