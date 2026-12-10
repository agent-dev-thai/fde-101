"""embedding บนเครื่องตัวเอง ไม่ต้องมี key ไม่มีโควตา

มีไว้เพราะสองเหตุผล
1. Gemini free tier ให้ 1,000 request ต่อวัน และ batchEmbedContents คิดเป็น "ต่อชิ้น"
   ไม่ใช่ต่อครั้ง คอร์ปัสนี้ 3,893 chunk = สี่วัน
2. คนที่ clone repo นี้ไปรันตามจะไม่ต้องสมัคร API อะไรเลย

ใช้ interface เดียวกับ lib/embed.py เป๊ะ: embed(texts, cache, tag) -> np.ndarray (n, dim)
สลับ backend ด้วย EMBED_BACKEND=local|gemini

ติดตั้ง
    python3 -m venv .venv && .venv/bin/pip install sentence-transformers

โมเดล (ตั้งผ่าน EMBED_MODEL)
    paraphrase-multilingual-MiniLM-L12-v2   470MB  เร็ว  ดีพอสำหรับเริ่ม  <- default
    intfloat/multilingual-e5-base           1.1GB  กลางๆ
    BAAI/bge-m3                             2.2GB  ดีที่สุดกับไทย  ช้าบน CPU
"""
from __future__ import annotations

import hashlib
import os
from pathlib import Path

import numpy as np

MODEL = os.environ.get("EMBED_MODEL", "paraphrase-multilingual-MiniLM-L12-v2")
BATCH = 32
_model = None


def _load():
    global _model
    if _model is None:
        from sentence_transformers import SentenceTransformer  # import ตอนใช้ ไม่ใช่ตอน import ไฟล์
        print(f"  โหลดโมเดล {MODEL} (ครั้งแรกจะดาวน์โหลด)")
        _model = SentenceTransformer(MODEL)
    return _model


def embed(texts: list[str], cache: Path, tag: str) -> np.ndarray:
    """cache ต่อก้อนเหมือน backend ของ Gemini รันซ้ำแล้วข้ามของที่ทำแล้ว

    ชื่อ cache มีชื่อโมเดลอยู่ด้วย เปลี่ยนโมเดลแล้วจะไม่หยิบ vector ของโมเดลเก่ามาใช้
    ซึ่งเป็นบั๊กที่หาไม่เจอถ้าไม่ใส่
    """
    cache.mkdir(parents=True, exist_ok=True)
    slug = MODEL.replace("/", "_")
    out = []
    for i in range(0, len(texts), BATCH):
        part = texts[i:i + BATCH]
        h = hashlib.sha256("\x00".join(part).encode()).hexdigest()[:16]
        f = cache / f"{tag}-{slug}-{h}.npy"
        if f.exists():
            out.append(np.load(f))
            continue
        m = _load().encode(part, normalize_embeddings=True, show_progress_bar=False)
        m = np.asarray(m, dtype=np.float32)
        np.save(f, m)
        out.append(m)
        print(f"  embed {min(i + BATCH, len(texts))}/{len(texts)}", end="\r", flush=True)
    return np.concatenate(out, axis=0)
