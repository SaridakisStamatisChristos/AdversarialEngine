"""Numerically defensive information theory for finite discrete distributions.

All logarithmic quantities are in bits. No service-specific models, traffic
generation, or optimization of synthetic populations.
"""
from __future__ import annotations

import math

MAX_CELLS = 100_000
LN2 = math.log(2.0)


def probability(values: tuple[float, ...]) -> tuple[float, ...]:
    """Validate a finite probability vector; normalize rounding-level mass error."""
    if not isinstance(values, (tuple, list)) or not 1 <= len(values) <= MAX_CELLS:
        raise ValueError("invalid distribution shape")
    if any(type(x) not in (int, float) or not 0 <= x <= 1 for x in values):
        raise ValueError("invalid probability")
    mass = math.fsum(values)
    if not math.isclose(mass, 1.0, rel_tol=0.0, abs_tol=1e-12):
        raise ValueError("distribution must sum to one")
    return tuple(x / mass for x in values)


def pair(p, q):
    a, b = probability(p), probability(q)
    if len(a) != len(b):
        raise ValueError("distributions must have matching support size")
    return a, b


def entropy(p) -> float:
    a = probability(p)
    return math.fsum(-x * math.log2(x) for x in a if x > 0)


def _gkl(x: float, y: float) -> float:
    """Generalized KL cell in nats, stable close to equal probabilities."""
    if x == y:
        return 0.0
    if y == 0:
        return math.inf
    if x == 0:
        return y
    delta = x - y
    if abs(delta) <= y * 0.125:
        r = delta / y
        # (1+r)log(1+r)-r = sum_{n>=2} (-1)^n r^n/[n(n-1)].
        # Factoring the leading term avoids unnecessary cancellation.
        power = 1.0
        terms = []
        for n in range(2, 20):
            terms.append(power / (n * (n - 1)))
            power *= -r
        return (delta * r) * math.fsum(terms)
    # Subtract logs rather than form x/y, which may overflow.
    return max(0.0, x * (math.log(x) - math.log(y)) - delta)


def _kl(a, b) -> float:
    return math.fsum(_gkl(x, y) for x, y in zip(a, b)) / LN2


def kl_divergence(p, q) -> float:
    """D_KL(p||q), positive infinity for a positive-mass support mismatch."""
    return _kl(*pair(p, q))


def js_divergence(p, q) -> float:
    """Equal-weight Jensen-Shannon divergence in [0,1] bits."""
    a, b = pair(p, q)
    m = tuple((x + y) * 0.5 for x, y in zip(a, b))
    # A half of the smallest subnormal may round to zero. Such a cell's
    # exact contribution is below representable binary64 precision.
    terms = (_gkl(x, z) + _gkl(y, z) for x, y, z in zip(a, b, m) if z)
    return min(1.0, math.fsum(terms) / (2 * LN2))


def hellinger_distance(p, q) -> float:
    """Hellinger distance, square-root convention, in [0,1]."""
    a, b = pair(p, q)
    return min(1.0, math.sqrt(math.fsum(
        (math.sqrt(x) - math.sqrt(y)) ** 2 for x, y in zip(a, b)) / 2))


def total_variation(p, q) -> float:
    a, b = pair(p, q)
    return min(1.0, math.fsum(abs(x-y) for x, y in zip(a, b)) / 2)


def diagnostics() -> dict:
    """Fixed mathematical illustrations, not empirical classifier results."""
    cases = (
        ("identical", (0.5, 0.5), (0.5, 0.5)),
        ("disjoint", (1.0, 0.0), (0.0, 1.0)),
        ("overlap", (0.5, 0.5), (0.75, 0.25)),
    )
    rows = []
    for name, p, q in cases:
        kl = kl_divergence(p, q)
        rows.append({"case": name, "entropy_p_bits": entropy(p),
                     "entropy_q_bits": entropy(q),
                     "kl_bits": kl if math.isfinite(kl) else None,
                     "kl_infinite": math.isinf(kl),
                     "js_bits": js_divergence(p, q),
                     "hellinger": hellinger_distance(p, q),
                     "total_variation": total_variation(p, q)})
    return {"information_schema": 1, "scope": "Fixed mathematical examples", "cases": rows}


def main():
    import json
    print(json.dumps(diagnostics(), sort_keys=True, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
