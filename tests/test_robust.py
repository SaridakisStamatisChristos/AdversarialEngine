from fractions import Fraction
from itertools import product, permutations
import json
import statistics
import unittest

from adversarial_engine.robust import (
    mean, median, median_absolute_deviation, quantile, interquartile_range,
    summarize, diagnostics,
)


class RobustTests(unittest.TestCase):
    def test_exact_examples(self):
        xs=(1,2,3,4)
        self.assertEqual(mean(xs),Fraction(5,2))
        self.assertEqual(median(xs),Fraction(5,2))
        self.assertEqual(median_absolute_deviation(xs),1)
        self.assertEqual(quantile(xs,Fraction(1,4)),Fraction(7,4))
        self.assertEqual(interquartile_range(xs),Fraction(3,2))
        self.assertEqual(mean((Fraction(1,10),Fraction(2,10))),Fraction(3,20))

    def test_exhaustive_independent_oracle(self):
        for n in range(1,6):
            for xs in product(range(-2,3),repeat=n):
                center=statistics.median(xs)
                self.assertEqual(mean(xs),Fraction(sum(xs),n))
                self.assertEqual(median(xs),center)
                self.assertEqual(median_absolute_deviation(xs),
                                 statistics.median(abs(x-center) for x in xs))
                self.assertEqual(quantile(xs,Fraction(0)),min(xs))
                self.assertEqual(quantile(xs,Fraction(1)),max(xs))
                self.assertEqual(quantile(xs,Fraction(1,2)),median(xs))
                if n>1:
                    q=statistics.quantiles(xs,n=4,method="inclusive")
                    self.assertEqual(interquartile_range(xs),q[2]-q[0])

    def test_permutation_and_translation(self):
        xs=(-4,1,2,9)
        expected=summarize(xs)
        for perm in permutations(xs):
            self.assertEqual(summarize(perm),expected)
        ys=tuple(x+100 for x in xs)
        self.assertEqual(mean(ys),mean(xs)+100)
        self.assertEqual(median(ys),median(xs)+100)
        self.assertEqual(median_absolute_deviation(ys),median_absolute_deviation(xs))
        self.assertEqual(interquartile_range(ys),interquartile_range(xs))

    def test_singleton_and_large_values(self):
        self.assertEqual(median_absolute_deviation((9,)),0)
        self.assertEqual(interquartile_range((9,)),0)
        self.assertEqual(mean((-10**12,10**12)),0)
        self.assertEqual(median_absolute_deviation((-10**12,10**12)),10**12)
        self.assertEqual(mean((1,)*100000),1)

    def test_validation(self):
        for xs in ((),[True],[1.0],[float("nan")],[10**12+1],
                   [Fraction(1,3)],[Fraction(1,10**7)],[0]*100001,
                   "123",None):
            with self.assertRaises(ValueError):
                summarize(xs)
        for p in (0.5,Fraction(-1,2),Fraction(3,2),Fraction(1,10**7)):
            with self.assertRaises(ValueError):
                quantile((1,2),p)

    def test_report(self):
        r=diagnostics()
        self.assertEqual(r,diagnostics())
        json.dumps(r,allow_nan=False)
        self.assertEqual(len(r["cases"]),4)
