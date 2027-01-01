"""
localizer/llm.py

The only place that talks to an LLM API. Everything else uses the interface

    llm.generate(system: str, messages: list[{"role": "user"|"model", "text": str}])
        -> (reply_text: str, usage: {"input_tokens": int, "output_tokens": int})

CachedLLM stores every reply on disk keyed by a hash of (model, system, messages),
so re-running an experiment is free and exactly reproducible.
GeminiLLM calls Google's google-genai SDK with retry/backoff and a requests-per-minute limiter.
"""

import hashlib
import json
import os
import time
from pathlib import Path

DEFAULT_CACHE = Path(__file__).resolve().parent.parent / "llm_cache"


class CachedLLM:
    def __init__(self, inner, model, cache_dir=None):
        self.inner = inner
        self.model = model
        self.dir = Path(cache_dir) if cache_dir else DEFAULT_CACHE
        self.dir.mkdir(parents=True, exist_ok=True)

    def generate(self, system, messages):
        payload = json.dumps([self.model, system, messages], sort_keys=True, ensure_ascii=False)
        path = self.dir / f"{hashlib.sha256(payload.encode('utf-8')).hexdigest()}.json"
        if path.exists():
            d = json.loads(path.read_text(encoding="utf-8"))
            return d["text"], {**d["usage"], "cached": True}
        text, usage = self.inner.generate(system, messages)
        path.write_text(json.dumps({"text": text, "usage": usage}, ensure_ascii=False), encoding="utf-8")
        return text, {**usage, "cached": False}


class GeminiLLM:
    def __init__(self, model, api_key=None, max_rpm=8, max_retries=6):
        from google import genai  # imported here so tests never need the SDK

        key = api_key or os.environ.get("GEMINI_API_KEY")
        if not key:
            raise RuntimeError("GEMINI_API_KEY is not set (put it in .env).")
        self.client = genai.Client(api_key=key)
        self.model = model
        self.min_interval = 60.0 / max_rpm
        self.max_retries = max_retries
        self._last = 0.0

    def _wait(self):
        gap = time.time() - self._last
        if gap < self.min_interval:
            time.sleep(self.min_interval - gap)
        self._last = time.time()

    def generate(self, system, messages):
        contents = [{"role": m["role"], "parts": [{"text": m["text"]}]} for m in messages]
        for attempt in range(self.max_retries):
            self._wait()
            try:
                resp = self.client.models.generate_content(
                    model=self.model, contents=contents,
                    config={"system_instruction": system, "temperature": 0},
                )
                meta = getattr(resp, "usage_metadata", None)
                usage = {
                    "input_tokens": int(getattr(meta, "prompt_token_count", 0) or 0),
                    "output_tokens": int(getattr(meta, "candidates_token_count", 0) or 0),
                }
                return resp.text or "", usage
            except Exception as e:  # SDK error types vary by version, so match on the message
                msg = str(e)
                if any(s in msg for s in ("429", "RESOURCE_EXHAUSTED", "500", "503", "UNAVAILABLE")):
                    wait = min(90, 5 * 2 ** attempt)
                    print(f"  LLM busy ({msg[:60]}...); retrying in {wait}s")
                    time.sleep(wait)
                    continue
                raise
        raise RuntimeError("LLM request failed after repeated retries.")


def make_llm(cfg):
    try:
        from dotenv import load_dotenv
        load_dotenv()
    except ImportError:
        pass
    inner = GeminiLLM(cfg["model"], max_rpm=cfg.get("max_rpm", 8))
    return CachedLLM(inner, cfg["model"], cfg.get("cache_dir"))
