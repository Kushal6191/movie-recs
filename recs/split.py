"""Time-aware splits. All functions are pure and never look at ratings outside the frame passed in."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from . import SEED


@dataclass(frozen=True)
class Split:
    name: str
    train: pd.DataFrame
    val: pd.DataFrame
    test: pd.DataFrame

    def sizes(self) -> dict[str, int]:
        return {"train": len(self.train), "val": len(self.val), "test": len(self.test)}


def chronological_split(df: pd.DataFrame, train_frac: float, val_frac: float, name: str | None = None) -> Split:
    """Global split by timestamp: train < val < test with no timestamp shared across parts.

    The cut timestamps are the timestamps of the ratings at the train/val boundaries, so ratings that
    share the boundary second stay together on the earlier side.
    """
    if not (0 < train_frac and 0 < val_frac and train_frac + val_frac < 1):
        raise ValueError("fractions must be positive and leave room for a test set")
    ts = np.sort(df["ts"].to_numpy())
    n = len(ts)
    t_train = ts[max(int(np.floor(n * train_frac)) - 1, 0)]
    t_val = ts[max(int(np.floor(n * (train_frac + val_frac))) - 1, 0)]
    train = df[df["ts"] <= t_train]
    val = df[(df["ts"] > t_train) & (df["ts"] <= t_val)]
    test = df[df["ts"] > t_val]
    label = name or f"chrono_{round(train_frac * 100)}_{round(val_frac * 100)}_{round((1 - train_frac - val_frac) * 100)}"
    return Split(label, *(p.reset_index(drop=True) for p in (train, val, test)))


def user_temporal_split(df: pd.DataFrame, val_frac: float = 0.1, test_frac: float = 0.2, name: str = "user_temporal", seed: int = SEED) -> Split:
    """Per user: the latest test_frac of ratings are test, the previous val_frac are validation, the rest train.

    Ratings are ordered by timestamp. Most MovieLens 100K ratings share their timestamp with other ratings of the
    same user (their true order is unknown), so ties are broken by a seeded random key that does not depend on the
    row order of `df` or on the item id (item ids correlate with release date, so breaking ties by id would
    silently move newer films into the test set). At least one rating goes to each of val and test, and at least
    one stays in train.
    """
    d = df.sort_values(["user", "item"], kind="stable").reset_index(drop=True)
    d["_tie"] = np.random.default_rng(seed).random(len(d))
    d = d.sort_values(["user", "ts", "_tie"], kind="stable").reset_index(drop=True)
    n_u = d.groupby("user")["user"].transform("size").to_numpy()
    pos = d.groupby("user").cumcount().to_numpy()
    n_test = np.maximum(1, np.rint(n_u * test_frac)).astype(int)
    n_val = np.maximum(1, np.rint(n_u * val_frac)).astype(int)
    if (n_u - n_test - n_val < 1).any():
        raise ValueError("a user is too short to split")
    is_test = pos >= n_u - n_test
    is_val = (pos >= n_u - n_test - n_val) & ~is_test
    d = d.drop(columns="_tie")
    train, val, test = d[~is_test & ~is_val], d[is_val], d[is_test]
    return Split(name, *(p.reset_index(drop=True) for p in (train, val, test)))


def tied_share(df: pd.DataFrame) -> float:
    """Share of ratings that have the same timestamp as another rating by the same user."""
    return float((df.groupby(["user", "ts"])["item"].transform("size") > 1).mean())


def merge_history(*frames: pd.DataFrame) -> pd.DataFrame:
    return pd.concat(frames, ignore_index=True)


def check_no_leakage(split: Split, per_user: bool = False) -> None:
    """Raise AssertionError if the split leaks. Global splits: strict time order. Any split: disjoint pairs."""
    keys = [set(zip(p["user"], p["item"])) for p in (split.train, split.val, split.test)]
    assert not (keys[0] & keys[1] or keys[0] & keys[2] or keys[1] & keys[2]), "a (user, item) pair appears in two parts"
    if per_user:
        for u, g in split.test.groupby("user"):
            before = pd.concat([split.train[split.train.user == u], split.val[split.val.user == u]])
            assert before.empty or before["ts"].max() <= g["ts"].min(), f"user {u}: history after test"
    else:
        assert split.train["ts"].max() < split.val["ts"].min(), "validation overlaps train in time"
        assert split.val["ts"].max() < split.test["ts"].min(), "test overlaps validation in time"


def boundary_ties(split: Split) -> int:
    """Users whose latest history rating shares a timestamp with their earliest test rating (order unknowable)."""
    hist = merge_history(split.train, split.val)
    last = hist.groupby("user")["ts"].max()
    first = split.test.groupby("user")["ts"].min()
    both = last.index.intersection(first.index)
    return int((last[both] == first[both]).sum())
