from fractions import Fraction
from itertools import product, combinations
import math
import unittest

from adversarial_engine.inference import (
    binomial_half_test, paired_sign_test, fisher_exact, wilson_interval,
    hoeffding_interval, holm_adjust, diagnostics,
)


class InferenceTests(unittest.TestCase):
    def test_binomial_exhaustive_independent_oracle(self):
        for n in range(9):
            counts=[sum(bits) for bits in product((0,1),repeat=n)]
            for k in range(n+1):
                lo=Fraction(sum(x<=k for x in counts),len(counts))
                hi=Fraction(sum(x>=k for x in counts),len(counts))
                self.assertEqual(binomial_half_test(k,n,"less"),lo)
                self.assertEqual(binomial_half_test(k,n,"greater"),hi)
                self.assertEqual(binomial_half_test(k,n),min(1,2*min(lo,hi)))
        self.assertEqual(binomial_half_test(0,2048),Fraction(1,2**2047))

    def test_sign(self):
        self.assertEqual(paired_sign_test(0,0),1)
        self.assertEqual(paired_sign_test(8,2),Fraction(7,64))
        self.assertEqual(paired_sign_test(2,8),Fraction(7,64))

    def test_fisher_enumeration(self):
        # Enumerate equally likely subsets rather than combinatorial weights.
        for n in range(9):
            for row in range(n+1):
                for col in range(n+1):
                    counts={}
                    for subset in combinations(range(n),row):
                        x=sum(i<col for i in subset)
                        counts[x]=counts.get(x,0)+1
                    for a,w in counts.items():
                        b,c,d=row-a,col-a,n-row-col+a
                        expected=Fraction(sum(v for v in counts.values() if v<=w),sum(counts.values()))
                        self.assertEqual(fisher_exact(a,b,c,d),expected)
                        self.assertEqual(fisher_exact(c,d,a,b),expected)
                        self.assertEqual(fisher_exact(a,c,b,d),expected)
        self.assertAlmostEqual(float(fisher_exact(1,9,11,3)),.0027594561852200836)
        self.assertEqual(fisher_exact(0,0,0,0),1)

    def test_wilson_analytic_and_symmetry(self):
        lo,hi=wilson_interval(5,10)
        self.assertAlmostEqual(lo,.236593090512564)
        self.assertAlmostEqual(hi,.763406909487436)
        self.assertEqual(wilson_interval(0,0),(0,1))
        for n in (1,10,100,10**12):
            for k in (0,1,n//2,n):
                a,b=wilson_interval(k,n)
                c,d=wilson_interval(n-k,n)
                self.assertTrue(0<=a<=k/n<=b<=1)
                self.assertAlmostEqual(a,1-d,places=14)
                self.assertAlmostEqual(b,1-c,places=14)

    def test_hoeffding(self):
        a,b=hoeffding_interval(.5,100)
        self.assertAlmostEqual(b-.5,math.sqrt(math.log(40)/200))
        self.assertAlmostEqual(.5-a,b-.5)
        self.assertEqual(hoeffding_interval(.5,1),(0,1))
        self.assertLess(hoeffding_interval(.5,1000)[1],b)

    def test_holm_exact_and_ties(self):
        f=Fraction
        self.assertEqual(holm_adjust((f(1,100),f(4,100),f(3,100))),
                         (f(3,100),f(6,100),f(6,100)))
        self.assertEqual(holm_adjust((f(1,10),f(1,10),f(1,20))),
                         (f(1,5),f(1,5),f(3,20)))
        self.assertEqual(holm_adjust(()),())
        self.assertEqual(holm_adjust((0,1)),(0,1))

    def test_validation(self):
        for a in ((-1,2),(3,2),(0,2049),(True,1),(1,1.0)):
            with self.assertRaises(ValueError):
                binomial_half_test(*a)
        with self.assertRaises(ValueError):
            binomial_half_test(1,2,"invalid")
        for a in ((-1,0,0,0),(513,0,0,0),(True,0,0,0)):
            with self.assertRaises(ValueError):
                fisher_exact(*a)
        for level in (0,1,True,float("nan"),float("inf"),1e-300,math.nextafter(1.,0.)):
            with self.assertRaises(ValueError):
                wilson_interval(1,2,level)
        for a in ((-1,2),(float("nan"),2),(.5,0),(.5,True)):
            with self.assertRaises(ValueError):
                hoeffding_interval(*a)
        for p in (True,float("nan"),float("inf"),-1,2,"0"):
            with self.assertRaises(ValueError):
                holm_adjust((p,))
        self.assertEqual(diagnostics(),diagnostics())
