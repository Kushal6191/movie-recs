"""Recommendation and explanation logic behind the Streamlit demo (no Streamlit import here)."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from .als import ImplicitALS
from .data import Dims, dims, load_items, load_ratings
from .interactions import Interactions
from .pipeline import popularity_penalty


@dataclass
class DemoModel:
    """ALS fitted on all 100,000 ratings. This is a demo model, not one of the evaluated test-period models."""

    als: ImplicitALS
    inter: Interactions
    items: pd.DataFrame
    dims: Dims

    @classmethod
    def build(cls, params: dict | None = None, raw_dir=None) -> "DemoModel":
        kw = {} if raw_dir is None else {"raw_dir": raw_dir}
        ratings = load_ratings(**kw)
        d = dims(ratings)
        inter = Interactions.from_frame(ratings, d.n_users, d.n_items)
        p = params or {"factors": 16, "reg": 50, "alpha": 5}
        items = load_items(**kw)
        dup = items["title"].duplicated(keep=False)
        items["label"] = np.where(dup, items["title"] + " [id " + (items["item"] + 1).astype(str) + "]", items["title"])
        return cls(ImplicitALS(iterations=15, **p).fit(inter), inter, items, d)

    def title(self, item: int) -> str:
        return str(self.items.loc[item, "label"])


def recommend_scores(model: DemoModel, history_items: np.ndarray, history_ratings: np.ndarray, beta: float = 0.0) -> np.ndarray:
    """Score every item for a history by folding it in; popularity penalty beta as in the evaluation."""
    x = model.als.fold_in(history_items, history_ratings)
    scores = model.als.item_f @ x
    scores = popularity_penalty(scores[None, :], model.inter.item_counts, beta)[0]
    scores[history_items] = -np.inf
    return scores


def top_n(scores: np.ndarray, n: int = 10) -> np.ndarray:
    return np.argsort(-scores, kind="stable")[:n]


def recommend_for_history(model: DemoModel, history_items: np.ndarray, history_ratings: np.ndarray, n: int = 10,
                          beta: float = 0.0, because: int = 3) -> pd.DataFrame:
    """Top-n table with, for each pick, the history movies that contributed most (exactly, from the ALS fold-in)."""
    history_items = np.asarray(history_items, dtype=int)
    history_ratings = np.asarray(history_ratings, dtype=float)
    if len(history_items) == 0:
        raise ValueError("an empty history has no personal recommendations; use popularity")
    scores = recommend_scores(model, history_items, history_ratings, beta)
    rows = []
    for rank, i in enumerate(top_n(scores, n), start=1):
        contrib = model.als.explain(history_items, history_ratings, int(i))
        order = np.argsort(-contrib, kind="stable")[:because]
        rows.append({
            "rank": rank, "title": model.title(i), "year": model.items.loc[i, "year"], "genres": model.items.loc[i, "genres"],
            "ratings in data": int(model.inter.item_counts[i]),
            "because you rated": "; ".join(f"{model.title(history_items[j])} ({int(history_ratings[j])}★)" for j in order if contrib[j] > 0),
        })
    return pd.DataFrame(rows)


def popularity_list(model: DemoModel, exclude: np.ndarray, n: int = 10) -> pd.DataFrame:
    s = model.inter.item_counts.copy()
    s[np.asarray(exclude, dtype=int)] = -np.inf
    top = top_n(s, n)
    return pd.DataFrame({"rank": range(1, len(top) + 1), "title": [model.title(i) for i in top], "ratings in data": s[top].astype(int)})


def similar_items(model: DemoModel, item: int, n: int = 10) -> pd.DataFrame:
    """Nearest movies by cosine similarity of ALS item factors, ignoring movies with fewer than 10 ratings."""
    f = model.als.item_f
    norm = np.linalg.norm(f, axis=1)
    sim = (f @ f[item]) / np.maximum(norm * norm[item], 1e-12)
    sim[model.inter.item_counts < 10] = -np.inf
    sim[item] = -np.inf
    top = top_n(sim, n)
    return pd.DataFrame({"rank": range(1, len(top) + 1), "title": [model.title(i) for i in top], "cosine": sim[top].round(3),
                         "genres": [model.items.loc[i, "genres"] for i in top]})
