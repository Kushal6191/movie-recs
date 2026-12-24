"""The committed charts. Each function returns an SVG string built only from result tables."""

from __future__ import annotations

import pandas as pd

from .svg import AQUA, BLUE, GRID, INK, MUTED, ORANGE, VIOLET, Axis, Canvas, legend, nice_ticks

LABELS = {
    "random": "Random", "popularity": "Popularity", "item_mean": "Item mean rating", "item_knn": "Item-kNN",
    "pure_svd": "PureSVD", "als": "Implicit ALS", "ease": "EASE", "biased_mf": "Biased MF (ratings)",
    "als_poppen": "ALS + popularity penalty", "demographic_popularity": "Demographic popularity", "als_demo": "ALS + demographic cold start",
    "biased_mf_ndcg": "Biased MF (NDCG-selected)", "pop_demo": "Popularity + demographic cold start", "als_demo_missing50": "ALS + demographic (50% missing)",
}
FAMILY = {  # colour by role: baselines, latent-factor models, other
    "random": ORANGE, "popularity": ORANGE, "item_mean": ORANGE, "item_knn": ORANGE,
    "pure_svd": BLUE, "als": BLUE, "biased_mf": BLUE, "als_poppen": BLUE, "ease": AQUA, "demographic_popularity": AQUA, "als_demo": BLUE, "biased_mf_ndcg": BLUE, "pop_demo": AQUA, "als_demo_missing50": BLUE,
}
PROTO = {"chrono_60_10_30": "protocol A, chronological 60/10/30", "chrono_70_10_20": "protocol A', chronological 70/10/20", "user_temporal": "protocol B, per-user holdout, randomised timestamp ties"}
MAIN_ORDER = ["random", "popularity", "item_mean", "item_knn", "pure_svd", "als", "ease", "biased_mf", "biased_mf_ndcg", "als_poppen"]


def _get(df: pd.DataFrame, **kw) -> pd.DataFrame:
    m = pd.Series(True, index=df.index)
    for k, v in kw.items():
        m &= df[k] == v
    return df[m]


def dot_panel(c: Canvas, df: pd.DataFrame, x0: float, y0: float, w: float, models: list[str], title: str, hi: float, row_h: int = 26, labels: bool = True):
    ax = Axis(0, hi, x0, x0 + w)
    c.text(x0, y0 - 14, title, 12, INK, weight="bold")
    for t in nice_ticks(0, hi, 4):
        c.line(ax(t), y0 - 4, ax(t), y0 + row_h * len(models), GRID)
        c.text(ax(t), y0 + row_h * len(models) + 14, f"{t:.2f}", 10, MUTED, "middle")
    for i, m in enumerate(models):
        r = _get(df, model=m, metric="ndcg10")
        if r.empty:
            continue
        r = r.iloc[0]
        y = y0 + i * row_h + row_h / 2 - 4
        if labels:
            c.text(x0 - 10, y + 4, LABELS[m], 11, INK, "end")
        c.line(ax(r.ci_low), y, ax(r.ci_high), y, FAMILY[m], 2)
        c.circle(ax(r.value), y, 4.5, FAMILY[m])


def ndcg_segments(metrics: pd.DataFrame, protocol: str, ns: dict[str, int]) -> str:
    models = [m for m in MAIN_ORDER if m != "random"]
    segs = [("all", "All scored users"), ("cold", "Cold users (no history)"), ("warm", "Warm users (1+ ratings)")]
    c = Canvas(980, 372, "NDCG@10 by user segment", "Dot and whisker chart of test NDCG@10 with 95% bootstrap intervals for each model in three user segments.")
    c.text(20, 28, f"Test NDCG@10 with 95% bootstrap intervals over users ({PROTO[protocol]})", 14, INK, weight="bold")
    legend(c, 20, 50, [("Baselines", ORANGE), ("Latent-factor models", BLUE), ("EASE (linear autoencoder)", AQUA)], 190)
    df = metrics
    for k, (seg, title) in enumerate(segs):
        sub = _get(df, protocol=protocol, segment=seg)
        hi = max(0.05, round(float(sub[sub.metric == "ndcg10"].ci_high.max()) * 1.1 + 0.005, 2))
        dot_panel(c, sub, 200 + k * 260, 100, 170, models, f"{title}, n={ns[seg]}", hi, labels=(k == 0))
    return c.done()


def single_panel(metrics: pd.DataFrame, protocol: str, seg: str, title: str, n: int) -> str:
    models = [m for m in MAIN_ORDER if m != "random"]
    c = Canvas(760, 330, title, "Dot and whisker chart of test NDCG@10 with 95% bootstrap intervals.")
    c.text(20, 28, title, 14, INK, weight="bold")
    legend(c, 20, 50, [("Baselines", ORANGE), ("Latent-factor models", BLUE), ("EASE", AQUA)], 160)
    sub = _get(metrics, protocol=protocol, segment=seg)
    hi = round(float(sub[sub.metric == "ndcg10"].ci_high.max()) * 1.1 + 0.005, 2)
    dot_panel(c, sub, 200, 100, 500, models, f"{n} users", hi)
    return c.done()


def accuracy_vs_coverage(metrics: pd.DataFrame, protocol: str, beta_sweep: pd.DataFrame) -> str:
    c = Canvas(980, 400, "Accuracy against catalog coverage", "Left: test NDCG@10 against catalog coverage for each model. Right: validation sweep of the popularity penalty.")
    c.text(20, 28, "Accuracy against catalog coverage", 14, INK, weight="bold")
    # left: test scatter
    left = _get(metrics, protocol=protocol, segment="all")
    models = [m for m in MAIN_ORDER if m != "random"]
    nd = {m: float(_get(left, model=m, metric="ndcg10").value.iloc[0]) for m in models}
    cv = {m: float(_get(left, model=m, metric="coverage10").value.iloc[0]) for m in models}
    ax_x = Axis(0, max(cv.values()) * 1.15, 70, 470)
    ax_y = Axis(min(nd.values()) * 0.9, max(nd.values()) * 1.05, 330, 90)
    c.text(70, 66, "Test set, all scored users", 12, INK, weight="bold")
    for t in nice_ticks(0, max(cv.values()) * 1.15, 4):
        c.line(ax_x(t), 90, ax_x(t), 330, GRID)
        c.text(ax_x(t), 346, f"{t:.2f}", 10, MUTED, "middle")
    for t in nice_ticks(min(nd.values()) * 0.9, max(nd.values()) * 1.05, 4):
        c.line(70, ax_y(t), 470, ax_y(t), GRID)
        c.text(62, ax_y(t) + 4, f"{t:.2f}", 10, MUTED, "end")
    c.text(270, 372, "Catalog coverage@10 (share of items recommended to anyone)", 11, MUTED, "middle")
    c.text(64, 84, "NDCG@10", 11, MUTED, "end")
    for m in models:
        c.circle(ax_x(cv[m]), ax_y(nd[m]), 5, FAMILY[m])
    # labels: right of each point, except the three near-identical points on the left which get leader lines
    crowd = {"popularity": 0, "biased_mf": 1, "item_mean": 2}
    for m in models:
        x, y = ax_x(cv[m]), ax_y(nd[m])
        if m in crowd:
            lx, ly = 150, 262 + 14 * crowd[m]
            c.line(x, y, lx - 4, ly - 4, MUTED, 1)
            c.text(lx, ly, LABELS[m], 10, INK)
        elif m in ("ease", "als_poppen"):
            c.text(x - 8, y + 4, LABELS[m], 10, INK, "end")
        else:
            c.text(x + 8, y + (14 if m == "pure_svd" else 4), LABELS[m], 10, INK)
    # right: validation beta sweep
    c.text(540, 66, "Validation: ALS with popularity penalty beta", 12, INK, weight="bold")
    sw = beta_sweep.sort_values("beta")
    ax2x = Axis(sw.val_coverage10.min() * 0.95, sw.val_coverage10.max() * 1.05, 570, 950)
    ax2y = Axis(sw.val_ndcg10.min() * 0.95, sw.val_ndcg10.max() * 1.03, 330, 90)
    for t in nice_ticks(sw.val_coverage10.min() * 0.95, sw.val_coverage10.max() * 1.05, 4):
        c.line(ax2x(t), 90, ax2x(t), 330, GRID)
        c.text(ax2x(t), 346, f"{t:.2f}", 10, MUTED, "middle")
    for t in nice_ticks(sw.val_ndcg10.min() * 0.95, sw.val_ndcg10.max() * 1.03, 4):
        c.line(562, ax2y(t), 950, ax2y(t), GRID)
        c.text(556, ax2y(t) + 4, f"{t:.2f}", 10, MUTED, "end")
    c.text(760, 372, "Validation catalog coverage@10", 11, MUTED, "middle")
    pts = [(ax2x(r.val_coverage10), ax2y(r.val_ndcg10)) for r in sw.itertuples()]
    c.polyline(pts, BLUE, 2)
    for (x, y), r in zip(pts, sw.itertuples()):
        c.circle(x, y, 4, BLUE)
        c.text(x + 6, y - 7, f"{r.beta:g}", 10, INK)
    return c.done()


def ndcg_by_history(metrics: pd.DataFrame, protocol: str, models: list[str], bins: list[str], ns: dict[str, int]) -> str:
    c = Canvas(940, 380, "NDCG@10 by amount of rating history", "Lines of test NDCG@10 against the number of ratings the user had before the test period, with 95% intervals.")
    c.text(20, 28, f"Test NDCG@10 by ratings in history ({PROTO[protocol]})", 14, INK, weight="bold")
    sub = _get(metrics, protocol=protocol, metric="ndcg10")
    hi = float(sub[sub.segment.isin(bins)].ci_high.max()) * 1.08
    ax_x = Axis(0, len(bins) - 1, 150, 820)
    ax_y = Axis(0, hi, 300, 80)
    for t in nice_ticks(0, hi, 4):
        c.line(80, ax_y(t), 880, ax_y(t), GRID)
        c.text(72, ax_y(t) + 4, f"{t:.2f}", 10, MUTED, "end")
    for j, b in enumerate(bins):
        c.text(ax_x(j), 320, b.replace("hist_", "") + " ratings", 11, INK, "middle")
        c.text(ax_x(j), 336, f"n={ns[b]}", 10, MUTED, "middle")
    colours = {"popularity": ORANGE, "item_knn": VIOLET, "als": BLUE, "ease": AQUA, "demographic_popularity": "#ee7fac"}
    legend(c, 90, 56, [(LABELS[m], colours[m]) for m in models], 170)
    step = 11
    for k, m in enumerate(models):
        dx = (k - (len(models) - 1) / 2) * step
        for j, b in enumerate(bins):
            x = _get(sub, model=m, segment=b).iloc[0]
            c.line(ax_x(j) + dx, ax_y(x.ci_low), ax_x(j) + dx, ax_y(x.ci_high), colours[m], 1.5)
            c.circle(ax_x(j) + dx, ax_y(x.value), 3.5, colours[m])
    return c.done()


def tier_hit_rates(tiers: pd.DataFrame, protocol: str, models: list[str], seg: str, n_rel: dict[str, int]) -> str:
    c = Canvas(820, 360, "Hit rate by item popularity tier", "Grouped bars of the share of relevant test items found in the top 10, by head, mid and tail item tier.")
    c.text(20, 28, f"Share of relevant test items found in the top 10, by item tier ({PROTO[protocol]})", 14, INK, weight="bold")
    sub = _get(tiers, protocol=protocol, segment=seg)
    hi = float(sub.ci_high.max()) * 1.1
    ax_y = Axis(0, hi, 290, 90)
    for t in nice_ticks(0, hi, 4):
        c.line(70, ax_y(t), 790, ax_y(t), GRID)
        c.text(62, ax_y(t) + 4, f"{t:.2f}", 10, MUTED, "end")
    colours = {"popularity": ORANGE, "item_knn": VIOLET, "als": BLUE, "ease": AQUA, "als_poppen": "#ee7fac"}
    legend(c, 80, 62, [(LABELS[m], colours[m]) for m in models], 150)
    gw = 720 / 3
    bw = 22
    for g, tier in enumerate(("head", "mid", "tail")):
        gx = 70 + g * gw + gw / 2 - len(models) * (bw + 4) / 2
        c.text(70 + g * gw + gw / 2, 316, f"{tier} items ({n_rel[tier]} relevant)", 11, INK, "middle")
        for i, m in enumerate(models):
            r = _get(sub, model=m, tier=tier)
            if r.empty:
                continue
            r = r.iloc[0]
            x = gx + i * (bw + 4)
            c.rect(x, ax_y(r.hit_rate10), bw, 290 - ax_y(r.hit_rate10), colours[m], 3)
            c.line(x + bw / 2, ax_y(r.ci_low), x + bw / 2, ax_y(r.ci_high), INK, 1.5)
    return c.done()


def ablation_chart(abl: pd.DataFrame) -> str:
    rows = abl[abl.variant != "default"].reset_index(drop=True)
    h = 90 + 20 * len(rows) + 40
    c = Canvas(820, h, "ALS ablations on validation", "Change in validation NDCG@10 against the tuned configuration, with 95% paired bootstrap intervals.")
    c.text(20, 28, "Validation NDCG@10 change from the tuned ALS, one choice varied at a time", 14, INK, weight="bold")
    lo = min(rows.delta_ci_low.min(), -0.005)
    hi = max(rows.delta_ci_high.max(), 0.005)
    ax = Axis(lo - 0.005, hi + 0.005, 270, 780)
    for t in nice_ticks(lo - 0.005, hi + 0.005, 5):
        c.line(ax(t), 70, ax(t), 76 + 20 * len(rows), GRID)
        c.text(ax(t), 92 + 20 * len(rows), f"{t:+.2f}", 10, MUTED, "middle")
    c.line(ax(0), 70, ax(0), 76 + 20 * len(rows), INK, 1)
    legend(c, 270, 52, [("tuned setting", AQUA), ("variant (95% paired CI)", BLUE)], 140)
    for i, r in enumerate(rows.itertuples()):
        y = 82 + 20 * i
        c.text(260, y + 4, f"{r.variant}: {r.setting}" + (" (default)" if r.is_default else ""), 11, INK, "end")
        colour = AQUA if r.is_default else BLUE
        c.line(ax(r.delta_ci_low), y, ax(r.delta_ci_high), y, colour, 2)
        c.circle(ax(r.delta_ndcg_vs_default), y, 4, colour)
    return c.done()
