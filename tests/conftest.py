import pandas as pd
import pytest

from recs.data import data_available, load_ratings, require_data_env
from recs.interactions import Interactions


def pytest_configure(config):
    config.addinivalue_line("markers", "slow: full regeneration of every output (set RUN_SLOW=1)")


@pytest.fixture(scope="session")
def real_ratings():
    if not data_available():
        if require_data_env():
            pytest.fail("REQUIRE_DATA=1 but data/raw is missing: run python data/fetch_data.py")
        pytest.skip("MovieLens 100K not fetched (python data/fetch_data.py)")
    return load_ratings()


def frame(rows):
    return pd.DataFrame(rows, columns=["user", "item", "rating", "ts"]).astype("int64")


@pytest.fixture
def toy():
    """6 users x 7 items with two taste groups: users 0-2 like items 0-2, users 3-5 like items 3-5; item 6 is rated by one user."""
    rows, ts = [], 0
    for u in range(6):
        liked = [0, 1, 2] if u < 3 else [3, 4, 5]
        for i in liked:
            if not (u in (0, 3) and i in (2, 5)):  # users 0 and 3 miss one item of their group
                rows.append((u, i, 5, ts)); ts += 1
        if u in (2, 5):  # one cross-group rating each, so the groups are not perfectly separable
            rows.append((u, 3 if u == 2 else 0, 2, ts)); ts += 1
    rows.append((5, 6, 4, ts))
    df = frame(rows)
    return df, Interactions.from_frame(df, 6, 7)
