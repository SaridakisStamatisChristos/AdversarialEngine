from fractions import Fraction as F
from itertools import combinations, product
import statistics
import unittest
from adversarial_engine.bounds import (
    median_retained_enclosure, retained_mean_enclosure, majority_interval,
)


class BoundsTests(unittest.TestCase):
    def test_exact_extrema(self):
        for n in range(1,7):
            for xs in product((-2,0,3),repeat=n):
                for deleted in range(n):
                    subsets=list(combinations(xs,n-deleted))
                    medians=[statistics.median(tuple(map(F,s))) for s in subsets]
                    means=[F(sum(s),len(s)) for s in subsets]
                    self.assertEqual(median_retained_enclosure(xs,deleted),
                                     (min(medians),max(medians)))
                    self.assertEqual(retained_mean_enclosure(xs,deleted),
                                     (min(means),max(means)))

    def test_majority_premise(self):
        for n in range(1,7):
            for xs in product((-2,0,1,3),repeat=n):
                for lo,hi in ((0,1),(-2,0),(1,3),(0,0)):
                    expected=sum(lo<=x<=hi for x in xs)>n/2
                    self.assertEqual(majority_interval(xs,lo,hi),expected)
                    if expected:
                        self.assertTrue(lo<=statistics.median(xs)<=hi)
        self.assertFalse(majority_interval((0,10),0,0))

    def test_invalid(self):
        for fn in (median_retained_enclosure,retained_mean_enclosure):
            for k in (-1,3,True,1.0):
                with self.assertRaises(ValueError):
                    fn((1,2,3),k)
            with self.assertRaises(ValueError):
                fn((),0)
        with self.assertRaises(ValueError):
            majority_interval((1,2),2,1)
