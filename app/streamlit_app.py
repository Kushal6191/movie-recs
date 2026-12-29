"""Movie recommendation demo on MovieLens 100K with explanations.

Run from the repository root after fetching the data:

    python data/fetch_data.py
    pip install -r requirements-app.txt -c constraints.txt
    streamlit run app/streamlit_app.py

The model is implicit ALS fitted on all 100,000 ratings for demonstration. The benchmark numbers in the README come
from models fitted on earlier periods; nothing in this app is an evaluation result.
"""

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from recs.data import DataMissing, data_available  # noqa: E402

try:
    import streamlit as st
except ImportError:  # the tests and run.py do not need Streamlit
    st = None


def main() -> None:
    from recs.demo import DemoModel, popularity_list, recommend_for_history, similar_items

    st.set_page_config(page_title="Movie recommendations", layout="wide")
    st.title("Movie recommendations on MovieLens 100K")
    st.caption("Implicit-feedback ALS fitted on all 100,000 ratings (1997-98) for demonstration. Not the evaluated model; see the README for results.")
    if not data_available():
        # The hosted demo starts without the ratings, so download and verify them once.
        from data.fetch_data import fetch

        try:
            with st.spinner("Downloading MovieLens 100K..."):
                fetch()
        except (SystemExit, OSError):
            pass
    if not data_available():
        st.error("MovieLens 100K is not in data/raw. Run `python data/fetch_data.py` first (the files are not stored in the repository because of the GroupLens licence).")
        return

    @st.cache_resource
    def load() -> DemoModel:
        return DemoModel.build()

    try:
        model = load()
    except DataMissing as exc:
        st.error(str(exc))
        return

    mode = st.radio("Mode", ["Existing user", "New user (pick movies)", "Similar movies"], horizontal=True)

    if mode == "Existing user":
        user = int(st.number_input("User id", min_value=1, max_value=model.dims.n_users, value=1, step=1)) - 1
        beta = st.slider("Popularity penalty (0 = most accurate, higher = more niche titles)", 0.0, 1.0, 0.0, 0.1)
        hist_items, hist_ratings = model.inter.user_items(user)
        left, right = st.columns(2)
        with left:
            st.subheader("Recommended for this user")
            recs = recommend_for_history(model, hist_items, hist_ratings, 10, beta)
            st.dataframe(recs, hide_index=True)
        with right:
            st.subheader("Most-rated movies they have not seen (popularity baseline)")
            st.dataframe(popularity_list(model, hist_items), hide_index=True)
        favourites = np.argsort(-hist_ratings, kind="stable")[:5]
        st.markdown("**Their top-rated movies:** " + "; ".join(f"{model.title(hist_items[j])} ({int(hist_ratings[j])}★)" for j in favourites))
        st.caption(f"User {user + 1} has {len(hist_items)} ratings. Each 'because you rated' entry is an exact share of the score, not a post-hoc guess.")

    elif mode == "New user (pick movies)":
        titles = model.items["label"].tolist()
        picked = st.multiselect("Movies you liked (4 or 5 stars)", titles, default=["Toy Story (1995)", "Star Wars (1977)"])
        if not picked:
            st.info("Pick at least one movie. With no history the only honest answer is the popularity list below.")
            st.dataframe(popularity_list(model, np.array([], dtype=int)), hide_index=True)
        else:
            idx = np.array([titles.index(t) for t in picked])
            st.subheader("Recommended for you")
            st.dataframe(recommend_for_history(model, idx, np.full(len(idx), 5.0), 10), hide_index=True)

    else:
        titles = model.items["label"].tolist()
        pick = st.selectbox("Movie", titles, index=titles.index("Toy Story (1995)"))
        st.subheader("Movies with similar audiences")
        st.dataframe(similar_items(model, titles.index(pick)), hide_index=True)


if st is not None:
    main()
