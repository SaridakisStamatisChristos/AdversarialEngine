from fractions import Fraction
from itertools import product
import json
import math
import unittest

from adversarial_engine.calibration import Confusion, ForecastGroup, summarize, diagnostics


class CalibrationTests(unittest.TestCase):
    def test_confusion_exact_grid(self):
        for tp,fp,tn,fn in product(range(3),repeat=4):
            r=Confusion(tp,fp,tn,fn).report()
            expected={"accuracy":(tp+tn,tp+fp+tn+fn),"sensitivity":(tp,tp+fn),
                      "specificity":(tn,tn+fp),"false_positive_rate":(fp,fp+tn),
                      "precision":(tp,tp+fp),"false_negative_rate":(fn,fn+tp)}
            for name,(a,b) in expected.items():
                m=r[name]
                self.assertEqual(m["denominator"],b)
                if not b:
                    self.assertIsNone(m["rate"])
                    self.assertIsNone(m["wilson_95"])
                    continue
                q=m["rate"]
                self.assertEqual(Fraction(int(q["numerator"]),int(q["denominator"])),Fraction(a,b))
                self.assertTrue(0 <= m["wilson_95"][0] <= a/b <= m["wilson_95"][1] <= 1)

    def test_scoring_independent_expansion(self):
        f=Fraction
        groups=(ForecastGroup(f(1,4),2,1),ForecastGroup(f(3,4),1,3))
        r=summarize(groups)
        rows=[(g.probability,y) for g in groups for y in [1]*g.positives+[0]*g.negatives]
        self.assertAlmostEqual(r["brier_score"],float(sum((p-y)**2 for p,y in rows)/len(rows)))
        self.assertAlmostEqual(r["log_loss_nats"],-sum(math.log(float(p if y else 1-p)) for p,y in rows)/len(rows))
        self.assertAlmostEqual(r["grouped_absolute_calibration_error"],float((abs(3*f(1,4)-2)+abs(4*f(3,4)-1))/7))

    def test_exact_calibration_and_merging(self):
        f=Fraction
        a=ForecastGroup(f(1,2),1,0)
        b=ForecastGroup(f(1,2),0,1)
        r=summarize((a,b))
        self.assertEqual(r,summarize((ForecastGroup(f(1,2),1,1),)))
        self.assertEqual(r,summarize((b,a)))
        self.assertEqual(r["grouped_absolute_calibration_error"],0)
        self.assertEqual(r["brier_score"],.25)
        self.assertEqual(len(r["levels"]),1)

    def test_endpoints(self):
        f=Fraction
        perfect=summarize((ForecastGroup(f(0),0,5),ForecastGroup(f(1),5,0)))
        self.assertEqual(perfect["brier_score"],0)
        self.assertEqual(perfect["log_loss_nats"],0)
        wrong=summarize((ForecastGroup(f(0),5,0),ForecastGroup(f(1),0,5)))
        self.assertEqual(wrong["brier_score"],1)
        self.assertEqual(wrong["grouped_absolute_calibration_error"],1)
        self.assertIsNone(wrong["log_loss_nats"])
        self.assertTrue(wrong["log_loss_infinite"])

    def test_empty(self):
        r=summarize(())
        self.assertEqual(r,summarize((ForecastGroup(Fraction(1,3),0,0),)))
        self.assertEqual(r["total"],0)
        self.assertIsNone(r["brier_score"])
        self.assertIsNone(r["log_loss_nats"])
        self.assertFalse(r["log_loss_infinite"])

    def test_bounds_and_types(self):
        for args in ((True,0,0,0),(-1,0,0,0),(10**12,1,0,0),(1.0,0,0,0)):
            with self.assertRaises(ValueError):
                Confusion(*args)
        for args in ((.5,1,1),(Fraction(-1),1,1),(Fraction(1,10**12+1),1,1),
                     (Fraction(1,2),True,0),(Fraction(1,2),10**12,1)):
            with self.assertRaises(ValueError):
                ForecastGroup(*args)
        with self.assertRaises(ValueError):
            summarize((ForecastGroup(Fraction(1,2),10**12,0),ForecastGroup(Fraction(1,2),1,0)))
        with self.assertRaises(ValueError):
            summarize((None,))
        with self.assertRaises(ValueError):
            summarize([])
        r=diagnostics()
        self.assertEqual(r,diagnostics())
        json.dumps(r,allow_nan=False)
