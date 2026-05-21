"""
Disk-backed cache for LLM responses. Same prompt + same model => no API call on retry.

Usage:
    from llm_cache import cached
    text = cached(
        model="gemini-2.5-flash",
        prompt=full_prompt,
        fn=lambda: client.models.generate_content(model="gemini-2.5-flash", contents=full_prompt).text,
    )
"""
import hashlib
import json
import sqlite3
import time
from pathlib import Path
from typing import Callable, Optional

CACHE_DIR = Path(__file__).parent / "cache"
CACHE_DB = CACHE_DIR / "responses.db"


def _conn():
    CACHE_DIR.mkdir(exist_ok=True)
    c = sqlite3.connect(CACHE_DB)
    c.execute("""
        CREATE TABLE IF NOT EXISTS responses (
            key TEXT PRIMARY KEY,
            model TEXT,
            response TEXT,
            created_at REAL,
            hits INTEGER DEFAULT 0
        )
    """)
    return c


def make_key(model: str, prompt: str, **params) -> str:
    payload = json.dumps(
        {"model": model, "prompt": prompt, "params": dict(sorted(params.items()))},
        sort_keys=True,
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def get(key: str) -> Optional[str]:
    c = _conn()
    try:
        row = c.execute("SELECT response FROM responses WHERE key = ?", (key,)).fetchone()
        if row:
            c.execute("UPDATE responses SET hits = hits + 1 WHERE key = ?", (key,))
            c.commit()
            return row[0]
        return None
    finally:
        c.close()


def put(key: str, model: str, response: str):
    c = _conn()
    try:
        c.execute(
            "INSERT OR REPLACE INTO responses (key, model, response, created_at) VALUES (?, ?, ?, ?)",
            (key, model, response, time.time()),
        )
        c.commit()
    finally:
        c.close()


def cached(model: str, prompt: str, fn: Callable[[], str], skip_cache: bool = False, **params) -> str:
    """Get from cache or call fn() and cache the result. Pass skip_cache=True to force a fresh call."""
    if skip_cache:
        result = fn()
        key = make_key(model, prompt, **params)
        put(key, model, result)
        return result

    key = make_key(model, prompt, **params)
    hit = get(key)
    if hit is not None:
        print(f"[llm_cache] HIT {model} ({key[:8]})")
        return hit
    print(f"[llm_cache] MISS {model} ({key[:8]}) -> calling API")
    result = fn()
    put(key, model, result)
    return result


def stats() -> dict:
    c = _conn()
    try:
        count, total_hits = c.execute("SELECT COUNT(*), COALESCE(SUM(hits), 0) FROM responses").fetchone()
        per_model = c.execute(
            "SELECT model, COUNT(*), COALESCE(SUM(hits), 0) FROM responses GROUP BY model"
        ).fetchall()
        return {
            "entries": count,
            "total_hits": total_hits,
            "per_model": [{"model": m, "entries": e, "hits": h} for m, e, h in per_model],
        }
    finally:
        c.close()


def clear():
    if CACHE_DB.exists():
        CACHE_DB.unlink()
        print(f"[llm_cache] cleared {CACHE_DB}")


if __name__ == "__main__":
    import sys

    if len(sys.argv) < 2:
        print("usage: python llm_cache.py [stats|clear]")
        sys.exit(1)
    cmd = sys.argv[1]
    if cmd == "stats":
        print(json.dumps(stats(), indent=2))
    elif cmd == "clear":
        clear()
    else:
        print(f"unknown command: {cmd}")
        sys.exit(1)
