import numpy as np
import pytest

from recs import metrics as M
from recs.evaluate import item_tiers, rank_eval, rating_eval, relevant_matrix, segment_masks
from recs.explicit import BiasModel
from recs.interactions import Interactions
from recs.stats import UserBootstrap, ci

from conftest import frame


def setup_case():
    """Items 0-5 in the catalog (item 6 never seen in history). User 0 has history, user 1 has none."""
    hist = Interactions.from_frame(frame([(0, 0, 5, 1), (0, 1, 4, 2), (2, 0, 3, 3), (2, 2, 4, 4), (2, 3, 4, 5), (2, 4, 5, 6), (2, 5, 4, 7)]), 3, 7)
    target = frame([(0, 2, 5, 10), (0, 3, 3, 11), (0, 6, 5, 12), (1, 4, 4, 13), (1, 5, 2, 14)])
    return hist, target


def test_relevance_uses_threshold_and_drops_off_catalog_items():
    hist, target = setup_case()
    rel, off = relevant_matrix(target, hist.catalog, 3, 7)
    assert rel[0].nonzero()[0].tolist() == [2]  # item 3 rated 3 is not relevant; item 6 is off catalog
    assert rel[1].nonzero()[0].tolist() == [4] and off == 1


def test_rank_eval_never_recommends_seen_or_off_catalog_items():
    hist, target = setup_case()
    scores = np.tile(np.array([9.0, 8.0, 7.0, 6.0, 5.0, 4.0, 100.0]), (3, 1))  # item 6 scores highest but is off catalog
    ev = rank_eval(scores, hist, target, item_tiers(hist), k=3)
    u0 = ev.top[list(ev.users).index(0)]
    assert 0 not in u0 and 1 not in u0 and 6 not in u0  # user 0 saw items 0 and 1
    assert u0.tolist() == [2, 3, 4]


def test_rank_eval_hits_and_counts_match_hand_computation():
    hist, target = setup_case()
    scores = np.tile(np.array([9.0, 8.0, 7.0, 6.0, 5.0, 4.0, 0.0]), (3, 1))
    ev = rank_eval(scores, hist, target, item_tiers(hist), k=3)
    i0 = list(ev.users).index(0)
    assert ev.n_rel[i0] == 1 and ev.hits[i0].tolist() == [True, False, False]
    assert M.ndcg_at_k(ev.hits, ev.n_rel)[i0] == pytest.approx(1.0)


def test_rank_eval_cold_users_use_the_fallback():
    hist, target = setup_case()
    model_scores = np.tile(np.arange(7, 0, -1, dtype=float), (3, 1))  # prefers item 0, 1, 2...
    fallback = np.array([0.0, 0, 0, 0, 5.0, 1.0, 0])
    ev = rank_eval(model_scores, hist, target, item_tiers(hist), fallback=fallback, k=2)
    assert hist.user_counts[1] == 0
    u1 = ev.top[list(ev.users).index(1)]
    assert u1.tolist() == [4, 5]
    ev_nofb = rank_eval(model_scores, hist, target, item_tiers(hist), fallback=None, k=2)
    assert ev_nofb.top[list(ev.users).index(1)].tolist() == [0, 1]


def test_rank_eval_breaks_ties_by_item_index():
    hist, target = setup_case()
    ev = rank_eval(np.zeros((3, 7)), hist, target, item_tiers(hist), k=4)
    assert ev.top[list(ev.users).index(0)].tolist() == [2, 3, 4, 5]


def test_item_tiers_sizes_and_order():
    users, items = [], []
    for i in range(50):
        n = 50 - i  # item 0 most rated
        users += list(range(n)); items += [i] * n
    inter = Interactions(50, 60, np.array(users), np.array(items), np.ones(len(users)))
    tiers = item_tiers(inter)
    assert (tiers[:50] == 0).sum() == 10 and (tiers[:50] == 2).sum() == 25 and (tiers[:50] == 1).sum() == 15
    assert tiers[0] == 0 and tiers[49] == 2 and (tiers[50:] == -1).all()


def test_segment_boundaries():
    n = np.array([0, 1, 19, 20, 500])
    s = segment_masks(n)
    assert s["cold"].tolist() == [True, False, False, False, False]
    assert s["sparse"].tolist() == [False, True, True, False, False]
    assert s["established"].tolist() == [False, False, False, True, True]
    assert (s["cold"] ^ s["warm"]).all()


def test_tier_hits_are_consistent_with_total_hits():
    hist, target = setup_case()
    scores = np.tile(np.array([0.0, 0, 7, 6, 9, 4, 0]), (3, 1))
    ev = rank_eval(scores, hist, target, item_tiers(hist), k=3)
    assert np.array_equal(ev.tier_hits.sum(1), ev.hits.sum(1)) and np.array_equal(ev.tier_rel.sum(1), ev.n_rel)


def test_rating_eval_per_user_sse_by_hand():
    hist = Interactions.from_frame(frame([(0, 0, 4, 1), (0, 1, 2, 2), (1, 0, 4, 3)]), 3, 3)
    model = BiasModel(damping=1e9).fit(hist)  # damping ~ infinity: every prediction is the global mean
    mu = hist.global_mean
    target = frame([(0, 0, 5, 9), (0, 2, 1, 9), (2, 1, 3, 9)])
    ev = rating_eval(model, hist, target)
    assert ev.users.tolist() == [0, 2]
    assert ev.sse[0] == pytest.approx((5 - mu) ** 2 + (1 - mu) ** 2) and ev.n.tolist() == [2.0, 1.0]
    # (0,0) known user+item; (0,2) unseen item; (2,1) unseen user
    assert ev.n_user_known.tolist() == [2.0, 0.0] and ev.n_item_known.tolist() == [1.0, 1.0] and ev.n_both_known.tolist() == [1.0, 0.0]


def test_bootstrap_is_deterministic_and_paired():
    a, b = UserBootstrap(50, stream=3), UserBootstrap(50, stream=3)
    assert np.array_equal(a.idx, b.idx) and not np.array_equal(a.idx, UserBootstrap(50, stream=4).idx)
    x = np.arange(50.0)
    assert np.allclose(a.means(x + 1) - a.means(x), 1.0)  # same resamples: a constant shift stays constant


def test_bootstrap_ci_of_constant_values_is_degenerate_and_ordered():
    boot = UserBootstrap(40)
    lo, hi = ci(boot.means(np.full(40, 0.3)))
    assert lo == pytest.approx(0.3) and hi == pytest.approx(0.3)
    rng = np.random.default_rng(0)
    v = rng.random(200)
    lo, hi = ci(UserBootstrap(200).means(v))
    assert lo < v.mean() < hi and hi - lo < 0.2


def test_bootstrap_rmse_matches_pooled_formula():
    boot = UserBootstrap(3, n_boot=1)
    boot.idx = np.array([[0, 1, 1]])
    sse, n = np.array([4.0, 1.0, 9.0]), np.array([2.0, 1.0, 3.0])
    assert boot.rmse(sse, n)[0] == pytest.approx(np.sqrt((4 + 1 + 1) / (2 + 1 + 1)))
