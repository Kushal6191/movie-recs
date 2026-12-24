"""Download MovieLens 100K from pinned GitHub copies and verify SHA-256 checksums.

    python data/fetch_data.py            # writes data/raw/{u.data,u.item,u.user,README}

The files are NOT stored in this repository: the GroupLens terms forbid
redistribution without separate permission (see data/PROVENANCE.md). Each file is
downloaded from a commit-pinned GitHub copy of the unmodified ml-100k folder and
accepted only if its SHA-256 matches the value below. Standard library only.
"""

from __future__ import annotations

import hashlib
import sys
import urllib.request
from pathlib import Path

RAW_DIR = Path(__file__).resolve().parent / "raw"

# (owner/repo, commit). Every mirror was checked to hold byte-identical u.data, u.item and u.user.
MIRRORS = (
    ("20XYSong/PMF", "1ff603998309e4081db534c858458094df7a4533"),
    ("Furkanbtk1/matrix-factorization-recommender-system", "73fbda81b05733a9acf24284d1c5f9a0acb1c89c"),
    ("Blosc/movielens-bench", "4c65e4a54ad2ff5852125edd3c6c8ca9fb9c6930"),
)

# file name -> (sha256, size in bytes)
FILES = {
    "u.data": ("06416e597f82b7342361e41163890c81036900f418ad91315590814211dca490", 1979173),
    "u.item": ("553841ebc7de3a0fd0d6b62a204ea30c1e651aacfb2814c7a6584ac52f2c5701", 236344),
    "u.user": ("f120e114da2e8cf314fd28f99417c94ae9ddf1cb6db8ce0e4b5995d40e90e62c", 22628),
    "README": ("4883b8cf340ed0059971b33f56ad3adc88a40792108ebca3d24aafc4c82e8b52", 6750),
}


def sha256_of(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def verify(path: Path, name: str) -> bool:
    return path.is_file() and path.stat().st_size == FILES[name][1] and sha256_of(path) == FILES[name][0]


def _download(url: str) -> bytes:
    with urllib.request.urlopen(url, timeout=60) as r:  # noqa: S310 (fixed https GitHub URLs)
        return r.read()


def fetch(raw_dir: Path = RAW_DIR) -> list[str]:
    """Make raw_dir hold all verified files. Returns the names that had to be downloaded."""
    raw_dir.mkdir(parents=True, exist_ok=True)
    downloaded = []
    for name, (digest, _size) in FILES.items():
        target = raw_dir / name
        if verify(target, name):
            continue
        for repo, commit in MIRRORS:
            url = f"https://raw.githubusercontent.com/{repo}/{commit}/ml-100k/{name}"
            try:
                blob = _download(url)
            except OSError as exc:
                print(f"  {name}: {repo} failed ({exc})", file=sys.stderr)
                continue
            if hashlib.sha256(blob).hexdigest() != digest:
                print(f"  {name}: {repo} returned a file with the wrong SHA-256; skipped", file=sys.stderr)
                continue
            tmp = target.with_suffix(".part")
            tmp.write_bytes(blob)
            tmp.replace(target)
            downloaded.append(name)
            break
        else:
            raise SystemExit(f"Could not obtain a checksum-verified {name} from any mirror.")
    return downloaded


if __name__ == "__main__":
    got = fetch()
    print(f"MovieLens 100K ready in {RAW_DIR} (downloaded: {', '.join(got) if got else 'nothing, already verified'})")
