"""Finite-sample inference for independent aggregate laboratory measurements.

No behavioral modeling, live-service testing or traffic integration.
Exact combinatorial tests return rational probabilities; JSON examples
include both exact numerator/denominator and floating approximations.
"""
from __future__ import annotations

from fractions import Fraction
from math import comb, log, sqrt
from statistics import NormalDist

MAX_BINOMIAL_N = 2048
MAX_TABLE_N = 512
MAX_HYPOTHESES = 10000


def _integer(x, name):
    if type(x) is not int or x < 0:
        raise ValueError(f"{name} must be a nonnegative integer")
    return x


def _level(x, name):
    if type(x) not in (int,float) or not 0 < x < 1:
        raise ValueError(f"{name} must lie in (0,1)")
    return float(x)


def binomial_half_test(successes: int, n: int, alternative: str = "two-sided") -> Fraction:
    """Exact test against Bernoulli(1/2), independent fixed-size trials.

    Two-sided uses the probability-ordering convention, which equals
    twice the smaller inclusive tail, capped at one, for this symmetric null.
    """
    _integer(successes, "successes")
    _integer(n, "n")
    if n > MAX_BINOMIAL_N or successes > n:
        raise ValueError("invalid or oversized binomial sample")
    if alternative not in ("less","greater","two-sided"):
        raise ValueError("unknown alternative")
    if alternative == "less":
        numerator = sum(comb(n,k) for k in range(successes+1))
    elif alternative == "greater":
        numerator = sum(comb(n,k) for k in range(successes,n+1))
    else:
        numerator = min(1 << n, 2 * sum(comb(n,k) for k in range(min(successes,n-successes)+1)))
    return Fraction(numerator, 1 << n)


def paired_sign_test(positive: int, negative: int) -> Fraction:
    """Exact two-sided sign test conditional on nonzero independent pairs.

    Ties are excluded by the caller. Empty/non-informative input gives p=1.
    Tests sign balance, not a difference of means.
    """
    _integer(positive, "positive")
    _integer(negative, "negative")
    return binomial_half_test(positive, positive+negative)


def fisher_exact(a: int, b: int, c: int, d: int) -> Fraction:
    """Two-sided Fisher exact test for a 2x2 table with fixed margins.

    Sums probabilities no greater than the observed table probability.
    Integer combinatorial weights avoid floating-point tie ambiguities.
    """
    for x in (a,b,c,d):
        _integer(x, "cell")
    n = a+b+c+d
    if n > MAX_TABLE_N:
        raise ValueError("table exceeds exact-computation limit")
    row, col = a+b, a+c
    lo, hi = max(0,row+col-n), min(row,col)
    def weight(x):
        return comb(col,x)*comb(n-col,row-x)
    observed = weight(a)
    numerator = sum(w for x in range(lo,hi+1) if (w := weight(x)) <= observed)
    return Fraction(numerator,comb(n,row))


def wilson_interval(successes: int, n: int, confidence: float = .95) -> tuple[float,float]:
    """Wilson score interval for independent Bernoulli observations.

    Approximate coverage. Empty sample is uninformative [0,1].
    Confidence values rounding to an infinite normal quantile are rejected.
    """
    _integer(successes,"successes")
    _integer(n,"n")
    if successes > n or n > 10**12:
        raise ValueError("invalid or oversized sample")
    confidence = _level(confidence,"confidence")
    quantile = (1+confidence)/2
    if not 0.5 < quantile < 1:
        raise ValueError("confidence outside binary64 quantile resolution")
    if n == 0:
        return 0.,1.
    z = NormalDist().inv_cdf(quantile)
    p = successes/n
    z2 = z*z
    den = 1+z2/n
    center = (p+z2/(2*n))/den
    half = z*sqrt((p*(1-p)+z2/(4*n))/n)/den
    return (0. if successes == 0 else max(0.,center-half),
            1. if successes == n else min(1.,center+half))


def hoeffding_interval(mean: float, n: int, confidence: float = .95) -> tuple[float,float]:
    """Conservative interval for mean expected value of independent [0,1] variables.

    No normality assumption; n is a fixed sample size, not an optional stop.
    """
    _integer(n,"n")
    if n == 0 or n > 10**12:
        raise ValueError("invalid or oversized sample")
    if type(mean) not in (int,float) or not 0 <= mean <= 1:
        raise ValueError("mean must lie in [0,1]")
    confidence = _level(confidence,"confidence")
    radius = sqrt((log(2)-log(1-confidence))/(2*n))
    return max(0.,mean-radius),min(1.,mean+radius)


def holm_adjust(pvalues) -> tuple[Fraction,...]:
    """Holm step-down adjusted p-values, arbitrary dependence allowed.

    Accepts exact fractions, integers, or finite floats in [0,1].
    Floats are interpreted as their exact binary64 values.
    """
    if not isinstance(pvalues,(list,tuple)) or len(pvalues) > MAX_HYPOTHESES:
        raise ValueError("invalid p-value collection")
    values = []
    for p in pvalues:
        if type(p) not in (int,float,Fraction) or not 0 <= p <= 1:
            raise ValueError("invalid p-value")
        values.append(Fraction(p))
    result = [Fraction(0)]*len(values)
    running = Fraction(0)
    for i, index in enumerate(sorted(range(len(values)),key=values.__getitem__)):
        running = max(running, min(Fraction(1),(len(values)-i)*values[index]))
        result[index] = running
    return tuple(result)


def _encode(p: Fraction) -> dict:
    return {"numerator":str(p.numerator),"denominator":str(p.denominator),"approx":float(p)}


def diagnostics() -> dict:
    """Fixed illustrative mathematical cases, not empirical observations."""
    return {"inference_schema":1,"scope":"Fixed aggregate mathematical examples",
            "binomial_half":_encode(binomial_half_test(8,10)),
            "paired_sign":_encode(paired_sign_test(8,2)),
            "fisher_exact":_encode(fisher_exact(1,9,11,3)),
            "wilson_95":wilson_interval(8,10),
            "hoeffding_95":hoeffding_interval(.8,100),
            "holm_adjusted":[_encode(x) for x in holm_adjust(
                (Fraction(1,100),Fraction(4,100),Fraction(3,100)))]}


def main():
    import json
    print(json.dumps(diagnostics(),sort_keys=True,indent=2,allow_nan=False))


if __name__ == "__main__":
    main()
