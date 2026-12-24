"""Run the Streamlit app headless with streamlit.testing (skipped if Streamlit or the data is missing)."""

from pathlib import Path

import numpy as np
import pytest

from recs.data import data_available, require_data_env

pytest.importorskip("streamlit")
from streamlit.testing.v1 import AppTest  # noqa: E402

APP = str(Path(__file__).resolve().parent.parent / "app" / "streamlit_app.py")


@pytest.fixture(scope="module")
def app():
    if not data_available():
        if require_data_env():
            pytest.fail("REQUIRE_DATA=1 but data/raw is missing")
        pytest.skip("MovieLens 100K not fetched")
    at = AppTest.from_file(APP, default_timeout=120)
    at.run()
    return at


def test_app_starts_and_recommends_for_user_one(app):
    assert not app.exception
    assert app.title[0].value.startswith("Movie recommendations")
    assert len(app.dataframe) == 2  # personal list and popularity baseline
    assert len(app.dataframe[0].value) == 10


def test_recommendations_exclude_what_the_user_already_rated(app):
    from recs.demo import DemoModel

    app.number_input[0].set_value(5).run()
    assert not app.exception
    rec_titles = set(app.dataframe[0].value["title"])
    model = DemoModel.build()
    seen = {model.title(i) for i in model.inter.user_items(4)[0]}
    assert len(rec_titles) == 10 and not rec_titles & seen


def test_every_recommendation_has_an_explanation(app):
    app.number_input[0].set_value(1).run()
    assert not app.exception
    recs = app.dataframe[0].value
    assert (recs["because you rated"].str.len() > 0).all()


def test_popularity_penalty_slider_changes_the_list(app):
    app.number_input[0].set_value(1).run()
    base = list(app.dataframe[0].value["title"])
    app.slider[0].set_value(0.8).run()
    assert not app.exception
    assert list(app.dataframe[0].value["title"]) != base
    app.slider[0].set_value(0.0).run()


def test_new_user_mode_and_empty_selection(app):
    app.radio[0].set_value("New user (pick movies)").run()
    assert not app.exception and len(app.dataframe) == 1
    assert len(app.dataframe[0].value) == 10
    app.multiselect[0].set_value([]).run()
    assert not app.exception
    assert any("popularity" in i.value for i in app.info)


def test_similar_movies_mode(app):
    app.radio[0].set_value("Similar movies").run()
    assert not app.exception
    sim = app.dataframe[0].value
    assert len(sim) == 10 and "Toy Story (1995)" not in set(sim["title"])
    assert np.all(np.diff(sim["cosine"].to_numpy()) <= 1e-9)
