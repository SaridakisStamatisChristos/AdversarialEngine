import json
import unittest
from fractions import Fraction
from itertools import product
from adversarial_engine.quality import Measurement, compare, diagnostics


class QualityTests(unittest.TestCase):
    def test_exact_tv_and_missingness(self):
        a=Measurement(("a","b"),(3,1),4)
        b=Measurement(("b","a"),(3,1),0)
        r=compare(a,b)
        self.assertEqual(r["observed_comparison"]["total_variation"],
                         {"numerator":"1","denominator":"2","approx":.5})
        self.assertEqual(r["missing_fraction_change"]["approx"],-.5)
        self.assertEqual(r["reference"]["observed"],4)
        self.assertEqual(r["reference"]["total"],8)

    def test_disjoint_and_same(self):
        a=Measurement(("a","b"),(10,0))
        b=Measurement(("a","b"),(0,20))
        r=compare(a,b)["observed_comparison"]
        self.assertEqual(r["total_variation"]["approx"],1)
        self.assertAlmostEqual(r["jensen_shannon_bits"],1)
        self.assertAlmostEqual(r["hellinger"],1)
        r=compare(a,Measurement(("a","b"),(100,0),30))["observed_comparison"]
        self.assertEqual(r["total_variation"]["approx"],0)
        self.assertEqual(r["jensen_shannon_bits"],0)
        self.assertEqual(r["hellinger"],0)

    def test_missing_and_empty(self):
        a=Measurement(("a","b"),(1,2))
        for missing in (0,10):
            b=Measurement(("a","b"),(0,0),missing)
            r=compare(a,b)
            self.assertIsNone(r["observed_comparison"])
            self.assertIsNone(r["current"]["observed_entropy_bits"])
            self.assertEqual(r["current"]["missing_fraction"],1 if missing else None)
            self.assertEqual(r["missing_fraction_change"]["approx"] if missing else r["missing_fraction_change"],
                             1 if missing else None)

    def test_exact_grid_and_symmetry(self):
        names=("a","b")
        for a,b,c,d in product(range(4),repeat=4):
            if not (a+b and c+d):
                continue
            x,y=Measurement(names,(a,b)),Measurement(names,(c,d))
            r=compare(x,y)["observed_comparison"]
            t=r["total_variation"]
            self.assertEqual(Fraction(int(t["numerator"]),int(t["denominator"])),
                             abs(Fraction(a,a+b)-Fraction(c,c+d)))
            self.assertEqual(r,compare(y,x)["observed_comparison"])

    def test_validation(self):
        for args in (((),()),(("a",),(1,2)),(("a","a"),(1,2)),
                     (("",),(1,)),(("a",),(-1,)),(("a",),(True,)),
                     (("a",),(1.0,)),(("a",),(10**12,),1),
                     (("a",),(0,),-1),(["a"],(1,)),(("a",),[1])):
            with self.assertRaises(ValueError):
                Measurement(*args)
        with self.assertRaises(ValueError):
            compare(Measurement(("a",),(1,)),Measurement(("b",),(1,)))
        with self.assertRaises(ValueError):
            Measurement(("a",),(1,)).aligned(("a","a"))

    def test_large_counts(self):
        a=Measurement(("a","b"),(500000000000,500000000000))
        b=Measurement(("a","b"),(500000000001,499999999999))
        self.assertEqual(compare(a,b)["observed_comparison"]["total_variation"]["denominator"],
                         "1000000000000")

    def test_json_and_replay(self):
        r=diagnostics()
        self.assertEqual(r,diagnostics())
        json.dumps(r,allow_nan=False)
        self.assertEqual(len(r["cases"]),5)
