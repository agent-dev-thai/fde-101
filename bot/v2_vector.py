"""v2 — vector อย่างเดียว ไม่มี framework ไม่มี DB

cosine บน numpy ตรงๆ ที่ขนาดคอร์ปัสนี้เร็วกว่าต่อ pgvector และไม่ต้องลงอะไรเพิ่ม
pgvector เป็นขั้นของ EP 04 ไม่ใช่เงื่อนไขว่าจะวัดได้หรือไม่ได้
"""
from __future__ import annotations

import os
from pathlib import Path

import numpy as np

from lib.chunk import OVERLAP, SIZE, corpus_chunks

# EMBED_BACKEND=local  -> บนเครื่องตัวเอง ไม่ต้องมี key ไม่มีโควตา (ค่าเริ่มต้น)
# EMBED_BACKEND=gemini -> ผ่าน API ต้องมี GEMINI_API_KEY และติดเพดาน 1,000 req/วัน
BACKEND = os.environ.get("EMBED_BACKEND", "local")
if BACKEND == "gemini":
    from lib.embed import MODEL, embed
else:
    from lib.embed_local import MODEL, embed

NAME = "vector"
CONFIG = {"backend": BACKEND, "model": MODEL, "chunk_chars": SIZE,
          "overlap": OVERLAP, "store": "numpy-cosine"}


def build(corpus):
    chunks = corpus_chunks(corpus)
    print(f"  chunks: {len(chunks)} จาก {len(corpus.all_pages())} หน้า")
    M = embed([c.text for c in chunks], Path("corpus/emb"), "chunks")

    def retrieve(question: str, k: int):
        q = embed([question], Path("corpus/emb"), "q")[0]
        idx = np.argsort(-(M @ q))[:k]
        return [chunks[i] for i in idx]

    return retrieve
