import numpy as np
import pandas as pd
import pytest

from recs import data
from recs.split import Split, boundary_ties, check_no_leakage, chronological_split, merge_history, tied_share, user_temporal_split

from conftest import frame


def synthetic(n_users=30, per_user=25, seed=0):
    rng = np.random.default_rng(seed)
    rows = []
    for u in range(n_users):
        start = int(rng.integers(0, 5000))
        items = rng.choice(200, per_user, replace=False)
        for k, i in enumerate(items):
            rows.append((u, int(i), int(rng.integers(1, 6)), start + k * 7))
    return frame(rows)


def test_chronological_split_partitions_and_orders_time():
    df = synthetic()
    sp = chronological_split(df, 0.6, 0.1)
    assert len(sp.train) + len(sp.val) + len(sp.test) == len(df)
    assert sp.train.ts.max() < sp.val.ts.min() <= sp.val.ts.max() < sp.test.ts.min()
    check_no_leakage(sp)


def test_chronological_split_never_separates_equal_timestamps():
    df = frame([(u, i, 3, t) for t in (1, 2, 3, 4, 5) for u, i in [(0, t), (1, t), (2, t), (3, t)]])
    sp = chronological_split(df, 0.5, 0.2)
    parts = [set(p.ts) for p in (sp.train, sp.val, sp.test)]
    assert not (parts[0] & parts[1] or parts[0] & parts[2] or parts[1] & parts[2])


def test_chronological_split_fractions_are_roughly_respected():
    df = synthetic(60, 40)
    sp = chronological_split(df, 0.6, 0.1)
    n = len(df)
    assert abs(len(sp.train) / n - 0.6) < 0.02 and abs(len(sp.val) / n - 0.1) < 0.02


def test_chronological_split_rejects_bad_fractions():
    with pytest.raises(ValueError):
        chronological_split(synthetic(), 0.9, 0.2)


def test_check_no_leakage_catches_a_leaky_split():
    df = synthetic()
    sp = chronological_split(df, 0.6, 0.1)
    leaky = Split("leaky", sp.train, sp.val, pd.concat([sp.test, sp.train.head(3)], ignore_index=True))
    with pytest.raises(AssertionError):
        check_no_leakage(leaky)
    swapped = Split("swapped", sp.test, sp.val, sp.train)
    with pytest.raises(AssertionError):
        check_no_leakage(swapped)


def test_user_temporal_split_orders_each_user_and_covers_every_user():
    df = synthetic()
    sp = user_temporal_split(df, 0.1, 0.2)
    check_no_leakage(sp, per_user=True)
    for part in (sp.train, sp.val, sp.test):
        assert part.user.nunique() == df.user.nunique()
    assert len(sp.train) + len(sp.val) + len(sp.test) == len(df)
    first_test = sp.test.groupby("user").ts.min()
    last_hist = merge_history(sp.train, sp.val).groupby("user").ts.max()
    assert (last_hist <= first_test).all()


def test_user_temporal_split_sizes_per_user():
    df = synthetic(per_user=25)
    sp = user_temporal_split(df, 0.1, 0.2)
    assert (sp.test.groupby("user").size() == 5).all()
    assert (sp.val.groupby("user").size() == 2).all()  # round(2.5) = 2 (banker's rounding)


def test_user_temporal_split_breaks_ties_randomly_not_by_item_id():
    ids = list(range(40))
    df = frame([(0, i, 4, 100) for i in ids])  # one user, every timestamp equal
    sp = user_temporal_split(df, 0.1, 0.2)
    assert len(sp.test) == 8
    assert sorted(sp.test.item) != ids[-8:]  # not simply the highest item ids
    assert boundary_ties(sp) == 1  # the split reports that its order is arbitrary


def test_user_temporal_tie_break_is_deterministic_and_independent_of_row_order():
    rows = [(u, i, 3, 50) for u in range(4) for i in range(12)]
    df = frame(rows)
    a = user_temporal_split(df, 0.1, 0.2)
    b = user_temporal_split(df.sample(frac=1, random_state=5), 0.1, 0.2)
    key = lambda x: sorted(zip(x.user, x.item))
    assert key(a.test) == key(b.test) and key(a.val) == key(b.val)
    assert key(a.test) != key(user_temporal_split(df, 0.1, 0.2, seed=7).test)  # the seed matters


def test_tied_share_counts_ratings_sharing_a_user_timestamp():
    df = frame([(0, 0, 3, 1), (0, 1, 3, 1), (0, 2, 3, 2), (1, 0, 3, 1)])
    assert tied_share(df) == 0.5


def test_splits_are_deterministic():
    df = synthetic()
    a, b = chronological_split(df, 0.6, 0.1), chronological_split(df.sample(frac=1, random_state=3), 0.6, 0.1)
    assert a.train.sort_values(["user", "item"]).reset_index(drop=True).equals(b.train.sort_values(["user", "item"]).reset_index(drop=True))


def test_validate_ratings_rejects_bad_input():
    good = frame([(1, 1, 3, 10), (2, 2, 4, 11)])
    data.validate_ratings(good)
    with pytest.raises(ValueError):
        data.validate_ratings(frame([(1, 1, 3, 10), (1, 1, 4, 11)]))  # duplicate pair
    with pytest.raises(ValueError):
        data.validate_ratings(frame([(1, 1, 6, 10), (2, 2, 4, 11)]))  # rating out of range
    with pytest.raises(ValueError):
        data.validate_ratings(frame([(1, 1, 3, 10), (3, 2, 4, 11)]))  # user ids not contiguous


def test_real_data_shape_and_splits(real_ratings):
    df = real_ratings
    assert len(df) == 100_000 and df.user.nunique() == 943 and df.item.nunique() == 1682
    assert df.rating.between(1, 5).all()
    sp = chronological_split(df, 0.6, 0.1)
    check_no_leakage(sp)
    assert sp.sizes() == {"train": 60_000, "val": 10_001, "test": 29_999}
    check_no_leakage(user_temporal_split(df), per_user=True)
