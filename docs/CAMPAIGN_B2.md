# B2 — frozen fictional corpus benchmark

## Prior evidence

B1 head 1fbe4fcfc417715516da3d3a31d90265076d73c4 passed Actions runs 46301971839 and 46301971702. PR #2 merged at 11d753ade6c8ceb99863a1b6a0091f57a2a257c9. No A or B1 implementation or test is replaced.

## Contracts

- B2-R1: fixed fictional text and explicit graded relevance judgments; no observed interactions or ranker-derived labels.
- B2-R2: BM25 and cosine TF-IDF use identical documents, queries, cutoff and tie-breaking by ascending stable document ID.
- B2-R3: NDCG, recall and reciprocal rank at k, with independently checkable arithmetic fixtures. Unlisted judgments have grade zero. A query with no relevant document has undefined metrics, reported as null and excluded explicitly from macro averages.
- B2-R4: distinguish development and holdout collections in output; no fitting or tuning against either. Holdout fixtures are authored in the same project, publicly visible, tiny and not blinded; this is only a structural split, not independent external validation.
- B2-R5: output includes per-query results, counts, split names and a SHA-256 digest of serialized fixtures. Replay equality checked by CI. Corpus and query counts bounded; local output exclusively created.
- B2-R6: all earlier gates remain enabled.

## Run

```sh
python -m adversarial_engine.benchmark --k 5 --output corpus.json
python -m unittest discover -s tests -v
```

The benchmark uses 27 fictional documents and ten explicit queries across three collections. This stage establishes measurement semantics independently of the feedback simulator. It does not measure robustness to corrupted clicks across collections yet, nor model real users, target ranking systems or external traffic. Fixture judgments are hand-authored rather than algorithm-generated; they have not been independently human-reviewed. No SOTA or production claim is made.

## Evidence

Implementation and analytic tests committed; B2 execution remains pending exact-head CI. Revert the PR merge if needed; no persistent state migration.
