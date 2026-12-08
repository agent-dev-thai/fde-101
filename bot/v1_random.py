"""v1 — สุ่ม ไม่มี retrieval เลย

นี่คือพื้น ไม่ใช่ของจริง มีไว้เพื่อสองอย่าง: พิสูจน์ว่าไม้บรรทัดทำงาน
และให้ทุกเวอร์ชันหลังจากนี้มีเลขให้เทียบ
"""
from __future__ import annotations

import random

from lib.score import Chunk

NAME = "random"
CONFIG = {"seed": 1337}


def build(corpus):
    pages = corpus.all_pages()

    def retrieve(question: str, k: int):
        # seed ต่อคำถาม ไม่ใช่ต่อการรัน ไม่งั้นคะแนนรวมกับคะแนนแยกภาษาไม่ตรงกัน
        rng = random.Random(f"{CONFIG['seed']}:{question}")
        return [Chunk(d, p) for d, p in rng.sample(pages, min(k, len(pages)))]

    return retrieve
