"""Load and validate MovieLens 100K from data/raw (fetched by data/fetch_data.py)."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = ROOT / "data" / "raw"

GENRES = (
    "unknown", "Action", "Adventure", "Animation", "Children's", "Comedy", "Crime", "Documentary", "Drama",
    "Fantasy", "Film-Noir", "Horror", "Musical", "Mystery", "Romance", "Sci-Fi", "Thriller", "War", "Western",
)


class DataMissing(RuntimeError):
    """Raised when the raw MovieLens files have not been fetched."""


def data_available(raw_dir: Path = RAW_DIR) -> bool:
    return all((raw_dir / f).is_file() for f in ("u.data", "u.item", "u.user"))


def require_data_env() -> bool:
    """True when CI demands that data-dependent tests must run rather than skip."""
    return os.environ.get("REQUIRE_DATA") == "1"


def _need(raw_dir: Path, name: str) -> Path:
    p = raw_dir / name
    if not p.is_file():
        raise DataMissing(f"{p} not found. Run: python data/fetch_data.py")
    return p


def load_ratings(raw_dir: Path = RAW_DIR) -> pd.DataFrame:
    """Ratings with zero-based integer `user` and `item` indices, plus `rating` and unix `ts`."""
    df = pd.read_csv(_need(raw_dir, "u.data"), sep="\t", names=["user", "item", "rating", "ts"], dtype="int64")
    validate_ratings(df)
    df["user"] -= 1
    df["item"] -= 1
    return df


def validate_ratings(df: pd.DataFrame) -> None:
    if df.isna().any().any():
        raise ValueError("missing values in ratings")
    if not df["rating"].between(1, 5).all():
        raise ValueError("ratings outside 1..5")
    if df.duplicated(["user", "item"]).any():
        raise ValueError("duplicate (user, item) pairs")
    for col in ("user", "item"):
        ids = np.sort(df[col].unique())
        if ids[0] != 1 or ids[-1] != len(ids):
            raise ValueError(f"{col} ids are not contiguous from 1")


def load_items(raw_dir: Path = RAW_DIR) -> pd.DataFrame:
    cols = ["item_id", "title", "release", "video_release", "url", *GENRES]
    df = pd.read_csv(_need(raw_dir, "u.item"), sep="|", names=cols, encoding="latin-1")
    df["item"] = df["item_id"] - 1
    df["year"] = pd.to_datetime(df["release"], format="%d-%b-%Y", errors="coerce").dt.year
    df["genres"] = df[list(GENRES)].apply(lambda r: ", ".join(g for g in GENRES if r[g] == 1 and g != "unknown"), axis=1)
    return df[["item", "title", "year", "genres"]].sort_values("item").reset_index(drop=True)


def load_users(raw_dir: Path = RAW_DIR) -> pd.DataFrame:
    df = pd.read_csv(_need(raw_dir, "u.user"), sep="|", names=["user_id", "age", "gender", "occupation", "zip"], dtype={"zip": str})
    df["user"] = df["user_id"] - 1
    return df[["user", "age", "gender", "occupation"]].sort_values("user").reset_index(drop=True)


@dataclass(frozen=True)
class Dims:
    n_users: int
    n_items: int


def dims(df: pd.DataFrame) -> Dims:
    return Dims(int(df["user"].max()) + 1, int(df["item"].max()) + 1)
