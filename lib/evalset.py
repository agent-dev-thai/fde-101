"""ชุดคำถาม: โหลดและตรวจตามสเปกใน sessions/01-test-set/questions.schema.md

แช่แข็งหลัง EP 01 เทคนิคที่เพิ่มทีหลังแก้คำถามไม่ได้ นั่นคือ metric shopping
"""
from __future__ import annotations

import csv
from dataclasses import dataclass
from pathlib import Path

FIELDS = ["id", "question", "q_lang", "doc", "doc_lang", "page", "expected", "bucket"]
BUCKETS = {"easy", "medium", "hard", "unanswerable"}


@dataclass(frozen=True)
class Row:
    id: str
    question: str
    q_lang: str
    doc: str
    doc_lang: str
    page: int | None
    expected: str
    bucket: str

    @property
    def answerable(self) -> bool:
        return self.bucket != "unanswerable"


def load(path: Path) -> list[Row]:
    rows = []
    with open(path, encoding="utf-8", newline="") as f:
        r = csv.DictReader(f, delimiter="\t")
        if r.fieldnames != FIELDS:
            raise ValueError(f"header ไม่ตรงสเปก\n  ได้: {r.fieldnames}\n  ต้องเป็น: {FIELDS}")
        for d in r:
            pg = d["page"].strip()
            rows.append(Row(
                id=d["id"].strip(), question=d["question"].strip(),
                q_lang=d["q_lang"].strip(), doc=d["doc"].strip(),
                doc_lang=d["doc_lang"].strip(),
                page=None if pg in ("", "null") else int(pg),
                expected=d["expected"].strip(), bucket=d["bucket"].strip(),
            ))
    return rows


def validate(rows, corpus, n_total=30, n_unanswerable=5) -> list[str]:
    errs = []
    if len(rows) != n_total:
        errs.append(f"จำนวนแถว {len(rows)} ไม่ใช่ {n_total}")
    ids = [r.id for r in rows]
    if len(set(ids)) != len(ids):
        errs.append("id ซ้ำ")
    for r in rows:
        if r.q_lang not in ("th", "en"):
            errs.append(f"{r.id}: q_lang={r.q_lang!r}")
        if r.doc_lang not in ("th", "en"):
            errs.append(f"{r.id}: doc_lang={r.doc_lang!r}")
        if r.bucket not in BUCKETS:
            errs.append(f"{r.id}: bucket={r.bucket!r}")
        if r.doc not in corpus.docs:
            errs.append(f"{r.id}: doc={r.doc!r} ไม่อยู่ใน manifest")
        elif r.page is not None and not (1 <= r.page <= corpus.docs[r.doc].pages):
            errs.append(f"{r.id}: หน้า {r.page} เกินเล่ม ({corpus.docs[r.doc].pages} หน้า)")
        if r.answerable:
            if r.page is None:
                errs.append(f"{r.id}: ตอบได้แต่ไม่มีเลขหน้า")
            if not r.expected or r.expected == "REFUSE":
                errs.append(f"{r.id}: ตอบได้แต่ expected ว่างหรือเป็น REFUSE")
        else:
            if r.page is not None:
                errs.append(f"{r.id}: unanswerable แต่มีเลขหน้า")
            if r.expected != "REFUSE":
                errs.append(f"{r.id}: unanswerable แต่ expected != REFUSE")
    n_un = sum(1 for r in rows if not r.answerable)
    if n_un != n_unanswerable:
        errs.append(f"ข้อที่ตอบไม่ได้ {n_un} ข้อ ไม่ใช่ {n_unanswerable}")
    if not any(r.q_lang == "th" and r.doc_lang == "en" for r in rows):
        errs.append("ไม่มีข้อที่ถามไทยแต่เอกสารอังกฤษ สเปกบังคับว่าต้องมี")
    return errs
