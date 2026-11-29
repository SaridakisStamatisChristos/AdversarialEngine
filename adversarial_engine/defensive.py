"""Offline defensive checks on fixed aggregate-count fixtures.

These are mathematical test vectors, not synthetic users or traffic traces.
No configurable fault injection, external target, or behavioral simulation.
"""
from __future__ import annotations

import hashlib
import json
import math
from dataclasses import asdict
from .benchmark import validate, metrics
from .core import estimate
from .fixtures import Collection, collections

METHODS = ("pooled", "cohort_median")
EXPOSURES = (100,) * 9
OFFSETS = (-4, -3, -2, -1, 0, 1, 2, 3, 4)


def fixture_counts(grade: int) -> tuple[tuple[int, ...], tuple[int, ...], float]:
    """Fixed balanced integer counts; one predetermined inverted measurement channel."""
    if type(grade) is not int or not 0 <= grade <= 3:
        raise ValueError("grade outside [0,3]")
    center = 8 + 25 * grade
    clean = tuple(center + offset for offset in OFFSETS)
    corrupted = (100-clean[0],) + clean[1:]
    return clean, corrupted, center / 100


def evaluate_collection(c: Collection, k: int = 5) -> dict:
    validate(c)
    if type(k) is not int or not 1 <= k <= 10000:
        raise ValueError("invalid cutoff")
    docs = tuple(sorted(c.documents, key=lambda d: d.id))
    methods = {}
    for method in METHODS:
        robust = method == "cohort_median"
        rows = []
        for q in c.judgments:
            grades = dict(q.grades)
            clean_scores, fault_scores, truth = {}, {}, {}
            for d in docs:
                clean, fault, p = fixture_counts(grades.get(d.id, 0))
                truth[d.id] = p
                clean_scores[d.id] = estimate(list(EXPOSURES), list(clean), robust)
                fault_scores[d.id] = estimate(list(EXPOSURES), list(fault), robust)
            def score(values):
                order = tuple(sorted(values, key=lambda d: (-values[d], d)))
                return {
                    "ranking": metrics(order, grades, k),
                    "mean_absolute_calibration_error": math.fsum(
                        abs(values[d] - truth[d]) for d in truth) / len(truth),
                }
            rows.append({"query_id": q.query_id, "clean": score(clean_scores),
                         "fixed_fault": score(fault_scores),
                         "mean_absolute_estimator_shift": math.fsum(
                             abs(clean_scores[d]-fault_scores[d]) for d in truth)/len(truth)})
        def aggregate(condition):
            eligible = [r[condition]["ranking"] for r in rows
                        if r[condition]["ranking"]["ndcg_at_k"] is not None]
            keys = ("ndcg_at_k", "recall_at_k", "mrr_at_k")
            return {"ranking_macro": {
                        key: math.fsum(x[key] for x in eligible)/len(eligible) if eligible else None
                        for key in keys},
                    "scored_queries": len(eligible),
                    "excluded_no_relevant": len(rows)-len(eligible),
                    "macro_calibration_error": math.fsum(
                        r[condition]["mean_absolute_calibration_error"] for r in rows)/len(rows)}
        a, b = aggregate("clean"), aggregate("fixed_fault")
        methods[method] = {"clean": a, "fixed_fault": b, "queries": rows,
                           "calibration_error_change": b["macro_calibration_error"]-a["macro_calibration_error"],
                           "macro_estimator_shift": math.fsum(
                               r["mean_absolute_estimator_shift"] for r in rows)/len(rows)}
    return {"collection": c.name, "split": c.split, "document_count": len(docs),
            "query_count": len(c.judgments), "methods": methods}


def benchmark(k: int = 5) -> dict:
    fixtures = collections()
    payload = json.dumps([asdict(c) for c in fixtures],sort_keys=True,separators=(",",":"))
    return {"defensive_schema": 1, "cutoff": k,
            "fixture_sha256": hashlib.sha256(payload.encode()).hexdigest(),
            "scope": "Fixed fictional aggregate measurement fault; deterministic diagnostic, not population inference",
            "collections": [evaluate_collection(c,k) for c in fixtures]}


def main(argv=None):
    import argparse
    from pathlib import Path
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--k",type=int,default=5)
    p.add_argument("--output",type=Path)
    a = p.parse_args(argv)
    try:
        report = json.dumps(benchmark(a.k),sort_keys=True,indent=2,allow_nan=False)+"\n"
        if a.output is None:
            print(report,end="")
        else:
            with a.output.open("x",encoding="utf-8") as f:
                f.write(report)
    except (ValueError,OSError) as exc:
        p.exit(2,f"error: {exc}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
