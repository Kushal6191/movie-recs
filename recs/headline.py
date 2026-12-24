"""Generated headline bullets for the README, so every quoted figure comes from the result tables."""

from __future__ import annotations

import json

import pandas as pd

from .markdown import PRIMARY, SECONDARY, SENSITIVITY
from .plots import LABELS


def _one(df: pd.DataFrame, **kw):
    m = pd.Series(True, index=df.index)
    for k, v in kw.items():
        m &= df[k] == v
    sub = df[m]
    assert len(sub) == 1, (kw, len(sub))
    return sub.iloc[0]


def pct(x: float, signed: bool = True) -> str:
    return f"{x * 100:+.1f}%" if signed else f"{x * 100:.1f}%"


def rel(r) -> str:
    return f"{pct(r.relative_improvement)} (95% CI {pct(r.rel_ci_low)} to {pct(r.rel_ci_high)})"


def headline_block(metrics, vs_pop, targets, tuning, summary, ablation, rmse, vs_als) -> str:
    out = []
    t = lambda p, c: _one(targets, protocol=p, criterion=c)
    a1 = t(PRIMARY, "T1 ALS vs better baseline, all users")
    out.append(
        f"- **Primary target, protocol A, all {a1.n_users} scored test users: {a1.verdict}.** Implicit ALS reaches NDCG@10 "
        f"{a1.ndcg10_challenger:.3f} against {a1.ndcg10_baseline:.3f} for {LABELS[a1.baseline]} (the better baseline on validation): "
        f"{rel(a1)}. The 10% target needs a ratio of 1.10; the upper end of the interval, {pct(a1.rel_ci_high)}, is below it."
    )
    a2 = t(PRIMARY, "T2 ALS vs better baseline, warm users")
    out.append(
        f"- **Users with history only ({a2.n_users} users): {a2.verdict}.** ALS {a2.ndcg10_challenger:.3f} against "
        f"{a2.ndcg10_baseline:.3f}: {rel(a2)}. The point estimate clears 10%, but the interval for the margin "
        f"({a2.margin_ci_low:+.3f} to {a2.margin_ci_high:+.3f}) includes zero, so the declared strict test is not passed."
    )
    s = summary.set_index("protocol")
    sa = s.loc[PRIMARY]
    out.append(
        f"- **Cold start dominates this split.** {int(sa.cold)} of {int(sa.test_users_scored)} scored test users ({pct(sa.cold / sa.test_users_scored, False)}) "
        f"had no rating before the test period; every personalised model falls back to the popularity ranking for them, so their scores are identical by construction."
    )
    vp = lambda p, m, seg: _one(vs_pop, protocol=p, model=m, segment=seg)
    d_cold, ad_all = vp(PRIMARY, "demographic_popularity", "cold"), vp(PRIMARY, "als_demo", "all")
    ci = lambda r: f"{pct(r.relative_vs_popularity)} (95% CI {pct(r.ci_low)} to {pct(r.ci_high)})"
    out.append(
        f"- **Exploratory, not a declared criterion:** ranking cold users by popularity within their gender and age band beats global popularity for them: "
        f"NDCG@10 {d_cold.ndcg10:.3f} against {d_cold.ndcg10_popularity:.3f}, {ci(d_cold)}. Routing cold users that way and everyone else to ALS "
        f"gives {ad_all.ndcg10:.3f} over all users, {ci(ad_all)} against popularity. That clears 10%, but most of it comes from the cold-start rule, not from matrix factorization."
    )
    a3 = t(SENSITIVITY, "T1 ALS vs better baseline, all users")
    a3w = t(SENSITIVITY, "T2 ALS vs better baseline, warm users")
    out.append(
        f"- **Sensitivity, 70/10/20 split with everything re-tuned:** ALS against {LABELS[a3.baseline]}, all users: {rel(a3)}, {a3.verdict}; "
        f"users with history ({a3w.n_users}): {rel(a3w)}, {a3w.verdict}."
    )
    b1 = t(SECONDARY, "T1 ALS vs better baseline, all users")
    out.append(
        f"- **Protocol B ({int(s.loc[SECONDARY].test_users_scored)} users, all with history):** ALS against {LABELS[b1.baseline]}: "
        f"NDCG@10 {b1.ndcg10_challenger:.3f} against {b1.ndcg10_baseline:.3f}, {rel(b1)}, {b1.verdict}."
    )
    bp = vp(SECONDARY, "als", "all")
    out.append(
        f"- **Protocol B, ALS against plain popularity:** {bp.ndcg10:.3f} against {bp.ndcg10_popularity:.3f}, {ci(bp)}. With real per-user history the personalised models "
        f"clear 10% easily over popularity; what they do not do is clear 10% over item-kNN, the stronger of the two declared baselines."
    )
    pw = lambda p, m, seg: _one(vs_als, protocol=p, other_model=m, segment=seg)
    pa = {m: pw(PRIMARY, m, "all") for m in ("item_knn", "pure_svd", "ease")}
    txt = "; ".join(f"{LABELS[m]} {r["diff"]:+.3f} ({r.ci_low:+.3f} to {r.ci_high:+.3f})" for m, r in pa.items())
    out.append(f"- **ALS against the other strong models, protocol A, all users (NDCG@10 difference, paired 95% CI):** {txt}.")
    ma = metrics[(metrics.protocol == PRIMARY) & (metrics.segment == "all")]
    g = lambda m, k: _one(ma, model=m, metric=k)
    out.append(
        f"- **Recommendations stay on popular titles.** Head-title share of recommendations is {g('popularity', 'head_share').value:.2f} for popularity and "
        f"{g('als', 'head_share').value:.2f} for ALS; catalog coverage@10 is {g('popularity', 'coverage10').value:.3f} for popularity, {g('item_knn', 'coverage10').value:.3f} for item-kNN and "
        f"{g('als', 'coverage10').value:.3f} for ALS."
    )
    pen = tuning[(tuning.protocol == PRIMARY) & (tuning.model == "als_poppen")].copy()
    pen["beta"] = [json.loads(p)["beta"] for p in pen.params]
    chosen_beta = float(summary.set_index("protocol").loc[PRIMARY].tuned_beta)
    v0, vb = float(pen[pen.beta == 0].val_ndcg10.iloc[0]), float(pen[pen.beta == chosen_beta].val_ndcg10.iloc[0])
    out.append(
        f"- **Popularity penalty (beta {chosen_beta:g}, chosen on validation to lose at most 5% NDCG@10):** validation loss {pct(vb / v0 - 1)}, but on test NDCG@10 "
        f"{g('als_poppen', 'ndcg10').value:.3f} against {g('als', 'ndcg10').value:.3f} ({pct(g('als_poppen', 'ndcg10').value / g('als', 'ndcg10').value - 1)}), coverage@10 "
        f"{g('als_poppen', 'coverage10').value:.3f} against {g('als', 'coverage10').value:.3f}, novelty {g('als_poppen', 'novelty_bits').value:.2f} against {g('als', 'novelty_bits').value:.2f} bits. "
        + ("The validation estimate of the cost was too optimistic." if g("als_poppen", "ndcg10").value < 0.95 * g("als", "ndcg10").value else "The cost stayed within the 5% tolerance.")
    )
    rm = rmse[(rmse.protocol == PRIMARY) & (rmse.segment == "all")].set_index("model")
    out.append(
        f"- **Rating prediction (RMSE, protocol A):** global mean {rm.loc['global_mean'].rmse:.3f}, item mean {rm.loc['item_mean'].rmse:.3f}, damped bias model {rm.loc['bias'].rmse:.3f}, "
        f"biased matrix factorization {rm.loc['biased_mf'].rmse:.3f}. Factorization and the bias model differ by far less than their intervals."
    )
    ab = ablation.set_index(["variant", "setting"])
    out.append(
        f"- **ALS is flat in most settings (validation):** factors from 8 to 128 change NDCG@10 by at most {ablation[ablation.variant == 'factors'].delta_ndcg_vs_default.abs().max():.4f}; "
        f"different init seeds by up to {ablation[ablation.variant == 'init seed'].delta_ndcg_vs_default.abs().max():.4f}, "
        f"while on test ALS leads the better of PureSVD and EASE by only {g('als', 'ndcg10').value - max(g('pure_svd', 'ndcg10').value, g('ease', 'ndcg10').value):.3f}. "
        f"Confidence alpha 60 loses {abs(ab.loc[('alpha', '60')].delta_ndcg_vs_default):.4f}; training on ratings of 4 and 5 only gains {ab.loc[('training data', 'ratings >= 4 only')].delta_ndcg_vs_default:.4f} "
        f"(interval {ab.loc[('training data', 'ratings >= 4 only')].delta_ci_low:+.4f} to {ab.loc[('training data', 'ratings >= 4 only')].delta_ci_high:+.4f}, includes zero, not adopted)."
    )
    return "\n".join(out)
