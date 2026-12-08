#!/usr/bin/env python3
"""ตรวจชุดคำถามกับคอร์ปัส: python tools/validate.py [corpus_dir] [questions.tsv]"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from lib.corpus import Corpus
from lib.evalset import load, validate

root = Path(sys.argv[1] if len(sys.argv) > 1 else "corpus")
qs = Path(sys.argv[2] if len(sys.argv) > 2 else "sessions/01-test-set/questions.tsv")
n_total = int(sys.argv[3]) if len(sys.argv) > 3 else 30
n_un = int(sys.argv[4]) if len(sys.argv) > 4 else 5

c = Corpus(root)
errs = c.verify_pages() + validate(load(qs), c, n_total, n_un)
for e in errs:
    print(("  " if e.startswith("SKIP") else "✗ ") + e)
print(f"\n{len(qs.open(encoding='utf-8').readlines()) - 1} แถว, "
      f"{len([e for e in errs if not e.startswith('SKIP')])} ข้อผิดพลาด")
sys.exit(1 if any(not e.startswith("SKIP") for e in errs) else 0)
