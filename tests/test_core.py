import math
import unittest
from adversarial_engine.core import (BM25, Document, bayes_accuracy, corpus,
                                     estimate, ndcg, rank, run, tv_distance, wilson)

class CoreTests(unittest.TestCase):
    def test_corpus(self):
        docs, qs = corpus()
        self.assertEqual(len(docs),24)
        self.assertEqual(len(qs),6)
        for q in qs:
            self.assertEqual(sorted(q.relevance)[-4:], [0,1,2,3])

    def test_bm25_single_term_oracle(self):
        m = BM25((Document(0,("a",)), Document(1,("b",))))
        self.assertAlmostEqual(m.scores(("a",))[0],math.log(2))
        self.assertEqual(m.scores(("a",))[1],0)
        self.assertEqual(m.scores(("missing",)),(0,0))
        self.assertEqual(m.scores(("a","a")),m.scores(("a",)))

    def test_bm25_validation(self):
        for docs in ((),(Document(0,()),),(Document(0,("a",)),Document(0,("b",)))):
            with self.assertRaises(ValueError):
                BM25(docs)
        with self.assertRaises(ValueError):
            BM25((Document(0,("a",)),), k1=float("nan"))

    def test_rank_and_metric(self):
        self.assertEqual(rank((1,2,2)),(1,2,0))
        self.assertEqual(ndcg((0,1),(3,0)),1)
        self.assertAlmostEqual(ndcg((1,0),(3,0)),1/math.log2(3))
        self.assertEqual(ndcg((0,1),(0,0)),0)
        for order,rel,k in [((0,0),(1,0),2),((0,),(-1,),1),((0,),(1,),0)]:
            with self.assertRaises(ValueError):
                ndcg(order,rel,k)
        with self.assertRaises(ValueError):
            rank((float("inf"),))

    def test_tv(self):
        self.assertEqual(tv_distance((1,0),(1,0)),0)
        self.assertEqual(tv_distance((1,0),(0,1)),1)
        self.assertEqual(bayes_accuracy((1,0),(1,0)),0.5)
        self.assertAlmostEqual(bayes_accuracy((0.6,0.4),(0.4,0.6)),0.6)
        for p,q in [((),()),((1,),(.9,)),((float("nan"),),(1,)),((1,), (1,0))]:
            with self.assertRaises(ValueError):
                tv_distance(p,q)

    def test_wilson(self):
        self.assertIsNone(wilson(0,0))
        self.assertAlmostEqual(wilson(5,10)[0],0.236593,places=5)
        self.assertAlmostEqual(wilson(5,10)[1],0.763407,places=5)
        self.assertAlmostEqual(wilson(0,10)[0],0)
        self.assertAlmostEqual(wilson(10,10)[1],1)
        with self.assertRaises(ValueError):
            wilson(11,10)

    def test_estimation(self):
        self.assertEqual(estimate([0],[0],True),0.5)
        self.assertEqual(estimate([0],[0],False),0.5)
        self.assertAlmostEqual(estimate([2,2,100],[2,2,0],True),0.75)
        self.assertAlmostEqual(estimate([2,2,100],[2,2,0],False),5/106)
        self.assertEqual(estimate([0,2],[0,2],True),0.75)
        with self.assertRaises(ValueError):
            estimate([1],[2],True)

    def test_run_invariants(self):
        for sessions in (1,100,10000):
            r=run(sessions,17)
            self.assertEqual(r,run(sessions,17))
            self.assertEqual(r["aggregate_health"]["exposures"],sessions)
            self.assertLessEqual(r["aggregate_health"]["faulted_exposures"],sessions)
            for condition in ("clean","contaminated"):
                for m in r[condition].values():
                    self.assertTrue(all(0 <= v <= 1 for v in m.values()))
        self.assertNotEqual(run(100,17),run(100,18))

    def test_boundaries(self):
        for n,s in [(0,1),(-1,1),(10_000_001,1),(True,1),(1,-1),(1,2**64),(1,True)]:
            with self.assertRaises(ValueError):
                run(n,s)

if __name__ == "__main__":
    unittest.main()
