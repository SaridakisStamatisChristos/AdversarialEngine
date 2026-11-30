"""Cross-language verification of offline exact grid measurement kernels."""
from fractions import Fraction
from itertools import combinations, product
from pathlib import Path
import random
import statistics
import subprocess
import sys
import unittest

BINARY = str(Path(sys.argv.pop(1)).resolve())
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from adversarial_engine import robust, estimators, bounds

SCALE = 10**6
MAX_TICK = 10**18
SEED = 0xAE2026
SCALAR = {
    "mean": robust.mean,
    "median": robust.median,
    "mad": robust.median_absolute_deviation,
    "iqr": robust.interquartile_range,
}
SINGLE = {
    "trimmed_mean": estimators.trimmed_mean,
    "winsorized_mean": estimators.winsorized_mean,
    "block_means": estimators.block_means,
    "median_of_means": estimators.median_of_means,
    "median_retained": bounds.median_retained_enclosure,
    "mean_retained": bounds.retained_mean_enclosure,
}


def reference(op, ticks, params):
    xs = [Fraction(x, SCALE) for x in ticks]
    if op == "summary":
        return tuple(f(xs) for f in SCALAR.values())
    if op in SCALAR:
        return SCALAR[op](xs)
    if op in SINGLE:
        return SINGLE[op](xs, *params)
    if op == "quantile":
        return robust.quantile(xs, Fraction(*params))
    if op == "majority_interval":
        return bounds.majority_interval(xs, *(Fraction(x, SCALE) for x in params))
    raise AssertionError(op)


def wire(result):
    if type(result) is bool:
        return str(result).lower()
    if type(result) is Fraction:
        return f"{result.numerator}/{result.denominator}"
    if type(result) is tuple:
        return " ".join(wire(x) for x in result)
    raise AssertionError(type(result))


class Differential(unittest.TestCase):
    def compare(self, op, ticks, *params, independent=None):
        data = " ".join(map(str, ("AE1", op, len(ticks), *params, *ticks))).encode("ascii")
        result = subprocess.run([BINARY], input=data, capture_output=True, timeout=60)
        try:
            expected = reference(op, ticks, params)
        except (ValueError, ZeroDivisionError):
            wanted = (2, b"", b"ERR invalid_request\n")
        else:
            if independent is not None:
                self.assertEqual(expected, independent, (op, params, ticks[:20]))
            wanted = (0, ("OK " + wire(expected) + "\n").encode("ascii"), b"")
        observed = (result.returncode, result.stdout, result.stderr)
        if observed != wanted:
            # Compact reproducible context for maximum-size workloads.
            self.fail(f"seed={SEED} op={op} params={params} n={len(ticks)} "
                      f"prefix={ticks[:20]} suffix={ticks[-20:]} "
                      f"expected={repr(wanted)[:300]} observed={repr(observed)[:300]}")

    def test_exhaustive_small_grid(self):
        for n in range(1, 4):
            for ticks in product((-3, 0, 5), repeat=n):
                xs = [Fraction(x, SCALE) for x in ticks]
                center = statistics.median(xs)
                self.compare("summary", ticks)
                self.compare("mean", ticks, independent=statistics.mean(xs))
                self.compare("median", ticks, independent=center)
                self.compare("mad", ticks, independent=statistics.median(abs(x-center) for x in xs))
                self.compare("iqr", ticks)
                self.compare("quantile", ticks, 1, 3)
                for t in range((n-1)//2+1):
                    ordered = sorted(xs)
                    self.compare("trimmed_mean", ticks, t, independent=statistics.mean(ordered[t:n-t]))
                    self.compare("winsorized_mean", ticks, t,
                                 independent=statistics.mean([min(max(x, ordered[t]), ordered[n-t-1]) for x in xs]))
                for b in range(1, n+1):
                    # Independent boundary formula (balanced consecutive slices).
                    q, r = divmod(n, b)
                    cuts = [i*q+min(i,r) for i in range(b+1)]
                    block = tuple(statistics.mean(xs[a:z]) for a,z in zip(cuts,cuts[1:]))
                    self.compare("block_means", ticks, b, independent=block)
                    self.compare("median_of_means", ticks, b, independent=statistics.median(block))
                for d in range(n):
                    subsets = list(combinations(xs, n-d))
                    medians = [statistics.median(s) for s in subsets]
                    means = [statistics.mean(s) for s in subsets]
                    self.compare("median_retained", ticks, d, independent=(min(medians),max(medians)))
                    self.compare("mean_retained", ticks, d, independent=(min(means),max(means)))
                self.compare("majority_interval", ticks, -3, 0,
                             independent=sum(-3 <= x <= 0 for x in ticks)*2 > n)

    def test_seeded_boundaries_and_order(self):
        rng = random.Random(SEED)
        cases = [
            [-MAX_TICK, -MAX_TICK+1, MAX_TICK-1, MAX_TICK],
            [MAX_TICK, MAX_TICK-1], [-MAX_TICK, -MAX_TICK+1],
            [0,0,9,9,9], [0,9,0,9,9], [0], [1,1,1,1],
        ]
        for n in (2, 4, 5, 6, 11, 32, 99, 257, 1024):
            cases.append([rng.choice((-MAX_TICK, MAX_TICK, rng.randint(-MAX_TICK,MAX_TICK))) for _ in range(n)])
        for xs in cases:
            n = len(xs)
            for op in (*SCALAR, "summary"):
                self.compare(op, xs)
            for p in ((0,1),(1,1),(1,1000000),(999999,1000000),(1,7),(2000000,4000000)):
                self.compare("quantile", xs, *p)
            for op in ("trimmed_mean", "winsorized_mean"):
                self.compare(op, xs, (n-1)//2)
            for op in ("block_means", "median_of_means"):
                for b in sorted({1, min(n,3), n}):
                    self.compare(op, xs, b)
            for op in ("median_retained", "mean_retained"):
                for d in sorted({0,n//2,n-1}):
                    self.compare(op, xs, d)
            self.compare("majority_interval", xs, -1, 1)

    def test_invalid_domain_agreement(self):
        for op in (*SCALAR, "summary"):
            for xs in ([], [MAX_TICK+1], [-MAX_TICK-1]):
                self.compare(op, xs)
        xs = [0, 2, 4, 100]
        for op in ("trimmed_mean","winsorized_mean"):
            for t in (-1,2,2**63-1):
                self.compare(op,xs,t)
        for op in ("block_means","median_of_means"):
            for b in (-1,0,5,2**63-1):
                self.compare(op,xs,b)
        for op in ("median_retained","mean_retained"):
            for d in (-1,4,2**63-1):
                self.compare(op,xs,d)
        for p in ((-1,1),(2,1),(1,0),(1,1000001)):
            self.compare("quantile",xs,*p)
        for lo,hi in ((4,0),(-MAX_TICK-1,0),(0,MAX_TICK+1)):
            self.compare("majority_interval",xs,lo,hi)

    def test_maximum_sizes(self):
        n = 100000
        xs = [MAX_TICK] * n
        for op in SCALAR:
            self.compare(op,xs)
        self.compare("quantile",xs,999999,1000000)
        self.compare("trimmed_mean",xs,49999)
        self.compare("winsorized_mean",xs,49999)
        self.compare("block_means",xs,n)
        self.compare("median_of_means",xs,n-1)
        self.compare("median_retained",xs,n-1)
        self.compare("mean_retained",xs,0)
        self.compare("majority_interval",xs,MAX_TICK,MAX_TICK)
        self.compare("mean",[-MAX_TICK]*n)
        self.compare("mad",[-MAX_TICK, MAX_TICK]*(n//2))
        self.compare("mean",[0]*(n+1))
        self.compare("summary",[0]*(n+1))
        self.compare("summary",[-MAX_TICK,MAX_TICK]*(n//2))


if __name__ == "__main__":
    unittest.main(verbosity=2)
