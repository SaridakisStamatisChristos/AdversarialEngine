import math
import unittest
from dataclasses import replace
from adversarial_engine.benchmark import TFIDF, benchmark, evaluate_collection, metrics, validate
from adversarial_engine.core import Document
from adversarial_engine.fixtures import Collection, Judgment, collections

class BenchmarkTests(unittest.TestCase):
    def test_exact_metrics(self):
        r=metrics((20,10,30),{10:3,30:1},2)
        self.assertAlmostEqual(r["ndcg_at_k"],(7/math.log2(3))/(7+1/math.log2(3)))
        self.assertEqual(r["recall_at_k"],0.5)
        self.assertEqual(r["mrr_at_k"],0.5)
        self.assertEqual(metrics((1,2),{},1),dict(ndcg_at_k=None,recall_at_k=None,mrr_at_k=None))

    def test_cosine_analytic(self):
        m=TFIDF((Document(1,("a","b")),Document(2,("a","b"))))
        self.assertAlmostEqual(m.scores(("a",))[0],1/math.sqrt(2))
        self.assertAlmostEqual(m.scores(("a","b"))[0],1)
        self.assertEqual(m.scores(("z",)),(0,0))

    def test_fixture_integrity(self):
        cs=collections()
        self.assertEqual([c.split for c in cs],["development","holdout","holdout"])
        self.assertEqual(sum(len(c.documents) for c in cs),27)
        self.assertEqual(sum(len(c.judgments) for c in cs),10)
        for c in cs:
            validate(c)

    def test_replay_and_order_independence(self):
        self.assertEqual(benchmark(),benchmark())
        self.assertEqual(len(benchmark()["fixture_sha256"]),64)
        for c in collections():
            a=evaluate_collection(c)
            self.assertEqual(a,evaluate_collection(replace(c,documents=c.documents[::-1])))
            for m in a["methods"].values():
                self.assertEqual(m["scored_queries"]+m["excluded_no_relevant"],len(c.judgments))
                for row in m["queries"]:
                    self.assertEqual(set(row["ranking"]),{d.id for d in c.documents})
                    for v in row["metrics"].values():
                        self.assertTrue(v is None or 0 <= v <= 1)

    def test_no_relevant_excluded(self):
        r=evaluate_collection(collections()[1])
        for method in r["methods"].values():
            self.assertEqual(method["excluded_no_relevant"],1)
            self.assertEqual(method["scored_queries"],3)
            self.assertEqual(method["queries"][-1]["metrics"]["ndcg_at_k"],None)

    def test_invalid_fixtures(self):
        c=collections()[0]
        for bad in (replace(c,split="unknown"),replace(c,documents=()),
                    replace(c,documents=c.documents+(c.documents[0],)),
                    replace(c,judgments=(Judgment("x",("a",),((999,3),)),)),
                    replace(c,judgments=(Judgment("x",("a",),((10,1),(10,2))),)),
                    replace(c,judgments=(Judgment("x",("a",),((10,4),)),))):
            with self.assertRaises(ValueError):
                validate(bad)
        for k in (0,-1,True,10001):
            with self.assertRaises(ValueError):
                benchmark(k)
        with self.assertRaises(ValueError):
            metrics((1,1),{1:3})
        with self.assertRaises(ValueError):
            metrics((1,),{2:3})

    def test_all_unjudged(self):
        c=Collection("none","holdout",(Document(7,("a",)),),(Judgment("q",("b",),()),))
        for m in evaluate_collection(c)["methods"].values():
            self.assertEqual(m["scored_queries"],0)
            self.assertTrue(all(v is None for v in m["macro"].values()))
