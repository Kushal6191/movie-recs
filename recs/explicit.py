"""Rating prediction: damped bias model plus ALS-WR matrix factorization of the residuals (NumPy)."""

from __future__ import annotations

import numpy as np

from . import SEED
from .interactions import Interactions


class BiasModel:
    """mu + b_u + b_i with damped means. Unseen users or items fall back to the parts that are known."""

    name = "bias"

    def __init__(self, damping: float = 10.0):
        self.damping = damping

    def fit(self, inter: Interactions) -> "BiasModel":
        self.mu = inter.global_mean
        m = self.damping
        s_i = np.bincount(inter.items, weights=inter.ratings - self.mu, minlength=inter.n_items)
        self.b_i = s_i / (inter.item_counts + m)
        resid = inter.ratings - self.mu - self.b_i[inter.items]
        s_u = np.bincount(inter.users, weights=resid, minlength=inter.n_users)
        self.b_u = s_u / (inter.user_counts + m)
        self.n_users, self.n_items = inter.n_users, inter.n_items
        return self

    def predict(self, users: np.ndarray, items: np.ndarray) -> np.ndarray:
        # an unseen user or item has an empty sum, hence a zero bias: that is the intended fallback
        return np.clip(self.mu + self.b_u[users] + self.b_i[items], 1.0, 5.0)

    def score_matrix(self) -> np.ndarray:
        """Unclipped predictions: clipping to [1, 5] would create ties that the ranking then breaks by item index."""
        return self.mu + self.b_u[:, None] + self.b_i[None, :]


class GlobalMean:
    name = "global_mean"

    def fit(self, inter: Interactions) -> "GlobalMean":
        self.mu = inter.global_mean
        return self

    def predict(self, users: np.ndarray, items: np.ndarray) -> np.ndarray:
        return np.full(len(users), self.mu)


class MeanBy:
    """Plain mean of the item (or user) with a fallback to the global mean when it has no ratings."""

    def __init__(self, by: str):
        assert by in ("item", "user")
        self.by, self.name = by, f"{by}_mean"

    def fit(self, inter: Interactions) -> "MeanBy":
        key, n = (inter.items, inter.n_items) if self.by == "item" else (inter.users, inter.n_users)
        cnt = np.bincount(key, minlength=n)
        s = np.bincount(key, weights=inter.ratings, minlength=n)
        self.mean = np.where(cnt > 0, s / np.maximum(cnt, 1), inter.global_mean)
        return self

    def predict(self, users: np.ndarray, items: np.ndarray) -> np.ndarray:
        return self.mean[items if self.by == "item" else users]


class BiasedMF(BiasModel):
    """Bias model + rank-f factorization of its residuals fitted by ALS with weighted-lambda regularization."""

    name = "biased_mf"

    def __init__(self, factors: int = 16, reg: float = 0.1, damping: float = 10.0, iterations: int = 15, seed: int = SEED):
        super().__init__(damping)
        self.factors, self.reg, self.iterations, self.seed = factors, reg, iterations, seed

    def _step(self, fixed: np.ndarray, side: Interactions, resid: np.ndarray) -> np.ndarray:
        out = np.zeros((side.n_users, self.factors))
        ptr = side._ptr
        for u in range(side.n_users):
            lo, hi = ptr[u], ptr[u + 1]
            if hi == lo:
                continue
            y = fixed[side.items[lo:hi]]
            a = y.T @ y + self.reg * (hi - lo) * np.eye(self.factors)
            out[u] = np.linalg.solve(a, y.T @ resid[lo:hi])
        return out

    def fit(self, inter: Interactions) -> "BiasedMF":
        super().fit(inter)
        resid = inter.ratings - self.mu - self.b_u[inter.users] - self.b_i[inter.items]
        rng = np.random.default_rng(self.seed)
        self.item_f = 0.1 * rng.standard_normal((inter.n_items, self.factors))
        item_view = inter.item_users  # rows sorted by (item, user)
        resid_item = resid[np.lexsort((inter.users, inter.items))]
        for _ in range(self.iterations):
            self.user_f = self._step(self.item_f, inter, resid)
            self.item_f = self._step(self.user_f, item_view, resid_item)
        self.user_f = self._step(self.item_f, inter, resid)
        return self

    def predict(self, users: np.ndarray, items: np.ndarray) -> np.ndarray:
        raw = self.mu + self.b_u[users] + self.b_i[items] + (self.user_f[users] * self.item_f[items]).sum(1)
        return np.clip(raw, 1.0, 5.0)

    def score_matrix(self) -> np.ndarray:
        return self.mu + self.b_u[:, None] + self.b_i[None, :] + self.user_f @ self.item_f.T
