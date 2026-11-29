import unittest
from dataclasses import replace
from adversarial_engine.core import Document, estimate
from adversarial_engine.fixtures import Collection, Judgment, collections
from adversarial_engine.defensive import benchmark, evaluate_collection, fixture_counts

class DefensiveTests(unittest.TestCase):
    def test_exact_aggregate_contract(self):
        for g in range(4):
            a,b,p=fixture_counts(g)
            self.assertEqual(len(a),9)
            self.assertEqual(sum(a),9*(8+25*g))
            self.assertEqual(a[1:],b[1:])
            self.assertEqual(a[0]+b[0],100)
            self.assertTrue(all(0 <= x <= 100 for x in a+b))
            self.assertEqual(p,(8+25*g)/100)
        for g in (-1,4,True,1.5):
            with self.assertRaises(ValueError):
                fixture_counts(g)

    def test_independent_single_document_oracle(self):
        c=Collection("single","development",(Document(7,("a",)),),
                     (Judgment("q",("a",),((7,3),)),))
        r=evaluate_collection(c)["methods"]
        # Center 83, clean sum 747, first channel 79 becomes 21.
        pooled_clean=748/902
        pooled_fault=690/902
        self.assertAlmostEqual(r["pooled"]["clean"]["macro_calibration_error"],abs(pooled_clean-.83))
        self.assertAlmostEqual(r["pooled"]["fixed_fault"]["macro_calibration_error"],abs(pooled_fault-.83))
        self.assertAlmostEqual(r["pooled"]["macro_estimator_shift"],58/902)
        # 21 is still the lowest value, so the median remains 83.
        self.assertEqual(r["cohort_median"]["macro_estimator_shift"],0)
        self.assertAlmostEqual(r["cohort_median"]["fixed_fault"]["macro_calibration_error"],abs(84/102-.83))

    def test_clean_and_fault_order_preserved_in_fixed_fixture(self):
        # This particular diagnostic is deliberately not a targeted ranking attack.
        for robust in (False,True):
            for condition in (0,1):
                scores=[estimate([100]*9,list(fixture_counts(g)[condition]),robust) for g in range(4)]
                self.assertEqual(scores,sorted(scores))
                self.assertEqual(len(set(scores)),4)

    def test_replay_permutation_and_bounds(self):
        self.assertEqual(benchmark(),benchmark())
        self.assertEqual(len(benchmark()["fixture_sha256"]),64)
        for c in collections():
            a=evaluate_collection(c)
            self.assertEqual(a,evaluate_collection(replace(c,documents=c.documents[::-1])))
            for m in a["methods"].values():
                for cond in ("clean","fixed_fault"):
                    z=m[cond]
                    self.assertTrue(0 <= z["macro_calibration_error"] <= 1)
                    self.assertEqual(z["scored_queries"]+z["excluded_no_relevant"],len(c.judgments))
                    for v in z["ranking_macro"].values():
                        self.assertTrue(v is None or 0 <= v <= 1)
                self.assertTrue(0 <= m["macro_estimator_shift"] <= 1)

    def test_empty_relevance(self):
        c=Collection("none","holdout",(Document(7,("a",)),),(Judgment("q",("b",),()),))
        for m in evaluate_collection(c)["methods"].values():
            for cond in ("clean","fixed_fault"):
                self.assertEqual(m[cond]["scored_queries"],0)
                self.assertEqual(m[cond]["excluded_no_relevant"],1)
                self.assertTrue(all(v is None for v in m[cond]["ranking_macro"].values()))
                self.assertIsNotNone(m[cond]["macro_calibration_error"])

    def test_invalid_cutoff(self):
        for k in (0,-1,True,10001):
            with self.assertRaises(ValueError):
                benchmark(k)
