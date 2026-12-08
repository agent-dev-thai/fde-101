"""ไม้บรรทัด เขียนก่อนมี retriever และไม่แก้อีกหลัง EP 01

retriever ทุกตัวในซีรีส์นี้มีหน้าตาเดียวกัน: retrieve(question, k) -> list[Chunk]
ไฟล์นี้จึงไม่ต้องเปลี่ยนเลยตั้งแต่ EP 01 ถึง EP 11
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import datetime, timezone


@dataclass(frozen=True)
class Chunk:
    doc: str
    page: int
    text: str = ""


def _recall(rows, retrieve, k):
    hits, per_q = 0, []
    for r in rows:
        got = retrieve(r.question, k)
        hit = any(c.doc == r.doc and c.page == r.page for c in got[:k])
        hits += hit
        per_q.append({"id": r.id, "hit": hit, "q_lang": r.q_lang, "doc_lang": r.doc_lang,
                      "got": [[c.doc, c.page] for c in got[:k]]})
    return (hits / len(rows) if rows else 0.0), per_q


def score(rows, retrieve, k=5):
    """คืน recall@k แยกตามภาษา นับเฉพาะข้อที่ตอบได้

    ข้อที่ตอบไม่ได้วัดที่ชั้น generation ไม่ใช่ retrieval — retriever ปฏิเสธไม่ได้
    """
    answerable = [r for r in rows if r.answerable]
    overall, per_q = _recall(answerable, retrieve, k)
    out = {"k": k, "n": len(answerable), f"recall@{k}": round(overall, 4), "by_lang": {}}
    for key in ("q_lang", "doc_lang"):
        for lang in ("th", "en"):
            sub = [r for r in answerable if getattr(r, key) == lang]
            if sub:
                val, _ = _recall(sub, retrieve, k)
                out["by_lang"][f"{key}={lang}"] = {"n": len(sub), f"recall@{k}": round(val, 4)}
    out["_per_question"] = per_q
    return out


def write_run(path, session, retriever, config, metrics):
    """runs/NN-name.json — รูปเดียวกันทุก EP ตาราง EP 08 จึงประกอบเองได้"""
    per_q = metrics.pop("_per_question", [])
    art = {
        "run_id": path.stem,
        "session": session,
        "date": datetime.now(timezone.utc).strftime("%Y-%m-%d"),
        "retriever": retriever,
        "config": config,
        "metrics": metrics,
        "per_question": per_q,
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(art, ensure_ascii=False, indent=2), encoding="utf-8")
    return art
