"""Deterministic lexical benchmark against frozen fictional judgments."""
from __future__ import annotations

from collections import Counter
import hashlib
import json
import math
from dataclasses import asdict
from .core import BM25, Document, ndcg
from .fixtures import Collection, collections

MAX_DOCS = 10000
MAX_QUERIES = 1000


def validate(c: Collection) -> None:
    if c.split not in ("development", "holdout") or not c.name:
        raise ValueError("invalid collection metadata")
    if not 1 <= len(c.documents) <= MAX_DOCS or not 1 <= len(c.judgments) <= MAX_QUERIES:
        raise ValueError("collection size outside limits")
    ids = {d.id for d in c.documents}
    if len(ids) != len(c.documents) or any(type(d.id) is not int or d.id < 0 or not d.tokens
                                          for d in c.documents):
        raise ValueError("invalid document IDs or empty document")
    seen = set()
    for q in c.judgments:
        if not q.query_id or q.query_id in seen or not q.tokens:
            raise ValueError("invalid query")
        seen.add(q.query_id)
        keys = set()
        for d, g in q.grades:
            if type(d) is not int or d not in ids or d in keys or type(g) is not int or not 1 <= g <= 3:
                raise ValueError("invalid relevance judgment")
            keys.add(d)


class TFIDF:
    """Cosine similarity with raw term frequency and smoothed IDF."""
    def __init__(self, documents: tuple[Document, ...]):
        if not documents:
            raise ValueError("empty corpus")
        self.counts = tuple(Counter(d.tokens) for d in documents)
        df = Counter(t for counts in self.counts for t in counts)
        self.idf = {t: 1 + math.log((1+len(documents))/(1+n)) for t,n in df.items()}
        self.vectors = tuple({t:n*self.idf[t] for t,n in counts.items()} for counts in self.counts)
        self.norms = tuple(math.sqrt(math.fsum(v*v for v in x.values())) for x in self.vectors)

    def scores(self, tokens: tuple[str, ...]) -> tuple[float, ...]:
        q = {t:n*self.idf[t] for t,n in Counter(tokens).items() if t in self.idf}
        qnorm = math.sqrt(math.fsum(v*v for v in q.values()))
        return tuple(min(1.0, math.fsum(v*x.get(t,0.0) for t,v in q.items())/(qnorm*norm))
                     if qnorm and norm else 0.0 for x,norm in zip(self.vectors,self.norms))


def metrics(order: tuple[int,...], grades: dict[int,int], k: int = 5) -> dict:
    if type(k) is not int or k < 1 or len(order) != len(set(order)):
        raise ValueError("invalid ranking or cutoff")
    if not set(grades).issubset(order) or any(type(g) is not int or not 1 <= g <= 3 for g in grades.values()):
        raise ValueError("invalid grades")
    if not grades:
        return {"ndcg_at_k": None, "recall_at_k": None, "mrr_at_k": None}
    rel = tuple(grades.get(d,0) for d in order)
    hits = [i for i,g in enumerate(rel[:k],1) if g]
    return {"ndcg_at_k": ndcg(tuple(range(len(order))),rel,k),
            "recall_at_k": len(hits)/len(grades),
            "mrr_at_k": 1/hits[0] if hits else 0.0}


def evaluate_collection(c: Collection, k: int = 5) -> dict:
    validate(c)
    if type(k) is not int or not 1 <= k <= MAX_DOCS:
        raise ValueError("invalid cutoff")
    docs = tuple(sorted(c.documents,key=lambda d:d.id))
    methods = {"bm25": BM25(docs), "tfidf_cosine": TFIDF(docs)}
    result = {}
    for name, model in methods.items():
        rows = []
        for q in c.judgments:
            scores = model.scores(q.tokens)
            if len(scores) != len(docs) or any(not math.isfinite(s) for s in scores):
                raise ValueError("invalid ranker output")
            order = tuple(docs[i].id for i in sorted(range(len(docs)),key=lambda i:(-scores[i],docs[i].id)))
            rows.append({"query_id":q.query_id, "ranking":order,
                         "metrics":metrics(order,dict(q.grades),k)})
        keys = ("ndcg_at_k","recall_at_k","mrr_at_k")
        eligible = [r for r in rows if r["metrics"]["ndcg_at_k"] is not None]
        result[name] = {"queries":rows, "scored_queries":len(eligible),
                        "excluded_no_relevant":len(rows)-len(eligible),
                        "macro":{key:math.fsum(r["metrics"][key] for r in eligible)/len(eligible)
                                 if eligible else None for key in keys}}
    return {"collection":c.name,"split":c.split,"cutoff":k,"document_count":len(docs),
            "query_count":len(c.judgments),"methods":result}


def benchmark(k: int = 5) -> dict:
    fixtures = collections()
    if len({c.name for c in fixtures}) != len(fixtures):
        raise ValueError("duplicate collection name")
    payload = json.dumps([asdict(c) for c in fixtures],sort_keys=True,separators=(",",":"))
    return {"benchmark_schema":1,"fixture_sha256":hashlib.sha256(payload.encode()).hexdigest(),
            "scope":"frozen fictional lexical benchmark; no interaction or external-service claims",
            "collections":[evaluate_collection(c,k) for c in fixtures]}


def main(argv=None):
    import argparse
    from pathlib import Path
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--k",type=int,default=5)
    p.add_argument("--output",type=Path)
    a = p.parse_args(argv)
    try:
        text = json.dumps(benchmark(a.k),sort_keys=True,indent=2,allow_nan=False)+"\n"
        if a.output is None:
            print(text,end="")
        else:
            with a.output.open("x",encoding="utf-8") as f:
                f.write(text)
    except (ValueError,OSError) as exc:
        p.exit(2,f"error: {exc}\n")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
