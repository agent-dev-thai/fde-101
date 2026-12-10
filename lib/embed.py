"""embedding ผ่าน Gemini + cache แบบแบ่งก้อน

cache ต่อก้อน ไม่ใช่ต่อทั้งชุด เพราะ API ติด rate limit เป็นปกติ
เจอ 429 กลางทางแล้วรันซ้ำ มันจะข้ามก้อนที่ได้มาแล้ว ไม่จ่ายซ้ำ ไม่เริ่มใหม่
"""
from __future__ import annotations

import hashlib
import json
import os
import time
import urllib.error
import urllib.request
from pathlib import Path

import numpy as np

MODEL = "gemini-embedding-001"
URL = f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:batchEmbedContents"
BATCH, MAX_CHARS, PACE = 20, 8000, 1.2


def _post(texts: list[str], key: str) -> list[list[float]]:
    body = json.dumps({"requests": [
        {"model": f"models/{MODEL}", "content": {"parts": [{"text": t[:MAX_CHARS] or " "}]}}
        for t in texts]}).encode()
    req = urllib.request.Request(URL, data=body, headers={
        "x-goog-api-key": key, "Content-Type": "application/json"})
    delay = 5
    for attempt in range(7):
        try:
            with urllib.request.urlopen(req, timeout=180) as r:
                return [e["values"] for e in json.load(r)["embeddings"]]
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 503) and attempt < 6:
                time.sleep(delay); delay = min(delay * 2, 90); continue
            raise
    raise RuntimeError("embed failed after retries")


def embed(texts: list[str], cache: Path, tag: str) -> np.ndarray:
    cache.mkdir(parents=True, exist_ok=True)
    key = os.environ.get("GEMINI_API_KEY")
    out, n = [], len(texts)
    for i in range(0, n, BATCH):
        part = texts[i:i + BATCH]
        h = hashlib.sha256("\x00".join(part).encode()).hexdigest()[:16]
        f = cache / f"{tag}-{h}.npy"
        if f.exists():
            out.append(np.load(f))
            continue
        if not key:
            raise SystemExit("ต้องมี GEMINI_API_KEY")
        m = np.asarray(_post(part, key), dtype=np.float32)
        m /= np.linalg.norm(m, axis=1, keepdims=True) + 1e-9
        np.save(f, m)
        out.append(m)
        print(f"  embed {min(i + BATCH, n)}/{n}", end="\r", flush=True)
        time.sleep(PACE)
    return np.concatenate(out, axis=0)
