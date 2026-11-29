"""Replicated defensive robustness evaluation for the fixed fictional corpus."""
from __future__ import annotations

import math
import random
from statistics import mean, stdev
from .core import run

MAX_WORK = 10_000_000
METRICS = ("ndcg_at_5", "top1_accuracy")
METHODS = ("pooled", "cohort_median")


def summarize(values: list[float]) -> dict:
    """Descriptive sample statistics; no normality or causal claims."""
    if len(values) < 2 or any(not math.isfinite(x) or not -1 <= x <= 1 for x in values):
        raise ValueError("at least two finite bounded observations required")
    return {"mean": mean(values), "sample_sd": stdev(values),
            "minimum": min(values), "maximum": max(values), "n": len(values)}


def bootstrap_mean(values: list[float], seed: int, draws: int = 2000) -> tuple[float, float]:
    """Percentile bootstrap over independent simulation replicates."""
    summarize(values)
    if type(draws) is not int or not 100 <= draws <= 10000:
        raise ValueError("draw count outside supported range")
    if len(values) > 200:
        raise ValueError("at most 200 replicates")
    rng = random.Random(seed)
    n = len(values)
    sample = sorted(math.fsum(values[rng.randrange(n)] for _ in range(n))/n
                    for _ in range(draws))
    return sample[math.floor(0.025*(draws-1))], sample[math.ceil(0.975*(draws-1))]


def evaluate(sessions: int = 10000, replicates: int = 20, seed: int = 42) -> dict:
    if type(replicates) is not int or not 2 <= replicates <= 200:
        raise ValueError("replicates must be in [2,200]")
    if type(sessions) is not int or sessions < 1 or sessions * replicates > MAX_WORK:
        raise ValueError("total observation budget exceeded or invalid")
    if type(seed) is not int or not 0 <= seed < 2**64:
        raise ValueError("seed outside uint64 range")
    rng = random.Random(seed)
    seeds = []
    used = set()
    while len(seeds) < replicates:
        s = rng.getrandbits(64)
        if s not in used:
            used.add(s)
            seeds.append(s)
    rows = [run(sessions, s) for s in seeds]
    summary = {}
    for method in METHODS:
        summary[method] = {}
        for metric in METRICS:
            clean = [r["clean"][method][metric] for r in rows]
            corrupted = [r["contaminated"][method][metric] for r in rows]
            losses = [a-b for a,b in zip(clean,corrupted)]
            summary[method][metric] = {
                "clean": summarize(clean), "contaminated": summarize(corrupted),
                "paired_loss": summarize(losses),
                "paired_loss_bootstrap_95": bootstrap_mean(losses, rng.getrandbits(64)),
            }
    comparison = {}
    for metric in METRICS:
        values = [(r["clean"]["pooled"][metric]-r["contaminated"]["pooled"][metric])
                  -(r["clean"]["cohort_median"][metric]-r["contaminated"]["cohort_median"][metric])
                  for r in rows]
        # Difference of two losses has range [-2,2]; scale only for shared validation.
        scaled = [v/2 for v in values]
        stats = summarize(scaled)
        for k in ("mean","sample_sd","minimum","maximum"):
            stats[k] *= 2
        comparison[metric] = {"loss_reduction": stats,
                              "bootstrap_95": [2*x for x in bootstrap_mean(scaled,rng.getrandbits(64))]}
    return {"evaluation_schema": 1, "sessions_per_replicate": sessions,
            "replicates": replicates, "master_seed": seed, "replicate_seeds": seeds,
            "total_observations": sessions*replicates,
            "summary": summary, "comparison": comparison,
            "replicate_results": [{k:r[k] for k in ("seed","clean","contaminated","lexical_baseline")}
                                  for r in rows],
            "scope": "Fixed fictional corpus; paired label fault; exploratory intervals, not external validity"}


def main(argv=None):
    import argparse
    import json
    from pathlib import Path
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--sessions", type=int, default=10000)
    p.add_argument("--replicates", type=int, default=20)
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--output", type=Path)
    a = p.parse_args(argv)
    try:
        s = json.dumps(evaluate(a.sessions,a.replicates,a.seed),sort_keys=True,indent=2,allow_nan=False)
        if a.output:
            with a.output.open("x", encoding="utf-8") as f:
                f.write(s+"\n")
        else:
            print(s)
    except (ValueError,OSError) as exc:
        p.exit(2,f"error: {exc}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
