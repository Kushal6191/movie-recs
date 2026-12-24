"""Training data container shared by every model."""

from __future__ import annotations

from dataclasses import dataclass
from functools import cached_property

import numpy as np
import pandas as pd
import scipy.sparse as sp


@dataclass
class Interactions:
    n_users: int
    n_items: int
    users: np.ndarray
    items: np.ndarray
    ratings: np.ndarray

    @classmethod
    def from_frame(cls, df: pd.DataFrame, n_users: int, n_items: int) -> "Interactions":
        d = df.sort_values(["user", "item"], kind="stable")
        return cls(n_users, n_items, d["user"].to_numpy(np.int64), d["item"].to_numpy(np.int64), d["rating"].to_numpy(np.float64))

    def __len__(self) -> int:
        return len(self.users)

    def filtered(self, mask: np.ndarray) -> "Interactions":
        return Interactions(self.n_users, self.n_items, self.users[mask], self.items[mask], self.ratings[mask])

    @cached_property
    def binary(self) -> sp.csr_matrix:
        m = sp.csr_matrix((np.ones(len(self)), (self.users, self.items)), shape=(self.n_users, self.n_items))
        m.sum_duplicates()
        m.data[:] = 1.0
        return m

    @cached_property
    def item_counts(self) -> np.ndarray:
        return np.bincount(self.items, minlength=self.n_items).astype(np.float64)

    @cached_property
    def user_counts(self) -> np.ndarray:
        return np.bincount(self.users, minlength=self.n_users).astype(np.int64)

    @cached_property
    def catalog(self) -> np.ndarray:
        """Boolean mask of items with at least one rating in this data."""
        return self.item_counts > 0

    @cached_property
    def global_mean(self) -> float:
        return float(self.ratings.mean())

    def user_items(self, u: int) -> tuple[np.ndarray, np.ndarray]:
        """Item indices and ratings of one user (rows are sorted by user, so this is a slice)."""
        lo, hi = self._ptr[u], self._ptr[u + 1]
        return self.items[lo:hi], self.ratings[lo:hi]

    @cached_property
    def _ptr(self) -> np.ndarray:
        return np.concatenate([[0], np.cumsum(np.bincount(self.users, minlength=self.n_users))])

    @cached_property
    def item_users(self) -> "Interactions":
        """The same data with users and items swapped (rows sorted by item), for the ALS item step."""
        return Interactions.from_frame(
            pd.DataFrame({"user": self.items, "item": self.users, "rating": self.ratings}), self.n_items, self.n_users
        )
