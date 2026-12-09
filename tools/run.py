#!/usr/bin/env python3
"""คำสั่งเดียวที่รันทั้งลูป: ตรวจ -> ให้คะแนน -> เขียน artifact -> สร้างตารางใหม่

นี่คือกลไกที่ทำให้โปรเจกต์นี้อยู่ยาว ถ้าเพิ่มเทคนิคหนึ่งอย่างต้องต่อท่อครึ่งวัน
มันจะหยุดที่ EP 11 ถ้าเป็นคำสั่งเดียว ซีซันสองก็แค่ไฟล์ใหม่หนึ่งไฟล์

    python tools/run.py bot.v1_random
    python tools/run.py bot.v1_random --corpus tests/fixture \
        --questions tests/fixture/questions.tsv --expect 6 1 --runs /tmp/runs
"""
import argparse
import importlib
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from lib.corpus import Corpus
from lib.evalset import load, sha256, validate
from lib.score import score, write_run
from lib.table import build as build_table

ap = argparse.ArgumentParser()
ap.add_argument("retriever", help="โมดูล เช่น bot.v1_random")
ap.add_argument("--corpus", default="corpus")
ap.add_argument("--questions", default="sessions/01-test-set/questions.tsv")
ap.add_argument("--runs", default="runs")
ap.add_argument("--table", default="TABLE.md")
ap.add_argument("--k", type=int, default=5)
ap.add_argument("--expect", nargs=2, type=int, default=[30, 5], metavar=("TOTAL", "UNANSWERABLE"))
a = ap.parse_args()

c = Corpus(Path(a.corpus))
rows = load(Path(a.questions))

errs = c.verify_pages() + validate(rows, c, *a.expect)
hard = [e for e in errs if not e.startswith("SKIP")]
for e in errs:
    print(("  " if e.startswith("SKIP") else "✗ ") + e)
if hard:
    sys.exit(f"\nหยุด: ชุดคำถามไม่ผ่าน {len(hard)} ข้อ ไม่ให้คะแนนบนชุดที่พัง")

mod = importlib.import_module(a.retriever)
m = score(rows, mod.build(c), k=a.k)

runs = Path(a.runs)
out = runs / f"{a.retriever.split('.')[-1]}.json"
art = write_run(out, a.retriever, mod.NAME, mod.CONFIG, m, sha256(a.questions))
print(f"{mod.NAME}: recall@{a.k} = {art['metrics'][f'recall@{a.k}']} (n={art['metrics']['n']})")

table = build_table(sorted(str(p) for p in runs.glob("*.json")))
Path(a.table).write_text(
    "# ผลทุกเวอร์ชัน\n\nสร้างจาก `runs/*.json` โดย `tools/run.py` ห้ามแก้มือ\n\n" + table + "\n",
    encoding="utf-8")
print(f"-> {out}\n-> {a.table}\n\n{table}")
