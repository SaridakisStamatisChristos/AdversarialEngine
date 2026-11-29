"""Pure reference algorithms; no I/O or external service integration."""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
import math
from statistics import median
import random

MAX_SESSIONS = 10_000_000
COHORTS = 9
SCHEMA_VERSION = 1

@dataclass(frozen=True)
class Document:
    id: int
    tokens: tuple[str, ...]

@dataclass(frozen=True)
class Query:
    tokens: tuple[str, ...]
    relevance: tuple[int, ...]

def corpus() -> tuple[tuple[Document, ...], tuple[Query, ...]]:
    """Fixed fictional corpus with controlled lexical distractors."""
    topics = ("amber", "birch", "cobalt", "dune", "elm", "flint")
    docs = tuple(
        Document(i * 4 + j, tokens)
        for i, t in enumerate(topics)
        for j, tokens in enumerate((
            (t, "guide", "reference", "detail"),
            (t, "guide", "overview"),
            (t, t, t, "guide", "noise"),
            (t, "archive"),
        ))
    )
    queries = tuple(
        Query((t, "guide"), tuple((3, 2, 0, 1)[d.id % 4]
                                  if d.id // 4 == i else 0 for d in docs))
        for i, t in enumerate(topics)
    )
    return docs, queries

class BM25:
    def __init__(self, documents: tuple[Document, ...], k1: float = 1.2,
                 b: float = 0.75) -> None:
        if not documents or any(not d.tokens for d in documents):
            raise ValueError("nonempty documents required")
        if len({d.id for d in documents}) != len(documents):
            raise ValueError("duplicate document ids")
        if not math.isfinite(k1) or k1 <= 0 or not math.isfinite(b) or not 0 <= b <= 1:
            raise ValueError("invalid BM25 parameters")
        self.docs = documents
        self.k1, self.b = k1, b
        self.counts = tuple(Counter(d.tokens) for d in documents)
        self.avg = sum(len(d.tokens) for d in documents) / len(documents)
        self.df = Counter(t for counts in self.counts for t in counts)

    def scores(self, tokens: tuple[str, ...]) -> tuple[float, ...]:
        result = []
        for doc, counts in zip(self.docs, self.counts):
            norm = self.k1 * (1 - self.b + self.b * len(doc.tokens) / self.avg)
            score = 0.0
            for t in sorted(set(tokens)):
                tf = counts[t]
                if tf:
                    df = self.df[t]
                    idf = math.log1p((len(self.docs) - df + 0.5) / (df + 0.5))
                    score += idf * tf * (self.k1 + 1) / (tf + norm)
            result.append(score)
        return tuple(result)

def rank(scores: tuple[float, ...]) -> tuple[int, ...]:
    if any(not math.isfinite(s) for s in scores):
        raise ValueError("nonfinite score")
    return tuple(sorted(range(len(scores)), key=lambda i: (-scores[i], i)))

def ndcg(order: tuple[int, ...], relevance: tuple[int, ...], k: int = 5) -> float:
    if type(k) is not int or k < 1:
        raise ValueError("k must be a positive integer")
    if len(order) != len(relevance) or set(order) != set(range(len(relevance))):
        raise ValueError("ranking must be a permutation")
    if any(type(r) is not int or not 0 <= r <= 30 for r in relevance):
        raise ValueError("relevance must be an integer in [0,30]")
    def dcg(values):
        return math.fsum((2**r - 1) / math.log2(i + 2)
                         for i, r in enumerate(values[:k]))
    ideal = dcg(sorted(relevance, reverse=True))
    return dcg([relevance[i] for i in order]) / ideal if ideal else 0.0

def tv_distance(p: tuple[float, ...], q: tuple[float, ...]) -> float:
    if not p or len(p) != len(q):
        raise ValueError("matching nonempty distributions required")
    for v in (p, q):
        if any(not math.isfinite(x) or not 0 <= x <= 1 for x in v):
            raise ValueError("invalid probability")
        if not math.isclose(math.fsum(v), 1.0, rel_tol=0, abs_tol=1e-12):
            raise ValueError("distribution must sum to one")
    return min(1.0, math.fsum(abs(a-b) for a,b in zip(p,q)) / 2)

def bayes_accuracy(p: tuple[float, ...], q: tuple[float, ...]) -> float:
    """Optimal binary classification accuracy for equal priors."""
    return (1 + tv_distance(p, q)) / 2

def wilson(success: int, total: int) -> tuple[float, float] | None:
    if type(success) is not int or type(total) is not int or not 0 <= success <= total:
        raise ValueError("invalid binomial counts")
    if not total:
        return None
    z = 1.959963984540054
    p = success / total
    den = 1 + z*z/total
    center = (p + z*z/(2*total))/den
    half = z*math.sqrt(p*(1-p)/total + z*z/(4*total*total))/den
    return max(0.0, center-half), min(1.0, center+half)

def estimate(counts: list[int], positives: list[int], robust: bool) -> float:
    """Beta(1,1) smoothing; omit unobserved cohorts from cohort median."""
    if len(counts) != len(positives) or not counts:
        raise ValueError("invalid cohort shape")
    if any(type(n) is not int or type(p) is not int or not 0 <= p <= n
           for n,p in zip(counts,positives)):
        raise ValueError("invalid cohort counts")
    if robust:
        values = [(p+1)/(n+2) for n,p in zip(counts,positives) if n]
        return median(values) if values else 0.5
    return (sum(positives)+1)/(sum(counts)+2)

def run(sessions: int = 10_000, seed: int = 42) -> dict:
    if type(sessions) is not int or not 1 <= sessions <= MAX_SESSIONS:
        raise ValueError("sessions outside supported range")
    if type(seed) is not int or not 0 <= seed < 2**64:
        raise ValueError("seed outside uint64 range")
    docs, queries = corpus()
    nq, nd = len(queries), len(docs)
    def zeros():
        return [[[0]*COHORTS for _ in docs] for _ in queries]
    exposures, clean, fault = zeros(), zeros(), zeros()
    rng = random.Random(seed)
    # Fixed independent uniform exposure; no optimized/adaptive contamination.
    for _ in range(sessions):
        q, d, c = rng.randrange(nq), rng.randrange(nd), rng.randrange(COHORTS)
        observed = int(rng.random() < (0.08 + 0.25*queries[q].relevance[d]))
        exposures[q][d][c] += 1
        clean[q][d][c] += observed
        fault[q][d][c] += 1-observed if c == 0 else observed
    lexical = BM25(docs)
    def evaluate(rows):
        orders = [rank(tuple(scores)) for scores in rows]
        return {
            "ndcg_at_5": math.fsum(ndcg(o,q.relevance) for o,q in zip(orders,queries))/nq,
            "top1_accuracy": sum(q.relevance[o[0]] == max(q.relevance)
                                 for o,q in zip(orders,queries))/nq,
        }
    def methods(values):
        return {name: evaluate(
            [[estimate(exposures[q][d], values[q][d], robust) for d in range(nd)]
             for q in range(nq)])
                for name, robust in (("pooled",False),("cohort_median",True))}
    def totals(values):
        return [sum(values[q][d][c] for q in range(nq) for d in range(nd))
                for c in range(COHORTS)]
    ns, cs, fs = totals(exposures), totals(clean), totals(fault)
    return {
        "schema_version": SCHEMA_VERSION, "sessions": sessions, "seed": seed,
        "queries": nq, "documents": nd, "cohorts": COHORTS,
        "lexical_baseline": evaluate([lexical.scores(q.tokens) for q in queries]),
        "clean": methods(clean), "contaminated": methods(fault),
        "aggregate_health": {
            "exposures": sum(ns), "faulted_exposures": ns[0],
            "clean_positive_rate": sum(cs)/sessions,
            "contaminated_positive_rate": sum(fs)/sessions,
            "clean_rate_wilson_95": wilson(sum(cs), sessions),
            "contaminated_rate_wilson_95": wilson(sum(fs), sessions),
        },
        "theoretical_example": {"tv": tv_distance((0.6,0.4),(0.4,0.6)),
                                "optimal_equal_prior_accuracy": bayes_accuracy((0.6,0.4),(0.4,0.6))},
    }
