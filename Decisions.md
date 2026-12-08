# Decisions log

One entry per decision: what, when, the evidence, and what was rejected.

## 1. Repositories and sample size (Dec 7, 2026)
- **Decision:** httpx, click, flask; 30 issues each, seed 0. requests dropped.
- **Evidence:** pairs kept by the filters: httpx 138, click 73, flask 33, requests 16.
- **Why:** requests had too few usable pairs (most issues are closed without a linked PR). Equal sampling stops httpx dominating.

## 2. Time split, frozen (Dec 7, 2026)
- **Decision:** per repo, oldest 60% dev, newest 40% test; files committed; script refuses to overwrite.
- **Why:** mimics predicting new issues from older ones and prevents reshuffling until test results look good.

## 3. Git verification after freezing (Dec 7, 2026)
- **Decision:** verify pairs against clones; record failures in `verification.json` and skip them instead of editing the frozen files.
- **Evidence:** 87 of 90 pass; 3 httpx pairs have a base commit missing from the clone.
- **Note:** this check should have run before the freeze. No experiment had been run, so nothing is tainted.

## 4. Index excludes tests and docs (Dec 7, 2026)
- **Decision:** the index uses the same source-file filter as the gold set.
- **Why:** test files would otherwise compete with real answers.

## 5. Exact vector search, no vector database, in evaluation (Dec 7, 2026)
- **Decision:** numpy dot product over per-commit chunk embeddings cached by chunk hash.
- **Why:** about 430 to 600 chunks per index; exact search is instant and avoids approximate-search effects in an ablation.
- **Revisit:** a vector store may be used in the demo for persistent per-repo indexes.

## 6. Primary metrics are MRR and Hit@1 (Dec 7, 2026)
- **Decision:** headline metrics are MRR and Hit@1; Hit@5/10 and Recall@10 reported with the chance level.
- **Evidence:** only 17 to 22 source files per commit; chance Hit@10 is 0.646 and A_dense reaches 0.962, so Hit@10 cannot separate configs.
- **Honesty note:** decided after seeing dev results for the baselines and A, before any test run. The original plan named Hit@10.

## 7. File score = best chunk (max), not sum (Dec 7, 2026)
- **Decision:** `aggregation: max`.
- **Evidence (dev, n = 52):** C_hybrid vs C_hybrid_sum: MRR -0.136 [-0.226, -0.041], Hit@1 -0.250 [-0.404, -0.096].
- **Likely reason (not verified):** summing favors large files with many chunks.

## 8. Dense, BM25 and hybrid (Dec 7, 2026)
- **Evidence (dev):** MRR 0.750 / 0.770 / 0.787; all paired differences include 0.
- **Decision (provisional):** use `C_hybrid` (max, k = 60) as the base for the next components, since it has the best point estimates at low cost. The final test run reports A, B and C regardless.
- **Not done:** the RRF constant was not tuned; with 52 issues more tuning would fit noise.

## 9. Trivial baselines return only evidence-backed files (Dec 7, 2026)
- **Why:** padding with arbitrary files would add accidental hits and flatter the floor. The chance level is reported separately.