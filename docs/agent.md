# Agent baseline (config G)

**Question:** does an LLM that explores the repository with tools find the right files better than the fixed
hybrid retrieval pipeline (C_hybrid), and at what cost?

## Design
- Plain Python loop, no agent framework (`localizer/agent.py`, `localizer/llm.py`).
- Tools, all read-only and limited to the repository **at the issue's base commit**:
  `search_code(query)` (the same dense + BM25 + RRF retrieval as C_hybrid), `open_file(path, start, end)`, `list_files(prefix)`.
- Each turn the model replies with one JSON object (a tool call or the final ranked list of up to 10 files).
  Maximum 6 turns; on the last turn the model is told to answer. Paths not present at the base commit are dropped.
- If no valid list results, the hybrid ranking is used and the issue is counted in the fallback rate.
- `G_agent` scores the agent's own list. `G_agent_pad` appends the remaining files in hybrid order, to show how much
  padding matters (it reuses the cached LLM replies, so it costs no extra calls).
- Issue text and tool output are delimited and the model is told to treat them as untrusted data.
  No code execution, no shell, no network except the LLM API. Temperature 0. Replies are cached on disk by hash.

## Protocol (fixed before any result)
1. The prompt may be tuned ONLY on the 8 issues in `eval/datasets/agent_tune_keys.txt`
   (every 6th verified original dev issue in sorted key order, first 8; `python -m eval.agent_keys`).
2. Freeze and commit the prompt. Then run on all other dev issues:
   `python -m eval.run_eval --config G_agent --split dev --exclude-keys-file eval/datasets/agent_tune_keys.txt`.
3. If free-tier quota is too low, add `--every-nth 2` (sorted by key). Decide before running; never choose by outcome.
4. Compare with C_hybrid on the same issues (`python -m eval.compare`), paired bootstrap on MRR and Hit@1,
   and report tokens, steps and latency per issue next to accuracy.
5. The test split is not used for any agent decision.

## Not yet done
No results exist until the run in step 2 has happened.
