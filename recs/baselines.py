"""Non-factorization models. Each has fit(Interactions) and score_matrix() -> (n_users, n_items)."""

from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.decomposition import TruncatedSVD

from . import SEED
from .interactions import Interactions


class Random:
    name = "random"

    def __init__(self, seed: int = SEED):
        self.seed = seed

    def fit(self, inter: Interactions) -> "Random":
        self.n_users, self.n_items = inter.n_users, inter.n_items
        return self

    def score_matrix(self) -> np.ndarray:
        return np.random.default_rng(self.seed).random((self.n_users, self.n_items))


class Popularity:
    """Rank every user's candidates by how many users rated the item."""

    name = "popularity"

    def fit(self, inter: Interactions) -> "Popularity":
        self.n_users = inter.n_users
        self.counts = inter.item_counts.copy()
        return self

    def score_vector(self) -> np.ndarray:
        return self.counts

    def score_matrix(self) -> np.ndarray:
        return np.tile(self.counts, (self.n_users, 1))


class ItemMean:
    """Rank by damped item mean rating: (sum + m * global_mean) / (count + m)."""

    name = "item_mean"

    def __init__(self, damping: float = 10.0):
        self.damping = damping

    def fit(self, inter: Interactions) -> "ItemMean":
        self.n_users = inter.n_users
        sums = np.bincount(inter.items, weights=inter.ratings, minlength=inter.n_items)
        self.score = (sums + self.damping * inter.global_mean) / (inter.item_counts + self.damping)
        return self

    def score_vector(self) -> np.ndarray:
        return self.score

    def score_matrix(self) -> np.ndarray:
        return np.tile(self.score, (self.n_users, 1))


class ItemKNN:
    """Item-based neighbourhood model on binary interactions.

    sim(i, j) = c_ij / sqrt(n_i n_j) * c_ij / (c_ij + shrinkage); only each item's k most similar items are kept.
    score(u, i) = sum of sim(i, j) over the items j that u has rated.
    """

    name = "item_knn"

    def __init__(self, k: int = 50, shrinkage: float = 10.0):
        self.k, self.shrinkage = k, shrinkage

    def similarity(self, inter: Interactions) -> np.ndarray:
        x = inter.binary
        c = (x.T @ x).toarray()
        n = np.diag(c).copy()
        denom = np.sqrt(np.outer(n, n))
        with np.errstate(divide="ignore", invalid="ignore"):
            s = np.where(denom > 0, c / denom, 0.0) * np.where(c > 0, c / (c + self.shrinkage), 0.0)
        np.fill_diagonal(s, 0.0)
        return s

    def fit(self, inter: Interactions) -> "ItemKNN":
        s = self.similarity(inter)
        k = min(self.k, s.shape[1] - 1)
        # keep each row's top-k; ties resolved by item index through a stable sort
        order = np.argsort(-s, axis=1, kind="stable")[:, :k]
        keep = np.zeros_like(s, dtype=bool)
        np.put_along_axis(keep, order, True, axis=1)
        self.sim = np.where(keep, s, 0.0)  # row i = neighbours of target item i
        self.x = inter.binary
        return self

    def score_matrix(self) -> np.ndarray:
        return np.asarray(self.x @ self.sim.T)


class PureSVD:
    """Truncated SVD of the binary user x item matrix; score = low-rank reconstruction."""

    name = "pure_svd"

    def __init__(self, factors: int = 50, seed: int = SEED):
        self.factors, self.seed = factors, seed

    def fit(self, inter: Interactions) -> "PureSVD":
        self.x = inter.binary
        svd = TruncatedSVD(self.factors, algorithm="arpack", random_state=self.seed)
        self.user_f = svd.fit_transform(self.x)
        self.components = svd.components_
        return self

    def score_matrix(self) -> np.ndarray:
        return self.user_f @ self.components


class EASE:
    """Embarrassingly shallow autoencoder (Steck 2019): closed-form item-item regression with zero diagonal."""

    name = "ease"

    def __init__(self, reg: float = 500.0):
        self.reg = reg

    def fit(self, inter: Interactions) -> "EASE":
        x = inter.binary
        g = (x.T @ x).toarray() + self.reg * np.eye(inter.n_items)
        p = np.linalg.inv(g)
        b = -p / np.diag(p)
        np.fill_diagonal(b, 0.0)
        self.b, self.x = b, x
        return self

    def score_matrix(self) -> np.ndarray:
        return np.asarray(self.x @ self.b)


class DemographicPopularity:
    """Cold-start model: item share inside the user's (gender, age band) group, shrunk toward the global share.

    share_g(i) = (c_g(i) + s * share_global(i)) / (N_g + s), where N_g is the group's total rating count.
    """

    name = "demographic_popularity"

    def __init__(self, users: pd.DataFrame, shrinkage: float = 20.0):
        self.shrinkage = shrinkage
        age = users["age"].to_numpy(dtype=float)
        band = np.digitize(np.nan_to_num(age, nan=-1), [25, 35, 50])  # <25, 25-34, 35-49, 50+
        known = ~np.isnan(age) & users["gender"].notna().to_numpy()
        self.group = np.array([f"{g}{b}" if ok else "unknown" for g, b, ok in zip(users["gender"], band, known)])

    def fit(self, inter: Interactions) -> "DemographicPopularity":
        self.n_users, self.n_items = inter.n_users, inter.n_items
        glob = inter.item_counts / inter.item_counts.sum()
        self.group_scores: dict[str, np.ndarray] = {"unknown": glob}  # missing demographics: the global share
        for g in np.unique(self.group):
            if g == "unknown":
                continue
            mask = np.isin(inter.users, np.flatnonzero(self.group == g))
            counts = np.bincount(inter.items[mask], minlength=inter.n_items).astype(float)
            self.group_scores[g] = (counts + self.shrinkage * glob) / (counts.sum() + self.shrinkage)
        return self

    def score_matrix(self) -> np.ndarray:
        return np.stack([self.group_scores[g] for g in self.group])
