"""หน้า -> chunk หน้าต่างตัวอักษรที่ซ้อนกันเล็กน้อย

v2 ตัดด้วยจำนวนตัวอักษร ซึ่ง *ผิด* สำหรับภาษาไทยและนั่นคือหัวข้อของตอนเรื่อง chunking (unit 6 ใน LEARNING.md)
ตั้งใจเริ่มจากของที่ผิดแบบวัดได้ เพื่อให้ตอนเปลี่ยนไปนับโทเคนมีเลขให้เทียบ
"""
from __future__ import annotations

from lib.score import Chunk

SIZE, OVERLAP = 1200, 150


def page_chunks(doc: str, page: int, text: str, size=SIZE, overlap=OVERLAP) -> list[Chunk]:
    t = " ".join(text.split())
    if not t:
        return []
    out, i = [], 0
    while i < len(t):
        out.append(Chunk(doc, page, t[i:i + size]))
        if i + size >= len(t):
            break
        i += size - overlap
    return out


def corpus_chunks(corpus) -> list[Chunk]:
    out = []
    for d in corpus.docs.values():
        for p in range(1, d.pages + 1):
            out.extend(page_chunks(d.id, p, corpus.page_text(d.id, p)))
    return out
