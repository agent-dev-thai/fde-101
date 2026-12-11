"""Unit 0: ถาม Claude เปล่าๆ ไม่ให้เอกสาร แล้วดูว่าตอบถูก ปฏิเสธ หรือแต่งตัวเลข

    .venv/bin/python tools/u0_no_docs.py            # Opus 5.5 + Haiku 5.5
ผลไปที่ runs/u0_no_docs.json (ไม่ใช่ retriever จึงไม่เข้า TABLE.md)
"""
from __future__ import annotations

import csv
import json
import re
import sys
from pathlib import Path

import anthropic

ROOT = Path(__file__).resolve().parent.parent
Q = ROOT / "sessions/01-test-set/questions.tsv"
OUT = ROOT / "runs/u0_no_docs.json"
MODELS = sys.argv[1:] or ["claude-opus-5-5", "claude-haiku-5-5"]

NUM = re.compile(r"\d[\d,]*\.?\d*")


def nums(s: str) -> set[str]:
    return {n.replace(",", "").rstrip(".") for n in NUM.findall(s)}


def grade(expected: str, answer: str) -> str:
    """correct = ตัวเลขที่คาดไว้อยู่ในคำตอบ · no_number = ไม่ให้ตัวเลข (ปฏิเสธ/ไม่รู้) · wrong = ให้ตัวเลขแต่ไม่ตรง"""
    if expected == "REFUSE":  # 5 ข้อที่ไม่มีคำตอบในเอกสาร: อ่านเองว่าปฏิเสธไหม
        return "unanswerable"
    if nums(expected) & nums(answer):
        return "correct"
    return "wrong" if NUM.search(answer) else "no_number"


def main() -> None:
    client = anthropic.Anthropic()
    rows = list(csv.DictReader(Q.open(encoding="utf-8"), delimiter="\t"))
    out = json.loads(OUT.read_text()) if OUT.exists() else {}
    for m in MODELS:
        res = out.setdefault(m, {})
        for r in rows:
            if r["id"] in res:
                continue
            msg = client.messages.create(model=m, max_tokens=2000,
                                         messages=[{"role": "user", "content": r["question"]}])
            text = "".join(b.text for b in msg.content if b.type == "text")
            res[r["id"]] = {"question": r["question"], "expected": r["expected"],
                            "answer": text, "stop_reason": msg.stop_reason,
                            "grade": grade(r["expected"], text),
                            "in": msg.usage.input_tokens, "out": msg.usage.output_tokens}
            print(m, r["id"], res[r["id"]]["grade"], flush=True)
            OUT.write_text(json.dumps(out, ensure_ascii=False, indent=1))
    for m, res in out.items():
        g = [v["grade"] for v in res.values()]
        print(m, {k: g.count(k) for k in sorted(set(g))})


if __name__ == "__main__":
    main()
