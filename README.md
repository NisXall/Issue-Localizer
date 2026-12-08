# Issue Localizer

**Given a GitHub issue, which files in a Python repository contain the fix?**
A pilot study of which retrieval components (dense search, BM25, fusion, reranking, import-graph expansion)
actually help, measured against real merged fixes.

> **Status: work in progress.** The dataset, evaluation harness and first three retrieval configs are done and
> evaluated on a **dev split**. Issue-aware queries, reranking, the import graph, the held-out **test** evaluation,
> error analysis and a demo app are still to do. The test split is frozen and has **not** been evaluated yet.

## Research question

Which retrieval components improve issue localization on Python repositories, and by how much?
Components are added one at a time (an ablation ladder) and compared on the same issues.

## Dataset

Every test case is a real closed GitHub issue whose fix was merged in a pull request. The **gold files** are the
Python source files that PR modified (tests, docs and config excluded). The tool sees only the issue title and body
and the repository **as it was just before the fix** (the PR's base commit), so the fix cannot leak into the index.

| Repository | Issues scanned (since 2020) | Pairs kept by filters | Used (frozen sample) |
|---|---|---|---|
| encode/httpx | 621 | 138 | 30 |
| pallets/click | 869 | 73 | 30 |
| pallets/flask | 946 | 33 | 30 |
| psf/requests | 1058 | 16 | not used (too few usable pairs) |

- **Filters (mechanical):** merged PR closed the issue; one merged PR only; on the default branch; 1 to 5 modified
  Python source files; not a bot issue; body of at least 60 characters and 2 lines; no renamed source files.
- **Split:** per repository, sorted by creation date: oldest 60% **dev**, newest 40% **test** (54 / 36 issues).
  The split files are committed and frozen.
- **Git verification:** each pair is checked against a clone (base commit exists, gold files exist at the base commit
  and are changed by the fix). 87 of 90 pass (52 dev, 35 test); 3 httpx pairs fail (`base_commit_missing`) and are skipped.
- **Label noise:** I hand-reviewed 30 random issues: 27 good, 2 ok (extra incidental files), 1 bad (about 3%;
  a sample of 30 gives a wide interval, roughly 1% to 17%). One reviewer.
- **Index size:** 17 to 22 source files and about 430 to 600 chunks per commit (5,839 unique chunks overall).

## Method

Code at the base commit is cut into chunks (functions, methods, class bodies, module code) with Python's `ast`.
Retrieval ranks chunks; chunk scores are turned into a file ranking (the evaluation unit is the file).

| Config | What it is |
|---|---|
| `baseline_filename` | Issue-title words vs file-path words |
| `baseline_mention` | Files whose path or name is written in the issue text |
| `A_dense` | `all-MiniLM-L6-v2` embeddings, cosine similarity |
| `B_bm25` | BM25 with a code-aware tokenizer (splits snake_case/camelCase, keeps the whole identifier) |
| `C_hybrid` | A and B merged with reciprocal rank fusion (k = 60) |
| `C_hybrid_sum` | Same as C, but file score = sum of chunk scores instead of the best chunk |

No LLM is involved in retrieval or evaluation. Embeddings are cached by a content hash of each chunk.

**Metrics.** MRR and Hit@1 are the primary metrics. Hit@k = share of issues with a gold file in the top k.
MRR = mean of 1 / rank of the first gold file. With only 17 to 22 files per repository, Hit@10 is close to the
ceiling (a random ranking already scores 0.65), so it is reported but not used to compare configs.
The chance level is computed exactly for each issue and shown in every table. Differences between configs use a
paired bootstrap over issues (95% interval of the per-issue difference).

## Results so far (dev split, n = 52; test split not yet run)

| Config | Hit@1 [95% CI] | Hit@5 | Hit@10 [95% CI] | MRR [95% CI] |
|---|---|---|---|---|
| chance (random ranking) | 0.082 | 0.365 | 0.646 | 0.236 |
| A_dense | 0.615 [0.481, 0.750] | 0.923 | 0.962 [0.904, 1.000] | 0.750 [0.656, 0.836] |
| B_bm25 | 0.635 [0.500, 0.769] | 0.942 | 0.962 [0.904, 1.000] | 0.770 [0.683, 0.854] |
| C_hybrid | 0.673 [0.538, 0.788] | 0.942 | 0.981 [0.942, 1.000] | 0.787 [0.698, 0.871] |
| C_hybrid_sum | 0.423 [0.288, 0.558] | 0.942 | 0.942 [0.865, 1.000] | 0.650 [0.564, 0.738] |

Paired differences (other minus reference, same 52 issues):

| Reference | Other | MRR diff [95% CI] | Hit@1 diff [95% CI] | Beyond noise? |
|---|---|---|---|---|
| A_dense | B_bm25 | +0.020 [-0.053, +0.096] | +0.019 [-0.096, +0.135] | no |
| A_dense | C_hybrid | +0.037 [-0.030, +0.108] | +0.058 [-0.058, +0.173] | no |
| B_bm25 | C_hybrid | +0.017 [-0.041, +0.075] | +0.038 [-0.077, +0.154] | no |
| C_hybrid | C_hybrid_sum | -0.136 [-0.226, -0.041] | -0.250 [-0.404, -0.096] | yes |

**What this shows so far**
- All retrieval configs are far above chance and above the trivial baselines (Hit@1 0.17 and 0.37 for the two baselines).
- Dense, BM25 and hybrid are **not distinguishable** on 52 issues. Hybrid has the best point estimates, but every
  paired interval includes 0.
- Scoring a file by the **sum** of its chunk scores is clearly worse than taking its best chunk.

## Limitations

- Pilot scale: 3 repositories, 87 usable issues (52 dev, 35 test). Intervals are wide, and many differences will be
  inconclusive. Results do not support general claims.
- The repositories are small (17 to 22 source files per commit), so file-level ranking is an easy task and saturates
  at larger k. A function-level metric is planned.
- Gold files are the files a PR changed; some PRs touch files unrelated to the issue (about 3% judged bad in a
  30-issue sample by one reviewer).
- Squash and rebase merges cannot be told apart from the GitHub API; a git-based check catches most wrong-base cases
  but is not a proof.
- Python only. The embedding model is general-purpose, not code-specific.
- Dev-split results guided the choice of metrics and of `max` over `sum`. The held-out test split has not been used.

## In progress

Issue-aware query building (error messages, stack frames, identifiers), exact-match boost, cross-encoder reranker,
import-graph expansion, a final single run on the frozen test split with paired comparisons, a categorised error
analysis (cases where the gold file is not ranked first), and a small Streamlit demo with LLM-written explanations.

## Reproduce

```powershell
python -m venv .venv ; .venv\Scripts\Activate.ps1
# install PyTorch for your platform first, then:
pip install -r requirements.txt
# put GITHUB_TOKEN=... in .env
python -m eval.build_dataset
python -m eval.prepare_repos
python -m eval.run_eval --config A_dense --split dev
python -m eval.compare --split dev A_dense B_bm25 C_hybrid C_hybrid_sum
python -m pytest
```
The frozen split is committed in `eval/datasets/`. Exact package versions are in `requirements.lock.txt`.

## Related work (to be expanded)

Issue localization is a core step of repository-level program repair. SWE-bench (Jimenez et al., 2024) builds
benchmarks from real GitHub issues and their merged fixes; Agentless (Xia et al., 2024) uses a localize-then-repair
pipeline. BM25 is a classic lexical baseline, and reciprocal rank fusion (Cormack et al., 2009) is a simple way to
combine rankings. 

## Repository layout

`eval/` dataset building, split, verification, metrics, experiment runner, configs, results.
`localizer/` chunking, git reader, embeddings, BM25, fusion, pipeline. `tests/` unit tests.
`docs/decisions.md` why each component was kept or dropped.

## Planned extension

After the pilot, I plan to add an agentic baseline: an LLM that explores the repository with search and
read tools (a plain Python loop with a step budget), scored on the same issues and metrics, with cost and
variance reported next to the retrieval pipeline. Not started; no results yet.

*Author: Nischal Khanal, NIT Rourkela. Contact: nischal.khanal.x@gmail.com