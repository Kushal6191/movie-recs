"""Implicit-feedback ALS (Hu, Koren and Volinsky 2008), written with NumPy.

Preference p_ui = 1 for every rated item, confidence c_ui = 1 + alpha * w_ui (w = 1 unless weighting="rating").
User step:  x_u = (Y'Y + sum_i alpha w_ui y_i y_i' + reg I)^-1 sum_i c_ui y_i
The item step is symmetric. After the last item step the user factors are recomputed once, so every user
vector equals the fold-in of that user's history on the final item factors. That identity makes scores
exactly decomposable over a user's history items (see `explain`).
"""

from __future__ import annotations

import numpy as np

from . import SEED
from .interactions import Interactions


def _weights(ratings: np.ndarray, weighting: str) -> np.ndarray:
    if weighting == "binary":
        return np.ones_like(ratings)
    if weighting == "rating":
        return ratings / 3.0
    raise ValueError(f"unknown weighting {weighting!r}")


class ImplicitALS:
    name = "als"

    def __init__(self, factors: int = 32, reg: float = 10.0, alpha: float = 20.0, iterations: int = 15,
                 weighting: str = "binary", seed: int = SEED):
        self.factors, self.reg, self.alpha, self.iterations = factors, reg, alpha, iterations
        self.weighting, self.seed = weighting, seed

    # -- one least-squares half step -------------------------------------------------------------
    def _solve_side(self, fixed: np.ndarray, side: Interactions) -> np.ndarray:
        n = side.n_users
        f = fixed.shape[1]
        gram = fixed.T @ fixed + self.reg * np.eye(f)
        out = np.zeros((n, f))
        for u in range(n):
            idx, r = side.user_items(u)
            if len(idx) == 0:
                continue  # no history: factor stays at zero, score 0 (callers fall back to popularity)
            out[u] = self._fold(fixed, gram, idx, _weights(r, self.weighting))
        return out

    def _fold(self, fixed: np.ndarray, gram: np.ndarray, idx: np.ndarray, w: np.ndarray) -> np.ndarray:
        y = fixed[idx]
        a = gram + (y.T * (self.alpha * w)) @ y
        b = ((1.0 + self.alpha * w)[:, None] * y).sum(0)
        return np.linalg.solve(a, b)

    def fit(self, inter: Interactions) -> "ImplicitALS":
        rng = np.random.default_rng(self.seed)
        self.n_users, self.n_items = inter.n_users, inter.n_items
        self.item_f = 0.01 * rng.standard_normal((inter.n_items, self.factors))
        by_user, by_item = inter, inter.item_users
        user_f = np.zeros((inter.n_users, self.factors))
        for _ in range(self.iterations):
            user_f = self._solve_side(self.item_f, by_user)
            self.item_f = self._solve_side(user_f, by_item)
        self.user_f = self._solve_side(self.item_f, by_user)  # final fold-in consistent with item_f
        self._gram = self.item_f.T @ self.item_f + self.reg * np.eye(self.factors)
        return self

    def score_matrix(self) -> np.ndarray:
        return self.user_f @ self.item_f.T

    # -- explanation -------------------------------------------------------------------------------
    def explain(self, history_items: np.ndarray, history_ratings: np.ndarray, target: int) -> np.ndarray:
        """Contribution of each history item to the score of `target`; contributions sum to the score.

        x = A^-1 sum_j c_j y_j, so score(target) = sum_j c_j * y_target' A^-1 y_j, with A built from the same history.
        """
        w = _weights(np.asarray(history_ratings, float), self.weighting)
        y = self.item_f[history_items]
        a = self._gram + (y.T * (self.alpha * w)) @ y
        sol = np.linalg.solve(a, self.item_f[target])
        return (1.0 + self.alpha * w) * (y @ sol)

    def fold_in(self, history_items: np.ndarray, history_ratings: np.ndarray) -> np.ndarray:
        w = _weights(np.asarray(history_ratings, float), self.weighting)
        return self._fold(self.item_f, self._gram, np.asarray(history_items), w)
