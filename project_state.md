# PROJECT_STATE (paste this at the start of any new chat)

Project: issue-to-code localizer for Python repos (research pilot study).
Question: which retrieval components (dense, BM25, RRF, issue-aware query, reranker, import graph) improve
file-level localization of GitHub issues? Ground truth = Python source files modified by the merged PR that closed
the issue; index = repo at the PR's base commit; time split per repo (oldest 60% dev / newest 40% test), frozen.
Hardware: RTX 4060, 3-4 h/day. Code is generated with Claude; I must understand it. Plain Python, no LangChain/LangGraph/GCP.

## RESUME HERE (away Dec 9 to 18; resume Dec 19)
1. Read README.md, docs/decisions.md and this file.
2. Next code: issue_parser (D1) -> exact-match boost (D2) -> cross-encoder reranker (E) -> import graph (F, cut first if short).
3. Then: freeze configs, run every config on test ONCE with --final, python -m eval.compare --split test ...
4. Error analysis on cases where the gold file is NOT ranked first (~17 dev issues; Hit@10 failures are too few).
5. Function-level metric (changed line ranges from git diff on repos_cache; frozen dataset stays untouched).
6. Demo (Gemini explanation + citation validation + Streamlit), README final, tag v1.0.
Optional: more issues (about 150 usable pairs unused) if test intervals are too wide; agentic extension (v1.1).

## Data
- Repos: encode/httpx, pallets/click, pallets/flask (requests dropped, 16 usable pairs). 30 issues each = 90 (54 dev, 36 test).
- Verification: 87 usable (52 dev, 35 test); 3 httpx pairs skipped (base_commit_missing).
- Label noise (30 hand-reviewed): 27 good, 2 ok, 1 bad.
- Index: 17-22 source files and 430-600 chunks per commit; 5,839 unique chunks.

## Dev results (n = 52). Primary metrics: MRR, Hit@1. Chance: Hit@1 0.082, MRR 0.236, Hit@10 0.646
| Config | Hit@1 | MRR | Hit@10 |
|---|---|---|---|
| baseline_filename | 0.173 | 0.173 | 0.173 |
| baseline_mention | 0.365 | 0.375 | 0.385 |
| A_dense | 0.615 | 0.750 | 0.962 |
| B_bm25 | 0.635 | 0.770 | 0.962 |
| C_hybrid | 0.673 | 0.787 | 0.981 |
| C_hybrid_sum | 0.423 | 0.650 | 0.942 |
A vs B vs C: no paired difference beyond noise. C_hybrid vs C_hybrid_sum: yes (sum worse). Decision: aggregation = max.

## Rules
- Tune only on dev. Run each config on test once (--final). Report all configs, including dropped ones.
- Never edit the frozen split. Say "dev split" for dev numbers.
- Emails: only statements that are true on the day sent; no claims about results I do not have.

## Progress
- [x] Setup, dataset, split, git verification, label review, metrics (38 tests)
- [x] Baselines, A, B, C on dev; compare.py
- [x] README draft, decisions.md
- [ ] D1, D2, E, F, final test run, error analysis, demo, v1.0