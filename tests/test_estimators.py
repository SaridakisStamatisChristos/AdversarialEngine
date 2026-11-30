from fractions import Fraction as F
from itertools import product
import statistics
import unittest

from adversarial_engine.estimators import (
    trimmed_mean, winsorized_mean, block_means, median_of_means,
)


class EstimatorTests(unittest.TestCase):
    def test_exact(self):
        xs=(1,2,3,100)
        self.assertEqual(trimmed_mean(xs,1),F(5,2))
        self.assertEqual(winsorized_mean(xs,1),F(5,2))
        self.assertEqual(block_means((1,2,3,4,5),2),(F(2),F(9,2)))
        self.assertEqual(median_of_means((1,2,3,4,5),2),F(13,4))
        self.assertEqual(trimmed_mean((F(1,10),F(2,10),F(9,10)),1),F(1,5))

    def test_exhaustive_small_samples(self):
        for n in range(1,6):
            for xs in product((-2,0,3),repeat=n):
                for trim in range((n+1)//2):
                    ys=list(sorted(xs))
                    for _ in range(trim):
                        ys.pop(0)
                        ys.pop()
                    self.assertEqual(trimmed_mean(xs,trim),F(sum(ys),len(ys)))
                    clamped=[max(min(x,max(ys)),min(ys)) for x in xs]
                    self.assertEqual(winsorized_mean(xs,trim),F(sum(clamped),n))
                    self.assertEqual(trimmed_mean(xs[::-1],trim),trimmed_mean(xs,trim))
                for b in range(1,n+1):
                    q,r=divmod(n,b)
                    lengths=[q+1]*r+[q]*(b-r)
                    ends=[sum(lengths[:i]) for i in range(b+1)]
                    oracle=tuple(F(sum(xs[a:z]),z-a) for a,z in zip(ends,ends[1:]))
                    self.assertEqual(block_means(xs,b),oracle)
                    self.assertEqual(median_of_means(xs,b),statistics.median(oracle))
                    self.assertEqual(sum(m*k for m,k in zip(oracle,lengths)),sum(xs))

    def test_boundaries(self):
        for k in (-1,2,True,1.0):
            for fn in (trimmed_mean,winsorized_mean):
                with self.assertRaises(ValueError):
                    fn((1,2,3),k)
        for k in (0,-1,4,True,1.0):
            with self.assertRaises(ValueError):
                median_of_means((1,2,3),k)
        for fn in (trimmed_mean,winsorized_mean):
            self.assertEqual(fn((7,),0),7)
            with self.assertRaises(ValueError):
                fn((),0)
        self.assertEqual(median_of_means((-10**12,10**12),1),0)
