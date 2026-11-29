"""Exact deterministic enclosures for offline aggregate measurement statistics.

The statements are conditional mathematical contracts, not statistical
confidence intervals or estimates of real-world detection performance.
"""
from fractions import Fraction
from .robust import _sample


def _budget(n: int, uncertain: int) -> None:
    if type(uncertain) is not int or not 0 <= uncertain < n:
        raise ValueError("invalid uncertain-measurement budget")


def median_retained_enclosure(values, uncertain: int) -> tuple[Fraction, Fraction]:
    """Enclose the median after deleting exactly uncertain observations.

    For sorted x of size n and m=n-uncertain, the jth retained order
    statistic is between x[j] and x[j+uncertain]. Applying this to the
    central order statistic(s) gives attainable lower and upper bounds.
    This is a missing-data sensitivity enclosure, not a population bound.
    """
    xs = sorted(_sample(values))
    n = len(xs)
    _budget(n, uncertain)
    m = n-uncertain
    j, k = (m-1)//2, m//2
    return (xs[j]+xs[k])/2, (xs[j+uncertain]+xs[k+uncertain])/2


def retained_mean_enclosure(values, uncertain: int) -> tuple[Fraction, Fraction]:
    """Exact attainable min/max mean after deleting exactly uncertain values."""
    xs = sorted(_sample(values))
    n = len(xs)
    _budget(n, uncertain)
    m = n-uncertain
    return sum(xs[:m],Fraction(0))/m, sum(xs[n-m:],Fraction(0))/m


def majority_interval(values, lower, upper) -> bool:
    """Whether a strict majority of supplied measurements is in [lower, upper].

    Under this premise their sample median lies in the same interval.
    Returns the premise only; no claim about a hidden clean population.
    """
    xs = _sample(values)
    lo, hi = _sample((lower, upper))
    if lo > hi:
        raise ValueError("reversed interval")
    return 2*sum(lo <= x <= hi for x in xs) > len(xs)
