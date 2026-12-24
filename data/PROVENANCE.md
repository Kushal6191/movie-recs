# Data provenance: MovieLens 100K

## What the data is

MovieLens 100K ("ml-100k"): 100,000 ratings (1 to 5 stars, whole stars) from 943 users on 1,682 movies,
collected by the GroupLens Research Project at the University of Minnesota through the MovieLens website
between 19 September 1997 and 22 April 1998. Every user rated at least 20 movies. The files used here:

| File | Contents | Bytes | SHA-256 |
|---|---|---:|---|
| `u.data` | `user id, item id, rating, unix timestamp` (tab separated) | 1,979,173 | `06416e597f82b7342361e41163890c81036900f418ad91315590814211dca490` |
| `u.item` | movie id, title, release date, URL, 19 genre flags (pipe separated, Latin-1) | 236,344 | `553841ebc7de3a0fd0d6b62a204ea30c1e651aacfb2814c7a6584ac52f2c5701` |
| `u.user` | user id, age, gender, occupation, zip code | 22,628 | `f120e114da2e8cf314fd28f99417c94ae9ddf1cb6db8ce0e4b5995d40e90e62c` |
| `README` | GroupLens summary, usage licence, file descriptions | 6,750 | `4883b8cf340ed0059971b33f56ad3adc88a40792108ebca3d24aafc4c82e8b52` |

## Citation (required by the terms)

F. Maxwell Harper and Joseph A. Konstan. 2015. The MovieLens Datasets: History and Context.
*ACM Transactions on Interactive Intelligent Systems* 5, 4, Article 19 (December 2015), 19 pages.
https://doi.org/10.1145/2827872

Original distribution: https://grouplens.org/datasets/movielens/100k/

## Licence and how this repository handles it

The GroupLens README says the data may be used for research purposes under four conditions: no stated or implied
endorsement by the University of Minnesota or GroupLens; acknowledgement and citation in resulting publications
(above); **no redistribution of the data without separate permission**; and no commercial or revenue-bearing use
without permission from a GroupLens faculty member. The University and the researchers also give no guarantee of
the correctness of the data.

Consequences here:

- **The raw files are not committed.** `data/raw/` is git-ignored. `python data/fetch_data.py` downloads them and
  refuses any file whose SHA-256 differs from the table above. CI does the same.
- Committed results (`results/`) are aggregate metrics, tables and charts computed from the data. They contain no
  ratings, no user-level records and no titles from the dataset except the example titles shown in the README.
- This repository is a non-commercial research and portfolio project. The MIT licence in `LICENSE` covers the code
  only; it does not grant any rights to the MovieLens data.
- No endorsement by GroupLens or the University of Minnesota is stated or implied.

## Where the bytes came from

The GroupLens host (files.grouplens.org) was not reachable from the build environment, so the files were fetched
from public GitHub copies of the unmodified `ml-100k/` folder, pinned by commit:

| Mirror | Commit |
|---|---|
| `20XYSong/PMF` | `1ff603998309e4081db534c858458094df7a4533` |
| `Furkanbtk1/matrix-factorization-recommender-system` | `73fbda81b05733a9acf24284d1c5f9a0acb1c89c` |
| `Blosc/movielens-bench` | `4c65e4a54ad2ff5852125edd3c6c8ca9fb9c6930` |

These are third-party copies. I used them only as a transport and make no claim about their right to host the data.
Downloaded on 2026-12-23. The three mirrors returned byte-identical `u.data`, `u.item` and `u.user` (one of them
carries a differently worded README; the README pinned above is the one two of them share).

What was and was not verified:

- Verified: the three independent copies agree byte for byte; the file has exactly 100,000 rows, 943 distinct users,
  1,682 distinct items, ratings 1 to 5, no duplicate (user, item) pair, and timestamps from 1997-09-20 to
  1998-04-22 (UTC), consistent with the GroupLens README's description.
- **Not verified:** a comparison against the file served by GroupLens itself, because that host could not be
  reached. The agreement of three independent copies and the matching published statistics make an altered file
  unlikely, but the SHA-256 values above are my record of what those copies contain, not GroupLens-published hashes.
- If a mirror disappears, download `ml-100k.zip` from GroupLens, copy `u.data`, `u.item`, `u.user` and `README`
  into `data/raw/`, and run `python data/fetch_data.py`; it will accept them if the hashes match.
