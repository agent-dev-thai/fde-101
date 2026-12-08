"""สัญญาของ retriever ทุกตัวในโปรเจกต์นี้ ตั้งแต่ v1 ถึงตัวที่ยังไม่เขียน

ทุกไฟล์ bot/vN_*.py ต้องมีสามอย่างนี้:
    NAME    ชื่อที่ขึ้นในตาราง
    CONFIG  dict ของพารามิเตอร์ที่บันทึกลง run artifact
    build(corpus) -> retrieve(question, k) -> list[Chunk]

เพราะมีสัญญานี้ score.py จึงไม่ต้องแก้อีกเลย เพิ่มเทคนิคใหม่ = ไฟล์ใหม่หนึ่งไฟล์
"""
from __future__ import annotations

from typing import Callable, Protocol

from lib.score import Chunk


class Retriever(Protocol):
    def __call__(self, question: str, k: int) -> list[Chunk]: ...


BuildFn = Callable[[object], Retriever]
