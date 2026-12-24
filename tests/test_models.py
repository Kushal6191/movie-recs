import numpy as np
import pandas as pd
import pytest

from recs.als import ImplicitALS
from recs.baselines import EASE, DemographicPopularity, ItemKNN, ItemMean, Popularity, PureSVD, Random
from recs.explicit import BiasedMF, BiasModel, GlobalMean, MeanBy
from recs.interactions import Interactions
from recs.pipeline import popularity_penalty


def test_interactions_basics(toy):
    df, inter = toy
    assert len(inter) == len(df) and inter.binary.shape == (6, 7)
    assert inter.item_counts[6] == 1 and inter.catalog.all()
    idx, r = inter.user_items(5)
    assert set(idx) == set(df[df.user == 5].item) and len(r) == len(idx)
    swapped = inter.item_users
    assert swapped.n_users == 7 and len(swapped) == len(inter)


def test_popularity_scores_are_counts(toy):
    _, inter = toy
    m = Popularity().fit(inter)
    assert np.array_equal(m.score_vector(), inter.item_counts)
    assert m.score_matrix().shape == (6, 7)


def test_random_is_seeded_and_differs_across_seeds(toy):
    _, inter = toy
    a, b = Random(1).fit(inter).score_matrix(), Random(1).fit(inter).score_matrix()
    assert np.array_equal(a, b) and not np.array_equal(a, Random(2).fit(inter).score_matrix())


def test_item_mean_damping_pulls_rare_items_to_global_mean(toy):
    _, inter = toy
    raw = ItemMean(damping=0.0).fit(inter).score_vector()
    damped = ItemMean(damping=1000.0).fit(inter).score_vector()
    assert raw[6] == 4.0  # the single rating
    assert abs(damped[6] - inter.global_mean) < 0.01


def test_knn_similarity_is_symmetric_with_zero_diagonal(toy):
    _, inter = toy
    s = ItemKNN(k=3, shrinkage=0).similarity(inter)
    assert np.allclose(s, s.T) and np.all(np.diag(s) == 0)
    assert s[0, 1] > s[0, 4]  # same taste group is more similar


def test_knn_keeps_only_k_neighbours_per_item(toy):
    _, inter = toy
    m = ItemKNN(k=2, shrinkage=0).fit(inter)
    assert ((m.sim != 0).sum(1) <= 2).all()


def test_knn_recommends_the_missing_item_of_the_taste_group(toy):
    _, inter = toy
    scores = ItemKNN(k=6, shrinkage=0).fit(inter).score_matrix()
    seen = inter.binary.toarray().astype(bool)
    scores[seen] = -np.inf
    assert np.argmax(scores[0]) == 2 and np.argmax(scores[3]) == 5


def test_knn_shrinkage_reduces_similarity_of_rarely_co_rated_pairs(toy):
    _, inter = toy
    assert ItemKNN(shrinkage=0).similarity(inter)[5, 6] > ItemKNN(shrinkage=10).similarity(inter)[5, 6]


def test_ease_has_zero_diagonal_and_collapses_under_huge_regularization(toy):
    _, inter = toy
    m = EASE(reg=1.0).fit(inter)
    assert np.all(np.diag(m.b) == 0)
    assert np.abs(EASE(reg=1e9).fit(inter).score_matrix()).max() < 1e-3


def test_pure_svd_reconstructs_a_low_rank_matrix():
    rng = np.random.default_rng(0)
    a = (rng.random((12, 2)) > 0.5).astype(float)
    b = (rng.random((2, 9)) > 0.5).astype(float)
    dense = ((a @ b) > 0).astype(float)
    rows, cols = np.nonzero(dense)
    inter = Interactions(12, 9, rows, cols, np.ones(len(rows)))
    rank = np.linalg.matrix_rank(dense)
    rec = PureSVD(factors=rank).fit(inter).score_matrix()
    assert rank >= 1 and np.allclose(rec, dense, atol=1e-8)


def test_demographic_popularity_shrinks_to_global_share(toy):
    _, inter = toy
    users = pd.DataFrame({"age": [20, 20, 20, 60, 60, 60], "gender": ["M", "M", "M", "F", "F", "F"]})
    sharp = DemographicPopularity(users, shrinkage=0.0).fit(inter).score_matrix()
    flat = DemographicPopularity(users, shrinkage=1e9).fit(inter).score_matrix()
    glob = inter.item_counts / inter.item_counts.sum()
    assert np.allclose(sharp.sum(1), 1.0) and np.allclose(flat[0], glob, atol=1e-6)
    assert sharp[0].argmax() in (0, 1, 2) and sharp[3].argmax() in (3, 4, 5)  # tastes differ by group


def test_popularity_penalty_beta_zero_is_identity_and_beta_hurts_popular_items():
    s = np.array([[1.0, 1.0, -0.5]])
    counts = np.array([100.0, 1.0, 5.0])
    assert np.array_equal(popularity_penalty(s, counts, 0.0), np.array([[1.0, 1.0, 0.0]]))
    out = popularity_penalty(s, counts, 0.5)
    assert out[0, 1] > out[0, 0]  # equal scores: the rarer item now ranks first


def als_loss(model, inter):
    """Hu-Koren-Volinsky objective with c = 1 + alpha for observed entries, 1 for the rest."""
    p = inter.binary.toarray()
    pred = model.user_f @ model.item_f.T
    c = 1 + model.alpha * p
    return float((c * (p - pred) ** 2).sum() + model.reg * ((model.user_f**2).sum() + (model.item_f**2).sum()))


def test_als_objective_decreases_with_more_iterations(toy):
    _, inter = toy
    losses = [als_loss(ImplicitALS(factors=3, reg=1.0, alpha=5.0, iterations=i).fit(inter), inter) for i in (1, 3, 10)]
    assert losses[0] > losses[1] > losses[2] * 0.999


def test_als_recovers_taste_groups(toy):
    _, inter = toy
    s = ImplicitALS(factors=3, reg=0.5, alpha=10.0, iterations=20).fit(inter).score_matrix()
    seen = inter.binary.toarray().astype(bool)
    s[seen] = -np.inf
    assert np.argmax(s[0]) == 2 and np.argmax(s[3]) == 5


def test_als_explanation_sums_to_the_score_exactly(toy):
    _, inter = toy
    m = ImplicitALS(factors=4, reg=1.0, alpha=8.0, iterations=10).fit(inter)
    scores = m.score_matrix()
    for u in range(inter.n_users):
        idx, r = inter.user_items(u)
        for target in range(inter.n_items):
            assert m.explain(idx, r, target).sum() == pytest.approx(scores[u, target], abs=1e-9)


def test_als_fold_in_matches_trained_user_factor(toy):
    _, inter = toy
    m = ImplicitALS(factors=3, reg=1.0, alpha=5.0, iterations=6).fit(inter)
    idx, r = inter.user_items(2)
    assert np.allclose(m.fold_in(idx, r), m.user_f[2])


def test_als_is_deterministic_and_seed_sensitive(toy):
    _, inter = toy
    kw = dict(factors=3, reg=1.0, alpha=5.0, iterations=4)
    a, b = ImplicitALS(seed=1, **kw).fit(inter), ImplicitALS(seed=1, **kw).fit(inter)
    assert np.array_equal(a.score_matrix(), b.score_matrix())
    assert not np.array_equal(a.score_matrix(), ImplicitALS(seed=2, **kw).fit(inter).score_matrix())


def test_als_user_without_history_has_zero_factor():
    inter = Interactions(3, 4, np.array([0, 0, 1]), np.array([0, 1, 2]), np.array([5.0, 4.0, 3.0]))
    m = ImplicitALS(factors=2, iterations=3).fit(inter)
    assert np.all(m.user_f[2] == 0) and np.all(m.score_matrix()[2] == 0)


def test_als_rating_weighting_changes_the_model(toy):
    _, inter = toy
    a = ImplicitALS(factors=3, iterations=4).fit(inter).score_matrix()
    b = ImplicitALS(factors=3, iterations=4, weighting="rating").fit(inter).score_matrix()
    assert not np.allclose(a, b)
    with pytest.raises(ValueError):
        ImplicitALS(weighting="nope").fit(inter)


def test_bias_model_damps_rare_items_and_unseen_ids_fall_back(toy):
    _, inter = toy
    m = BiasModel(damping=10).fit(inter)
    assert abs(m.b_i[6]) < abs(BiasModel(damping=0).fit(inter).b_i[6])
    assert m.predict(np.array([0]), np.array([0]))[0] <= 5.0


def test_mean_baselines_fall_back_to_global_mean():
    inter = Interactions(3, 3, np.array([0, 0, 1]), np.array([0, 1, 0]), np.array([5.0, 3.0, 1.0]))
    item = MeanBy("item").fit(inter)
    assert item.predict(np.array([0]), np.array([0]))[0] == 3.0 and item.predict(np.array([0]), np.array([2]))[0] == inter.global_mean
    assert GlobalMean().fit(inter).predict(np.array([0, 1]), np.array([0, 0])).tolist() == [3.0, 3.0]


def test_biased_mf_beats_bias_on_planted_low_rank_signal():
    rng = np.random.default_rng(0)
    n_u, n_i, f = 60, 40, 2
    u, v = rng.standard_normal((n_u, f)), rng.standard_normal((n_i, f))
    full = np.clip(np.rint(3.5 + u @ v.T), 1, 5)
    mask = rng.random((n_u, n_i)) < 0.5
    us, its = np.nonzero(mask)
    train = Interactions(n_u, n_i, us, its, full[us, its])
    tu, ti = np.nonzero(~mask)
    mf = BiasedMF(factors=2, reg=0.05, iterations=20).fit(train)
    bias = BiasModel(10).fit(train)
    err = lambda m: np.sqrt(np.mean((m.predict(tu, ti) - full[tu, ti]) ** 2))
    assert err(mf) < 0.9 * err(bias)
    assert mf.predict(tu, ti).min() >= 1 and mf.predict(tu, ti).max() <= 5
