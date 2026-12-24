"""Generated headline bullets for the README. Every figure AND every verbal conclusion is derived from the result tables,
so a changed table cannot leave a stale sentence behind."""

from __future__ import annotations

import json

import numpy as np
import pandas as pd

from .markdown import PRIMARY, SECONDARY, SENSITIVITY
from .plots import LABELS

TARGET = 0.10
MIN_BUCKET = 30  # fewer user-windows than this in a forward-chaining bucket: shown, not interpreted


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


def vs_target(point: float, lo: float, hi: float, target: float = TARGET) -> str:
    """Where an interval for a relative improvement sits against the target."""
    if lo >= target:
        return "the whole interval is above the target"
    if hi < target:
        return "the whole interval is below the target"
    return "the interval contains the target" + (", but the point estimate is below it" if point < target else ", and the point estimate is above it")


def ordering(lo: float, hi: float, first: str = "first model", second: str = "second model", lower_is_better: bool = False) -> str:
    """Verbal reading of an interval for (first minus second). Containing zero is 'unresolved', never 'equivalent'."""
    if lo > 0:
        return f"{second if lower_is_better else first} ahead (interval above zero)"
    if hi < 0:
        return f"{first if lower_is_better else second} ahead (interval below zero)"
    return "ordering unresolved (interval contains zero)"


def cold_arithmetic(n_all: int, pop_all: float, n_cold: int, pop_cold: float, target: float = TARGET) -> dict:
    """With an identical fallback for cold users, how much must the warm users improve to reach `target` overall?"""
    n_warm = n_all - n_cold
    s_all, s_cold = n_all * pop_all, n_cold * pop_cold
    s_warm = s_all - s_cold
    need = ((1 + target) * s_all - s_cold) / s_warm - 1
    return {"cold_user_share": n_cold / n_all, "cold_ndcg_share": s_cold / s_all, "required_warm_gain": need, "n_warm": n_warm}


def headline_block(T: dict) -> str:
    metrics, vs_pop, targets, tuning, summary = T["metrics"], T["vs_pop"], T["targets"], T["tuning"], T["summary"]
    ablation, rmse, paired, penalty, forward, rob, rd = T["ablation"], T["rmse"], T["paired"], T["penalty"], T["forward"], T["robustness"], T["rmse_diff"]
    out = []
    t = lambda p, c: _one(targets, protocol=p, criterion=c)
    T1, T2 = "T1 ALS vs better baseline, all users", "T2 ALS vs better baseline, warm users"
    a1 = t(PRIMARY, T1)
    out.append(
        f"- **Status of this experiment.** The numbers below come from the final, amended run: several choices were changed after the first test-period results were seen "
        f"(see [Changes after seeing results](#changes-after-seeing-results)), so they are exploratory. The original frozen run is kept in `results/first_run/`; "
        f"confirming any of this needs a dataset that has not been looked at."
    )
    out.append(
        f"- **Primary target, protocol A, all {a1.n_users} scored test users: {a1.verdict}.** Implicit ALS reaches NDCG@10 "
        f"{a1.ndcg10_challenger:.3f} against {a1.ndcg10_baseline:.3f} for {LABELS[a1.baseline]} (the better baseline on validation): "
        f"{rel(a1)}. Against the 10% target, {vs_target(a1.relative_improvement, a1.rel_ci_low, a1.rel_ci_high)}."
    )
    a2 = t(PRIMARY, T2)
    point_ok = a2.relative_improvement >= TARGET
    out.append(
        f"- **Users with history only ({a2.n_users} users): {a2.verdict}.** ALS {a2.ndcg10_challenger:.3f} against {a2.ndcg10_baseline:.3f}: {rel(a2)}. "
        f"The point estimate is {'above' if point_ok else 'below'} 10%; the interval for the margin ({a2.margin_ci_low:+.3f} to {a2.margin_ci_high:+.3f}) "
        f"{'excludes' if a2.margin_ci_low > 0 else 'includes'} zero, so the declared strict test is {'passed' if a2.margin_ci_low > 0 else 'not passed'}."
    )
    vp = lambda p, m, seg: _one(vs_pop, protocol=p, model=m, segment=seg)
    n_all, n_cold = int(vp(PRIMARY, "als", "all").n_users), int(vp(PRIMARY, "als", "cold").n_users)
    ca = cold_arithmetic(n_all, vp(PRIMARY, "als", "all").ndcg10_popularity, n_cold, vp(PRIMARY, "als", "cold").ndcg10_popularity)
    warm_pop = vp(PRIMARY, "als", "warm").ndcg10_popularity
    out.append(
        f"- **Cold-start arithmetic (zero prior ratings at the fixed cutoff).** {n_cold} of {n_all} scored users ({pct(ca['cold_user_share'], False)}) have no rating before the test period; "
        f"they carry {pct(ca['cold_ndcg_share'], False)} of the popularity baseline's total NDCG. With an identical fallback for them, the overall 10% target needs the {ca['n_warm']} users with history "
        f"to improve by {pct(ca['required_warm_gain'], False)} (NDCG@10 {warm_pop * (1 + ca['required_warm_gain']):.3f} against {warm_pop:.3f}). "
        f"These users stay in the cold bucket for the whole test period in this snapshot; the forward-chaining table below lets them gain history."
    )
    pol = {m: vp(PRIMARY, m, "all") for m in ("als", "pop_demo", "als_demo", "als_demo_missing50")}
    pw = lambda a, b, seg="all": _one(paired, protocol=PRIMARY, segment=seg, model_a=a, model_b=b)
    txt = "; ".join(f"{name} {pct(pol[m].relative_vs_popularity)} ({pct(pol[m].ci_low)} to {pct(pol[m].ci_high)})"
                    for name, m in (("ALS warm + popularity cold", "als"), ("popularity warm + demographic cold", "pop_demo"), ("ALS warm + demographic cold", "als_demo"),
                                    ("ALS warm + demographic cold, demographics missing for half the users", "als_demo_missing50")))
    d_dp, d_da = pw("als_demo", "pop_demo"), pw("als_demo", "als")
    out.append(
        f"- **Four serving policies against global popularity, all users (exploratory, not a declared criterion):** {txt}. "
        f"Warm-user model only (both with demographic cold start), ALS minus popularity: {d_dp['diff']:+.3f} NDCG@10 ({d_dp.ci_low:+.3f} to {d_dp.ci_high:+.3f}), {ordering(d_dp.ci_low, d_dp.ci_high, 'ALS', 'popularity')}. "
        f"Cold-user rule only (both with ALS for warm users), demographic minus popularity: {d_da['diff']:+.3f} ({d_da.ci_low:+.3f} to {d_da.ci_high:+.3f}), {ordering(d_da.ci_low, d_da.ci_high, 'demographic cold start', 'popularity cold start')}. "
        f"Age and gender are assumed to be known at serving time; the missing-demographics row shows the degradation when they are not."
    )
    fw = forward
    fa = fw[(fw.model == "als")]
    parts = [f"{r.prior_ratings}: {pct(r.relative_vs_popularity)} ({pct(r.rel_ci_low)} to {pct(r.rel_ci_high)}, {int(r.n_user_windows)} user-windows"
             + (", too few to interpret)" if r.n_user_windows < MIN_BUCKET else ")") for r in fa.itertuples()]
    resolved = [r.prior_ratings for r in fa.itertuples() if r.prior_ratings != "all" and r.rel_ci_low > 0 and r.n_user_windows >= MIN_BUCKET]
    out.append(
        f"- **Forward chaining (models refit before every window, history grows):** ALS against popularity by number of prior ratings: " + "; ".join(parts) + ". "
        + (f"Buckets with at least {MIN_BUCKET} user-windows and an interval above zero: {', '.join(resolved)}." if resolved else f"No bucket with at least {MIN_BUCKET} user-windows has an interval above zero.")
    )
    a3, a3w = t(SENSITIVITY, T1), t(SENSITIVITY, T2)
    out.append(
        f"- **Sensitivity, 70/10/20 split with everything re-tuned:** ALS against {LABELS[a3.baseline]}, all users: {rel(a3)}, {a3.verdict}; "
        f"users with history ({a3w.n_users}): {rel(a3w)}, {a3w.verdict}."
    )
    s = summary.set_index("protocol")
    b1 = t(SECONDARY, T1)
    out.append(
        f"- **Protocol B (per-user holdout, randomised timestamp ties; {int(s.loc[SECONDARY].test_users_scored)} users, all with history):** ALS against {LABELS[b1.baseline]}: "
        f"NDCG@10 {b1.ndcg10_challenger:.3f} against {b1.ndcg10_baseline:.3f}, {rel(b1)}, {b1.verdict}. This protocol still uses other users' later ratings in training "
        f"(cross-user future information), so it is not a deployment simulation."
    )
    b_models = [m for m in ("item_mean", "item_knn", "pure_svd", "als", "ease", "biased_mf", "biased_mf_ndcg", "als_poppen") if not vs_pop[(vs_pop.protocol == SECONDARY) & (vs_pop.model == m) & (vs_pop.segment == "all")].empty]
    brow = {m: vp(SECONDARY, m, "all") for m in b_models}
    above = [LABELS[m] for m, r in brow.items() if r.relative_vs_popularity >= TARGET]
    below = [f"{LABELS[m]} ({pct(r.relative_vs_popularity)})" for m, r in brow.items() if r.relative_vs_popularity < TARGET]
    bp = brow["als"]
    out.append(
        f"- **Protocol B against plain popularity:** ALS {bp.ndcg10:.3f} against {bp.ndcg10_popularity:.3f}, {pct(bp.relative_vs_popularity)} (95% CI {pct(bp.ci_low)} to {pct(bp.ci_high)}). "
        f"Models at or above +10% on the point estimate: {', '.join(above) if above else 'none'}; below: {', '.join(below) if below else 'none'}."
    )
    rb = rob.copy()
    out.append(
        f"- **Protocol B split robustness (tuned settings fixed):** across {int((~rb.grouped).sum())} random tie-break seeds ALS against item-kNN ranges from {pct(rb[~rb.grouped].als_vs_knn.min())} to {pct(rb[~rb.grouped].als_vs_knn.max())} "
        f"(SD {rb[~rb.grouped].als_vs_knn.std(ddof=1) * 100:.1f} points); keeping each user's timestamp group together gives {pct(rb[rb.grouped].als_vs_knn.iloc[0])} "
        f"({pct(rb[rb.grouped].als_vs_knn_ci_low.iloc[0])} to {pct(rb[rb.grouped].als_vs_knn_ci_high.iloc[0])}) against item-kNN."
    )
    pa = {m: pw("als", m) for m in ("item_knn", "pure_svd", "ease")}
    txt = "; ".join(f"{LABELS[m]} {r['diff']:+.3f} ({r.ci_low:+.3f} to {r.ci_high:+.3f}): {ordering(r.ci_low, r.ci_high)}" for m, r in pa.items())
    out.append(f"- **ALS minus the other strong models, protocol A, all users (NDCG@10, paired 95% CI):** {txt}. A non-significant difference is not evidence of equivalence.")
    ma = metrics[(metrics.protocol == PRIMARY) & (metrics.segment == "all")]
    g = lambda m, k: _one(ma, model=m, metric=k)
    out.append(
        f"- **Recommendation concentration.** Head-title share of recommendations is {g('popularity', 'head_share').value:.2f} for popularity and "
        f"{g('als', 'head_share').value:.2f} for ALS; catalog coverage@10 (over all {int(s.loc[PRIMARY].test_users_served)} served users) is {g('popularity', 'coverage10').value:.3f} for popularity, "
        f"{g('item_knn', 'coverage10').value:.3f} for item-kNN and {g('als', 'coverage10').value:.3f} for ALS."
    )
    pn = {seg: _one(penalty, protocol=PRIMARY, segment=seg) for seg in ("all", "warm", "cold")}
    chosen_beta = float(s.loc[PRIMARY].tuned_beta)
    out.append(
        f"- **Popularity penalty (beta {chosen_beta:g}, chosen on validation so that warm-user NDCG@10 stays within 5% of unpenalised ALS):** on test, all users {pct(pn['all'].relative_change)} "
        f"({pct(pn['all'].rel_ci_low)} to {pct(pn['all'].rel_ci_high)}); users with history {pct(pn['warm'].relative_change)} ({pct(pn['warm'].rel_ci_low)} to {pct(pn['warm'].rel_ci_high)}); "
        f"cold users {pct(pn['cold'].relative_change)}. Coverage@10 {pn['all'].coverage10_als:.3f} to {pn['all'].coverage10_penalised:.3f}; novelty "
        f"{pn['all'].novelty_als:.2f} to {pn['all'].novelty_penalised:.2f} bits. "
        + ("The cost for users with history exceeded the 5% tolerance used for selection." if pn['warm'].relative_change < -0.05 else "The cost for users with history stayed within the 5% tolerance.")
    )
    rm = rmse[(rmse.protocol == PRIMARY) & (rmse.segment == "all")].set_index("model")
    rr = rd[(rd.protocol == PRIMARY) & (rd.segment == "all")].set_index(["model_a", "model_b"])
    mf = rr.loc[("biased_mf", "bias")]
    out.append(
        f"- **Rating prediction (RMSE, protocol A):** global mean {rm.loc['global_mean'].rmse:.3f}, item mean {rm.loc['item_mean'].rmse:.3f}, damped bias model {rm.loc['bias'].rmse:.3f}, "
        f"biased matrix factorization {rm.loc['biased_mf'].rmse:.3f}. Paired RMSE difference, factorization minus bias model: {mf['diff']:+.4f} ({mf.ci_low:+.4f} to {mf.ci_high:+.4f}): {ordering(mf.ci_low, mf.ci_high, 'factorization', 'bias model', lower_is_better=True)} (lower RMSE is better)."
    )
    ab = ablation.set_index(["variant", "setting"])
    fmax = ablation[ablation.variant == 'factors'].delta_ndcg_vs_default.abs().max()
    smax = ablation[ablation.variant == 'init seed'].delta_ndcg_vs_default.abs().max()
    tr = ab.loc[('training data', 'ratings >= 4 only')]
    out.append(
        f"- **ALS ablations (validation):** factors from 8 to 128 change NDCG@10 by at most {fmax:.4f}; different init seeds by up to {smax:.4f}. "
        f"Confidence alpha 60 changes it by {ab.loc[('alpha', '60')].delta_ndcg_vs_default:+.4f}; training on ratings of 4 and 5 only changes it by {tr.delta_ndcg_vs_default:+.4f} "
        f"(interval {tr.delta_ci_low:+.4f} to {tr.delta_ci_high:+.4f}, {'excludes' if (tr.delta_ci_low > 0 or tr.delta_ci_high < 0) else 'includes'} zero; not adopted)."
    )
    el = T["eligibility"]
    e = lambda stage: _one(el[el.protocol == PRIMARY], stage=stage, unit="users")
    out.append(
        f"- **Who is scored (protocol A):** {int(e('users with any held-out rating')['all'])} users have a held-out rating, {int(e('... with at least one positive (rating 4 or 5)')['all'])} have a positive, "
        f"{int(e('... with at least one eligible positive (item in catalog): scored')['all'])} have an eligible positive and are scored. "
        f"{pct(float(s.loc[PRIMARY].share_relevant_off_catalog), False)} of positive test ratings are on items absent from the history catalog and cannot be recommended. "
        f"The sign of the bias from observed-only labels (missing is not the same as disliked, and exposure follows the historical recommender and UI) is unknown; the sensitivity table shows how the ordering moves under other readings."
    )
    return "\n".join(out)
