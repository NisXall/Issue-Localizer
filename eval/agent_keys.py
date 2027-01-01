"""
eval/agent_keys.py

Writes eval/datasets/agent_tune_keys.txt: the ONLY dev issues the agent prompt may be
tuned on. Rule (fixed in advance, independent of any result): take the verified ORIGINAL
dev issues sorted by key ("owner/repo#number"), then every 6th one, first 8.
Spreads the tuning set across repositories.

    python -m eval.agent_keys
"""

import json

from eval.datasets_io import DATA, read_split


def main():
    verification = {}
    vpath = DATA / "verification.json"
    if vpath.exists():
        verification = json.loads(vpath.read_text(encoding="utf-8"))
    keys = sorted(f"{r['repo']}#{r['issue_number']}" for r in read_split("dev", include_ext=False)
                  if not verification or verification.get(f"{r['repo']}#{r['issue_number']}", {}).get("ok"))
    tune = keys[::6][:8]
    path = DATA / "agent_tune_keys.txt"
    path.write_text("# prompt-tuning issues for the agent (every 6th verified original dev issue, first 8)\n"
                    + "\n".join(tune) + "\n", encoding="utf-8")
    print(f"{len(tune)} tuning issues -> {path}")
    print("\n".join(tune))


if __name__ == "__main__":
    main()
