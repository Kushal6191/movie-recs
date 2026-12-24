import numpy as np
import pytest

from recs import metrics as M


def test_ndcg_perfect_list_is_one():
    assert M.ndcg_at_k(np.array([[1, 1, 1]]), np.array([3]))[0] == pytest.approx(1.0)


def test_ndcg_hand_computed_case():
    # hits at ranks 1 and 3, two relevant items: DCG = 1 + 1/log2(4) = 1.5; IDCG = 1 + 1/log2(3)
    expected = 1.5 / (1 + 1 / np.log2(3))
    got = M.ndcg_at_k(np.array([[1, 0, 1, 0, 0]]), np.array([2]))[0]
    assert got == pytest.approx(expected)
    assert got == pytest.approx(0.9197, abs=1e-4)


def test_ndcg_rank_position_matters():
    early = M.ndcg_at_k(np.array([[1, 0, 0]]), np.array([1]))[0]
    late = M.ndcg_at_k(np.array([[0, 0, 1]]), np.array([1]))[0]
    assert early == 1.0 and late == pytest.approx(0.5)  # 1/log2(4)


def test_ndcg_ideal_is_capped_at_k():
    assert M.ndcg_at_k(np.array([[1, 1, 1]]), np.array([20]))[0] == pytest.approx(1.0)


def test_ndcg_zero_without_hits_and_without_relevant_items():
    out = M.ndcg_at_k(np.array([[0, 0], [0, 0]]), np.array([3, 0]))
    assert out.tolist() == [0.0, 0.0] and not np.isnan(out).any()


def test_recall_hand_computed_and_zero_relevant():
    out = M.recall_at_k(np.array([[1, 0, 0], [1, 1, 0], [0, 0, 0]]), np.array([4, 2, 0]))
    assert out.tolist() == [0.25, 1.0, 0.0]


def test_average_precision_hand_computed():
    # hits at ranks 1 and 3 of k=3 with 2 relevant: (1/1 + 2/3) / 2
    assert M.ap_at_k(np.array([[1, 0, 1]]), np.array([2]))[0] == pytest.approx((1 + 2 / 3) / 2)
    # more relevant items than k: normalised by k
    assert M.ap_at_k(np.array([[1, 0, 1]]), np.array([5]))[0] == pytest.approx((1 + 2 / 3) / 3)


def test_average_precision_perfect_is_one():
    assert M.ap_at_k(np.array([[1, 1, 1, 1]]), np.array([9]))[0] == pytest.approx(1.0)


def test_hit_rate():
    assert M.hit_rate_at_k(np.array([[0, 1], [0, 0]]), np.array([1, 1])).tolist() == [1.0, 0.0]


def test_rmse_hand_computed():
    assert M.rmse(8.0, 2) == pytest.approx(2.0)
    assert np.isnan(M.rmse(0.0, 0))


def test_novelty_is_self_information_in_bits():
    share = np.array([0.5, 0.25, 0.125])
    assert M.novelty_bits(np.array([[0, 1]]), share)[0] == pytest.approx(1.5)
    assert M.novelty_bits(np.array([[2]]), share)[0] == pytest.approx(3.0)


def test_head_share():
    assert M.head_share(np.array([[0, 1, 2, 3]]), np.array([True, True, False, False]))[0] == 0.5


def test_gini_extremes():
    assert M.gini(np.array([5, 5, 5, 5])) == pytest.approx(0.0)
    assert M.gini(np.array([0, 0, 0, 9])) == pytest.approx(0.75)  # (n-1)/n for n=4
