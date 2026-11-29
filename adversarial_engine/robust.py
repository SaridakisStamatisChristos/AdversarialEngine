"""Bounded exact descriptive statistics for offline laboratory measurements.

No classifier training, ranking manipulation, or external traffic.
All arithmetic results are exact rationals of the supplied measurements.
"""
from __future__ import annotations

from fractions import Fraction

MAX_VALUES = 100_000
MAX_MAGNITUDE = 10**12
MAX_DENOMINATOR = 10**6


def _sample(values) -> tuple[Fraction, ...]:
    if type(values) not in (tuple, list) or not 1 <= len(values) <= MAX_VALUES:
        raise ValueError("invalid or empty sample")
    result = []
    for x in values:
        if type(x) not in (int, Fraction):
            raise ValueError("measurements must be integers or exact fractions")
        q = Fraction(x)
        if abs(q) > MAX_MAGNITUDE or q.denominator > MAX_DENOMINATOR:
            raise ValueError("measurement exceeds bounds")
        # Fixed decimal grid bounds denominator growth during exact summation.
        if MAX_DENOMINATOR % q.denominator:
            raise ValueError("measurement must lie on the millionth-unit grid")
        result.append(q)
    return tuple(result)


def _median(sorted_values) -> Fraction:
    n = len(sorted_values)
    middle = n // 2
    if n % 2:
        return sorted_values[middle]
    return (sorted_values[middle-1]+sorted_values[middle])/2


def mean(values) -> Fraction:
    xs = _sample(values)
    return sum(xs, Fraction(0))/len(xs)


def median(values) -> Fraction:
    return _median(sorted(_sample(values)))


def median_absolute_deviation(values) -> Fraction:
    xs = _sample(values)
    center = _median(sorted(xs))
    return _median(sorted(abs(x-center) for x in xs))


def quantile(values, p: Fraction) -> Fraction:
    """Linear interpolation between adjacent order statistics (type 7)."""
    if type(p) is not Fraction or not 0 <= p <= 1 or p.denominator > MAX_DENOMINATOR:
        raise ValueError("invalid quantile probability")
    xs = sorted(_sample(values))
    position = (len(xs)-1)*p
    i = position.numerator//position.denominator
    if i == len(xs)-1:
        return xs[i]
    return xs[i]+(position-i)*(xs[i+1]-xs[i])


def interquartile_range(values) -> Fraction:
    return quantile(values,Fraction(3,4))-quantile(values,Fraction(1,4))


def _encode(q: Fraction) -> dict:
    return {"numerator":str(q.numerator),"denominator":str(q.denominator),
            "approx":float(q)}


def summarize(values) -> dict:
    xs = sorted(_sample(values))
    n = len(xs)
    center = _median(xs)
    def quartile(p):
        position = (n-1)*p
        i = position.numerator//position.denominator
        if i == n-1:
            return xs[i]
        return xs[i]+(position-i)*(xs[i+1]-xs[i])
    return {"count":n,"minimum":_encode(xs[0]),"maximum":_encode(xs[-1]),
            "mean":_encode(sum(xs,Fraction(0))/n),"median":_encode(center),
            "mad":_encode(_median(sorted(abs(x-center) for x in xs))),
            "iqr":_encode(quartile(Fraction(3,4))-quartile(Fraction(1,4)))}


def diagnostics() -> dict:
    fixtures = (("symmetric",(10,11,12,13,14)),
                ("instrument_outlier",(10,11,12,13,100)),
                ("constant",(7,7,7)),
                ("fractional",(Fraction(1,10),Fraction(2,10),Fraction(3,10))))
    return {"robust_schema":1,
            "scope":"Fixed fictional instrument measurements; descriptive statistics only",
            "cases":[{"case":name,"statistics":summarize(values)} for name,values in fixtures]}


def main():
    import json
    print(json.dumps(diagnostics(),sort_keys=True,indent=2,allow_nan=False))


if __name__ == "__main__":
    main()
