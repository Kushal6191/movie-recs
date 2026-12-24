import numpy as np
import pytest

from recs.demo import DemoModel, popularity_list, recommend_for_history, recommend_scores, similar_items
from recs.data import data_available, require_data_env


@pytest.fixture(scope="module")
def model():
    if not data_available():
        if require_data_env():
            pytest.fail("REQUIRE_DATA=1 but data/raw is missing")
        pytest.skip("MovieLens 100K not fetched")
    return DemoModel.build()


def test_scores_never_include_history(model):
    idx, r = model.inter.user_items(10)
    s = recommend_scores(model, idx, r)
    assert np.all(np.isneginf(s[idx])) and np.isfinite(np.delete(s, idx)).all()


def test_explanations_name_history_items_only(model):
    idx, r = model.inter.user_items(3)
    table = recommend_for_history(model, idx, r, n=5)
    history_titles = {model.title(i) for i in idx}
    for cell in table["because you rated"]:
        for part in cell.split("; "):
            assert part.rsplit(" (", 1)[0] in history_titles


def test_empty_history_is_refused(model):
    with pytest.raises(ValueError):
        recommend_for_history(model, np.array([], dtype=int), np.array([]))


def test_popularity_list_is_sorted_and_excludes_seen(model):
    idx, _ = model.inter.user_items(0)
    t = popularity_list(model, idx, 10)
    assert t["ratings in data"].is_monotonic_decreasing and len(t) == 10
    assert not {model.title(i) for i in idx} & set(t["title"])


def test_similar_items_excludes_self_and_rare_items(model):
    t = similar_items(model, 0, 8)
    assert len(t) == 8 and "Toy Story (1995)" not in set(t["title"]) and t["cosine"].is_monotonic_decreasing


def test_duplicate_titles_get_unique_labels(model):
    assert model.items["label"].is_unique
