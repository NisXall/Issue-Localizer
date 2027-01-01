"""Sanity-check the environment. Run: python scripts/check_env.py"""
import importlib
import os
import subprocess
import sys

print("python:", sys.version.split()[0])

for mod in ["requests", "yaml", "dotenv", "numpy", "pandas", "tqdm",
            "sentence_transformers", "chromadb", "rank_bm25", "pytest"]:
    try:
        m = importlib.import_module(mod)
        print(f"ok   {mod} {getattr(m, '__version__', '')}")
    except Exception as e:
        print(f"FAIL {mod}: {e}")

try:
    import torch
    print("torch:", torch.__version__, "| cuda available:", torch.cuda.is_available())
    if torch.cuda.is_available():
        print("gpu:", torch.cuda.get_device_name(0))
    else:
        print("WARNING: torch cannot see the GPU (CPU-only build?). See setup step 3.")
except Exception as e:
    print("FAIL torch:", e)

try:
    out = subprocess.run(["git", "--version"], capture_output=True, text=True).stdout.strip()
    print("ok  ", out)
except Exception as e:
    print("FAIL git:", e)

try:
    from dotenv import load_dotenv
    load_dotenv()
except Exception:
    pass
print("GITHUB_TOKEN set:", bool(os.environ.get("GITHUB_TOKEN")))
