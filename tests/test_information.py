import math
import unittest
from decimal import Decimal, localcontext
from itertools import product

from adversarial_engine.information import (
    probability, entropy, kl_divergence, js_divergence,
    hellinger_distance, total_variation, diagnostics,
)


class InformationTests(unittest.TestCase):
    def test_exact_cases(self):
        self.assertEqual(entropy((1, 0)), 0)
        self.assertEqual(entropy((.25,) * 4), 2)
        for f in (kl_divergence, js_divergence, hellinger_distance, total_variation):
            self.assertEqual(f((.25, .75), (.25, .75)), 0)
        self.assertTrue(math.isinf(kl_divergence((1, 0), (0, 1))))
        for f in (js_divergence, hellinger_distance, total_variation):
            self.assertAlmostEqual(f((1, 0), (0, 1)), 1)
        self.assertAlmostEqual(kl_divergence((.5,.5),(.75,.25)), .5*math.log2(4/3))
        self.assertAlmostEqual(kl_divergence((1,0),(.5,.5)), 1)

    def test_decimal_oracle_near_equal(self):
        with localcontext() as ctx:
            ctx.prec = 70
            for delta in (2**-10, 2**-20, 2**-40, 2**-52):
                p, q = (.5+delta,.5-delta), (.5,.5)
                exact = sum(Decimal(x)*(Decimal(x)/Decimal(y)).ln()
                            for x,y in zip(p,q))/Decimal(2).ln()
                self.assertGreater(kl_divergence(p,q),0)
                self.assertAlmostEqual(kl_divergence(p,q)/float(exact),1,places=12)

    def test_subnormal_support(self):
        tiny = math.ulp(0.0)
        p, q = (1.0,0.0), (1.0,tiny)
        self.assertTrue(math.isfinite(kl_divergence(p,q)))
        self.assertTrue(math.isinf(kl_divergence(q,p)))
        self.assertTrue(math.isfinite(js_divergence(p,q)))
        self.assertTrue(math.isfinite(kl_divergence((1,0),(tiny,1))))

    def test_small_grid_identities(self):
        vectors = [(i/8,j/8,(8-i-j)/8) for i in range(9) for j in range(9-i)]
        for p,q in product(vectors,repeat=2):
            tv=total_variation(p,q)
            h=hellinger_distance(p,q)
            js=js_divergence(p,q)
            self.assertTrue(0 <= tv <= 1 and 0 <= h <= 1 and 0 <= js <= 1)
            self.assertAlmostEqual(js,js_divergence(q,p),places=14)
            self.assertAlmostEqual(h,hellinger_distance(q,p),places=14)
            self.assertLessEqual(h*h,tv+1e-14)
            self.assertLessEqual(tv,math.sqrt(2)*h+1e-14)
            m=tuple((a+b)/2 for a,b in zip(p,q))
            self.assertAlmostEqual(js,entropy(m)-(entropy(p)+entropy(q))/2,places=13)
            d=kl_divergence(p,q)
            self.assertGreaterEqual(d,0)
            if math.isfinite(d):
                direct=math.fsum(a*math.log2(a/b) for a,b in zip(p,q) if a)
                self.assertAlmostEqual(d,direct,places=12)

    def test_invalid_distributions(self):
        for v in ((),(0,0),(1.1,-.1),(float("nan"),),(float("inf"),),
                  (True,),("1",),(10**1000,),(.5,.4),[0]*100001):
            with self.assertRaises(ValueError):
                probability(v)
        with self.assertRaises(ValueError):
            kl_divergence((1,),(1,0))
        self.assertAlmostEqual(math.fsum(probability((.5,.5000000000001))),1)

    def test_report_infinite_encoding(self):
        r=diagnostics()
        self.assertIsNone(r["cases"][1]["kl_bits"])
        self.assertTrue(r["cases"][1]["kl_infinite"])
        self.assertEqual(r,diagnostics())
