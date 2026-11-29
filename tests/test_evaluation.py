import unittest
import math
from adversarial_engine.evaluation import evaluate, summarize, bootstrap_mean

class EvaluationTests(unittest.TestCase):
    def test_summary_oracle(self):
        r=summarize([-1.,0.,1.])
        self.assertEqual(r,{"mean":0.,"sample_sd":1.,"minimum":-1.,"maximum":1.,"n":3})
        self.assertEqual(bootstrap_mean([0.25]*5,0),(0.25,0.25))

    def test_bootstrap_bounds_and_replay(self):
        values=[-1.,0.,1.]
        a=bootstrap_mean(values,123)
        self.assertEqual(a,bootstrap_mean(values,123))
        self.assertTrue(-1 <= a[0] <= a[1] <= 1)

    def test_paired_oracle(self):
        r=evaluate(500,5,9)
        self.assertEqual(r,evaluate(500,5,9))
        self.assertEqual(len(set(r["replicate_seeds"])),5)
        self.assertEqual(r["total_observations"],2500)
        for method in ("pooled","cohort_median"):
            for metric in ("ndcg_at_5","top1_accuracy"):
                rows=r["replicate_results"]
                expected=sum(x["clean"][method][metric]-x["contaminated"][method][metric] for x in rows)/5
                self.assertAlmostEqual(expected,r["summary"][method][metric]["paired_loss"]["mean"])
        for metric in ("ndcg_at_5","top1_accuracy"):
            p=r["summary"]["pooled"][metric]["paired_loss"]["mean"]
            m=r["summary"]["cohort_median"][metric]["paired_loss"]["mean"]
            self.assertAlmostEqual(p-m,r["comparison"][metric]["loss_reduction"]["mean"])

    def test_invalid(self):
        for args in [(0,2,1),(100,1,1),(100,201,1),(5000001,2,1),(100,2,-1),(True,2,1)]:
            with self.assertRaises(ValueError):
                evaluate(*args)
        for v in ([],[0.],[float("nan"),0.],[2.,0.]):
            with self.assertRaises(ValueError):
                summarize(v)
        with self.assertRaises(ValueError):
            bootstrap_mean([0.,1.],1,99)
