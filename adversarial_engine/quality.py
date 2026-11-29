"""Descriptive quality checks on fixed fictional aggregate laboratory counts.

Categories are measurement outcomes, not human identities or online events.
Missing measurements are explicit and excluded from observed-only proportions.
No classifier, target configuration, or traffic generation is included.
"""
from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction
from .information import entropy, js_divergence, hellinger_distance

MAX_CATEGORIES = 10000
MAX_TOTAL = 10**12


@dataclass(frozen=True)
class Measurement:
    categories: tuple[str, ...]
    counts: tuple[int, ...]
    missing: int = 0

    def __post_init__(self):
        if type(self.categories) is not tuple or type(self.counts) is not tuple:
            raise ValueError("categories and counts must be tuples")
        if not 1 <= len(self.categories) <= MAX_CATEGORIES or len(self.categories) != len(self.counts):
            raise ValueError("invalid measurement dimensions")
        if any(type(x) is not str or not x or len(x) > 128 for x in self.categories):
            raise ValueError("invalid category name")
        if len(set(self.categories)) != len(self.categories):
            raise ValueError("duplicate category")
        if any(type(x) is not int or not 0 <= x <= MAX_TOTAL for x in (*self.counts,self.missing)):
            raise ValueError("invalid count")
        if self.total > MAX_TOTAL:
            raise ValueError("measurement exceeds total count limit")

    @property
    def observed(self) -> int:
        return sum(self.counts)

    @property
    def total(self) -> int:
        return self.observed + self.missing

    def aligned(self, categories: tuple[str,...]) -> tuple[int,...]:
        if len(categories) != len(self.categories) or set(categories) != set(self.categories):
            raise ValueError("category universes differ")
        lookup = dict(zip(self.categories,self.counts))
        return tuple(lookup[x] for x in categories)

    def summary(self) -> dict:
        return {"observed":self.observed,"missing":self.missing,"total":self.total,
                "missing_fraction": self.missing/self.total if self.total else None,
                "observed_entropy_bits": entropy(tuple(x/self.observed for x in self.counts))
                if self.observed else None}


def _exact(value: Fraction) -> dict:
    return {"numerator":str(value.numerator),"denominator":str(value.denominator),
            "approx":float(value)}


def compare(reference: Measurement, current: Measurement) -> dict:
    """Compare two complete category schemas; missingness is reported separately.

    Observed-only distances describe recorded proportions, not the distribution
    of unobserved values. No hypothesis test or decision threshold is implied.
    """
    categories = tuple(sorted(reference.categories))
    a,b = reference.aligned(categories),current.aligned(categories)
    sa,sb = reference.summary(),current.summary()
    missing_delta = None
    if reference.total and current.total:
        missing_delta = _exact(Fraction(current.missing,current.total)
                               - Fraction(reference.missing,reference.total))
    report = {"reference":sa,"current":sb,"missing_fraction_change":missing_delta,
              "observed_comparison":None}
    if not reference.observed or not current.observed:
        return report
    pa = tuple(Fraction(x,reference.observed) for x in a)
    pb = tuple(Fraction(x,current.observed) for x in b)
    tv = sum((abs(x-y) for x,y in zip(pa,pb)),Fraction(0))/2
    p,q = tuple(map(float,pa)),tuple(map(float,pb))
    report["observed_comparison"] = {
        "total_variation":_exact(tv),
        "jensen_shannon_bits":js_divergence(p,q),
        "hellinger":hellinger_distance(p,q),
        "category_count":len(categories),
    }
    return report


def diagnostics() -> dict:
    """Fixed fictional instrument quality cases; no detector performance claims."""
    names=("pass","review","reject")
    baseline=Measurement(names,(80,15,5))
    cases=(
        ("unchanged_proportions",Measurement(names,(160,30,10))),
        ("instrument_shift",Measurement(names,(60,25,15))),
        ("incomplete_measurement",Measurement(names,(40,7,3),50)),
        ("no_observations",Measurement(names,(0,0,0),100)),
        ("empty_batch",Measurement(names,(0,0,0))),
    )
    return {"quality_schema":1,
            "scope":"Fixed fictional aggregate laboratory measurements; descriptive only",
            "cases":[{"case":name,**compare(baseline,m)} for name,m in cases]}


def main():
    import json
    print(json.dumps(diagnostics(),sort_keys=True,indent=2,allow_nan=False))


if __name__ == "__main__":
    main()
