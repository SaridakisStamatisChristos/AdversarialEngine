"""Independent fixed-grid and algebraic checks, without calling production helpers."""
from fractions import Fraction as F
from itertools import combinations
import random
import unittest

from adversarial_engine.robust import mean, median, median_absolute_deviation, quantile
from adversarial_engine.estimators import trimmed_mean, winsorized_mean, block_means, median_of_means
from adversarial_engine.bounds import median_retained_enclosure, retained_mean_enclosure

GRID = 10**6


def integer_median(values):
    xs = sorted(values)
    n = len(xs)
    return F(xs[(n-1)//2] + xs[n//2], 2)


class Crosscheck(unittest.TestCase):
    def test_fixed_grid_independent_integer_oracle(self):
        rng = random.Random(1601)
        samples = [(1,), (-10**18, 10**18), (1, 2, 3, 10**18),
                   (-1, 0, 1, 2), (10**18-2, 10**18-1, 10**18)]
        samples += [tuple(rng.randrange(-10**18, 10**18+1)
                          for _ in range(rng.randrange(1, 11))) for _ in range(120)]
        for ticks in samples:
            xs = tuple(F(t, GRID) for t in ticks)
            n = len(ticks)
            center = integer_median(ticks)
            self.assertEqual(mean(xs), F(sum(ticks), n*GRID))
            self.assertEqual(median(xs), center/GRID)
            # Twice each deviation is an integer, even at half-tick medians.
            deviations = [abs(2*t - int(2*center)) for t in ticks]
            self.assertEqual(median_absolute_deviation(xs), integer_median(deviations)/(2*GRID))
            ordered = sorted(ticks)
            for k in range(5):
                p = F(k,4)
                j, r = divmod((n-1)*k,4)
                expected = F((4-r)*ordered[j]+r*ordered[min(j+1,n-1)],4*GRID)
                self.assertEqual(quantile(xs,p),expected)
            for trim in range((n+1)//2):
                kept = ordered[trim:n-trim]
                self.assertEqual(trimmed_mean(xs,trim),F(sum(kept),len(kept)*GRID))
                clamped = [max(kept[0],min(kept[-1],t)) for t in ticks]
                self.assertEqual(winsorized_mean(xs,trim),F(sum(clamped),n*GRID))
            for blocks in range(1,n+1):
                q,r = divmod(n,blocks)
                sizes = [q+1]*r+[q]*(blocks-r)
                expected = []
                index = 0
                for size in sizes:
                    expected.append(F(sum(ticks[index:index+size]),size*GRID))
                    index += size
                self.assertEqual(block_means(xs,blocks),tuple(expected))
                self.assertEqual(median_of_means(xs,blocks),integer_median(expected))
            # Enumerate retained positions independently, including duplicate readings.
            for deleted in {0,n//2,n-1}:
                retained = list(combinations(ticks,n-deleted))
                ms = [integer_median(s)/GRID for s in retained]
                av = [F(sum(s),len(s)*GRID) for s in retained]
                self.assertEqual(median_retained_enclosure(xs,deleted),(min(ms),max(ms)))
                self.assertEqual(retained_mean_enclosure(xs,deleted),(min(av),max(av)))

    def test_block_order_is_not_invariant(self):
        # Same multiset; consecutive block means differ. Do not silently sort.
        a = (0,0,9,9,9,9)
        b = (0,9,0,9,9,9)
        self.assertEqual(median_of_means(a,3),9)
        self.assertEqual(median_of_means(b,3),F(9,2))

    def test_reflection_and_degenerate_cases(self):
        xs = (F(-3,10),F(2,10),F(2,10),F(9,10),F(11,10))
        neg = tuple(-x for x in xs)
        for t in range(3):
            self.assertEqual(trimmed_mean(neg,t),-trimmed_mean(xs,t))
            self.assertEqual(winsorized_mean(neg,t),-winsorized_mean(xs,t))
        for d in range(len(xs)):
            for fn in (median_retained_enclosure,retained_mean_enclosure):
                lo,hi = fn(xs,d)
                self.assertEqual(fn(neg,d),(-hi,-lo))
        self.assertEqual(median_of_means(xs,1),mean(xs))
        self.assertEqual(median_of_means(xs,len(xs)),median(xs))
