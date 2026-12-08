#!/usr/bin/env python3
"""เช็กว่า expected โผล่จริงในหน้าที่อ้าง — จับความผิดของคนเขียนคำถาม ไม่ใช่ของระบบ

ตัวเลขที่ได้คือ "เขียน 30 ข้อ รอดกี่ข้อ" ซึ่งเป็นผลวัดของ EP 01
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from lib.corpus import Corpus
from lib.evalset import load

root = Path(sys.argv[1] if len(sys.argv) > 1 else "corpus")
qs = Path(sys.argv[2] if len(sys.argv) > 2 else "sessions/01-test-set/questions.tsv")

c, rows = Corpus(root), load(qs)
ans = [r for r in rows if r.answerable]
bad = []
for r in ans:
    txt = c.page_text(r.doc, r.page)
    if not txt.strip():
        bad.append((r.id, "หน้าว่าง สกัดข้อความไม่ได้"))
    elif r.expected not in txt:
        bad.append((r.id, f"ไม่เจอ {r.expected!r} ในหน้า {r.page} ของ {r.doc}"))
for i, why in bad:
    print(f"✗ {i}: {why}")
print(f"\nอ้างอิงรอด {len(ans) - len(bad)}/{len(ans)}")
