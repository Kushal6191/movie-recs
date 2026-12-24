"""Regenerate every committed output in results/ from the raw MovieLens files (python data/fetch_data.py first)."""

import sys
from pathlib import Path

from threadpoolctl import threadpool_limits

ROOT = Path(__file__).resolve().parent

if __name__ == "__main__":
    sys.path.insert(0, str(ROOT))
    from recs.report import build

    with threadpool_limits(limits=1):  # one BLAS thread: results do not depend on the core count
        r = build(ROOT / "results")
    t = r["targets"]
    for x in t.itertuples():
        print(f"{x.protocol} {x.criterion.split(' ')[0]} [{x.segment}] {x.challenger} vs {x.baseline}: NDCG@10 {x.ndcg10_challenger:.4f} vs {x.ndcg10_baseline:.4f}, "
              f"{x.relative_improvement * 100:+.1f}% (95% CI {x.rel_ci_low * 100:+.1f}% to {x.rel_ci_high * 100:+.1f}%): {x.verdict}")
