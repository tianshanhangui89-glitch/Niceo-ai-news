#!/usr/bin/env python3
"""Cached EN->ZH translation for papers/news repair. Uses Google gtx with backoff."""
from __future__ import annotations

import json
import time
import urllib.parse
import urllib.request
from pathlib import Path

from zh_polish import has_cjk, polish_zh

ROOT = Path(__file__).resolve().parents[1]
CACHE_PATH = ROOT / "tools" / ".translate_cache.json"
UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/122.0.0.0 Safari/537.36"
SEP = "\n<|>\n"


def _load_cache() -> dict[str, str]:
    if CACHE_PATH.exists():
        try:
            data = json.loads(CACHE_PATH.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                return {str(k): str(v) for k, v in data.items()}
        except Exception:
            return {}
    return {}


def _save_cache(cache: dict[str, str]) -> None:
    CACHE_PATH.write_text(json.dumps(cache, ensure_ascii=False), encoding="utf-8")


CACHE = _load_cache()
_dirty = 0
_last_call = 0.0


def gtx_translate(text: str, *, source: str = "en", target: str = "zh-CN") -> str | None:
    q = (text or "").strip()
    if not q:
        return None
    endpoints = [
        ("https://translate.googleapis.com/translate_a/single", "at"),
        ("https://translate.google.com/translate_a/single", "gtx"),
        ("https://translate.google.com/translate_a/single", "dict-chrome-ex"),
        ("https://translate.googleapis.com/translate_a/single", "gtx"),
    ]
    last_err = None
    for host, client in endpoints:
        params = urllib.parse.urlencode({
            "client": client,
            "sl": source,
            "tl": target,
            "dt": "t",
            "q": q[:4500],
        })
        url = host + "?" + params
        req = urllib.request.Request(url, headers={"User-Agent": UA})
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                data = json.loads(resp.read().decode("utf-8", errors="replace"))
            if not data or not data[0]:
                continue
            out = "".join(part[0] for part in data[0] if part and part[0])
            if out and out.strip():
                return out.strip()
        except Exception as e:
            last_err = e
            continue
    if last_err:
        raise last_err
    return None


def _pace() -> None:
    global _last_call
    wait = 0.35 - (time.time() - _last_call)
    if wait > 0:
        time.sleep(wait)
    _last_call = time.time()


def translate_en(text: str, *, retries: int = 8) -> str | None:
    global _dirty
    q = (text or "").strip()
    if not q:
        return None
    if q in CACHE and has_cjk(CACHE[q]):
        return CACHE[q]
    delay = 8.0
    last_err = None
    for i in range(retries):
        try:
            _pace()
            zh = gtx_translate(q)
            if zh and has_cjk(zh):
                zh = polish_zh(zh)
                CACHE[q] = zh
                _dirty += 1
                if _dirty >= 10:
                    _save_cache(CACHE)
                    _dirty = 0
                return zh
        except Exception as e:
            last_err = e
            msg = str(e)
            if "429" in msg:
                time.sleep(min(25 + i * 15, 90))
            else:
                time.sleep(delay)
                delay = min(delay * 1.6, 40)
    if last_err:
        print("translate fail:", type(last_err).__name__, str(last_err)[:120], "text=", q[:60], flush=True)
    return None


def translate_many(texts: list[str]) -> list[str | None]:
    """Translate a list, batching uncached items to reduce request count."""
    out: list[str | None] = [None] * len(texts)
    pending_idx: list[int] = []
    pending_txt: list[str] = []
    for i, t in enumerate(texts):
        q = (t or "").strip()
        if not q:
            out[i] = ""
            continue
        if q in CACHE and has_cjk(CACHE[q]):
            out[i] = CACHE[q]
        else:
            pending_idx.append(i)
            pending_txt.append(q)
    batch_size = 6
    for start in range(0, len(pending_txt), batch_size):
        chunk = pending_txt[start:start + batch_size]
        idxs = pending_idx[start:start + batch_size]
        joined = SEP.join(chunk)
        zh_joined = translate_en(joined)
        parts = []
        if zh_joined:
            parts = [p.strip() for p in zh_joined.split("<|>")]
            if len(parts) != len(chunk):
                parts = [p.strip() for p in zh_joined.replace("< | >", "<|>").split("<|>")]
        if len(parts) == len(chunk) and all(has_cjk(p) or not chunk[j] for j, p in enumerate(parts)):
            for j, p in enumerate(parts):
                CACHE[chunk[j]] = polish_zh(p)
                out[idxs[j]] = CACHE[chunk[j]]
        else:
            for j, src in enumerate(chunk):
                out[idxs[j]] = translate_en(src)
        flush_cache()
    return out


def flush_cache() -> None:
    _save_cache(CACHE)
