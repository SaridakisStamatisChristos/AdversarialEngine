"""Descriptive calibration of fixed aggregate laboratory classification results.

The module measures reported outcomes; it does not train a classifier, select
decision thresholds, model online behavior, or generate traffic.
"""
from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction
import math
from .inference import wilson_interval

MAX_TOTAL = 10**12
MAX_GROUPS = 10000


def _count(value: int) -> None:
    if type(value) is not int or not 0 <= value <= MAX_TOTAL:
        raise ValueError("invalid count")


def _exact(value: Fraction | None) -> dict | None:
    if value is None:
        return None
    return {"numerator": str(value.numerator), "denominator": str(value.denominator),
            "approx": float(value)}


def _rate(successes: int, n: int) -> dict:
    return {"rate": _exact(Fraction(successes, n)) if n else None,
            "wilson_95": wilson_interval(successes, n) if n else None,
            "denominator": n}


@dataclass(frozen=True)
class Confusion:
    true_positive: int
    false_positive: int
    true_negative: int
    false_negative: int

    def __post_init__(self):
        for x in (self.true_positive, self.false_positive, self.true_negative, self.false_negative):
            _count(x)
        if sum((self.true_positive, self.false_positive, self.true_negative, self.false_negative)) > MAX_TOTAL:
            raise ValueError("table exceeds total count limit")

    def report(self) -> dict:
        tp, fp, tn, fn = self.true_positive, self.false_positive, self.true_negative, self.false_negative
        return {"counts": {"true_positive": tp, "false_positive": fp,
                           "true_negative": tn, "false_negative": fn},
                "accuracy": _rate(tp+tn,tp+fp+tn+fn),
                "sensitivity": _rate(tp,tp+fn),
                "specificity": _rate(tn,tn+fp),
                "false_positive_rate": _rate(fp,fp+tn),
                "precision": _rate(tp,tp+fp),
                "false_negative_rate": _rate(fn,fn+tp)}


@dataclass(frozen=True)
class ForecastGroup:
    """A fixed exact rational forecast repeated for a group of outcomes."""
    probability: Fraction
    positives: int
    negatives: int

    def __post_init__(self):
        if type(self.probability) is not Fraction or not 0 <= self.probability <= 1:
            raise ValueError("probability must be a Fraction in [0,1]")
        if self.probability.denominator > MAX_TOTAL:
            raise ValueError("forecast denominator exceeds limit")
        _count(self.positives)
        _count(self.negatives)
        if self.positives+self.negatives > MAX_TOTAL:
            raise ValueError("group exceeds total limit")


def summarize(groups: tuple[ForecastGroup, ...]) -> dict:
    """Brier score and grouped absolute calibration error.

    Identical forecast levels are merged before calibration is calculated.
    Exact rational accumulation is avoided across arbitrary denominators:
    scores use stable floating-point summation, per-level rates are exact.
    """
    if type(groups) is not tuple or len(groups) > MAX_GROUPS:
        raise ValueError("invalid group collection")
    counts: dict[Fraction, tuple[int,int]] = {}
    total = 0
    for g in groups:
        if type(g) is not ForecastGroup:
            raise ValueError("invalid group")
        total += g.positives+g.negatives
        if total > MAX_TOTAL:
            raise ValueError("total exceeds limit")
        a,b = counts.get(g.probability,(0,0))
        counts[g.probability] = (a+g.positives,b+g.negatives)
    levels = []
    brier_terms, gap_terms, log_terms = [], [], []
    infinite = False
    for p,(a,b) in sorted(counts.items()):
        n = a+b
        if not n:
            continue
        rate = Fraction(a,n)
        levels.append({"forecast":_exact(p), "observed":_rate(a,n),
                       "absolute_gap":_exact(abs(p-rate))})
        # Calculate per-group products exactly, then round only once per term.
        brier_terms.append(float((a*(1-p)**2+b*p**2)/total))
        gap_terms.append(float(abs(n*p-a)/total))
        if (a and p == 0) or (b and p == 1):
            infinite = True
        else:
            if a:
                log_terms.append(-(a/total)*math.log(float(p)))
            if b:
                log_terms.append(-(b/total)*math.log(float(1-p)))
    return {"total":total,"levels":levels,
            "brier_score":math.fsum(brier_terms) if total else None,
            "grouped_absolute_calibration_error":math.fsum(gap_terms) if total else None,
            "log_loss_nats":math.fsum(log_terms) if total and not infinite else None,
            "log_loss_infinite":infinite}


def diagnostics() -> dict:
    f=Fraction
    return {"calibration_schema":1,
            "scope":"Fixed fictional laboratory classification results; descriptive only",
            "confusion":Confusion(18,3,27,2).report(),
            "forecast":summarize((ForecastGroup(f(1,4),2,6),
                                   ForecastGroup(f(3,4),6,2))),
            "empty":summarize(()),
            "endpoint_conflict":summarize((ForecastGroup(f(0),1,0),))}


def main():
    import json
    print(json.dumps(diagnostics(),sort_keys=True,indent=2,allow_nan=False))


if __name__ == "__main__":
    main()
