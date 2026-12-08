#!/usr/bin/env python3
"""พื้น: สุ่มคืน k หน้า ไม่มี retrieval เลย

ไม่ใช่ผลเรื่อง RAG เป็นการพิสูจน์ว่าไม้บรรทัดทำงาน และเป็นเลขพื้นให้ทุก EP เทียบ
"""
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from lib.corpus import Corpus
from lib.evalset import load
from lib.score import Chunk, score, write_run

root = Path(sys.argv[1] if len(sys.argv) > 1 else "corpus")
qs = Path(sys.argv[2] if len(sys.argv) > 2 else "sessions/01-test-set/questions.tsv")
out = Path(sys.argv[3] if len(sys.argv) > 3 else "runs/01-random.json")
SEED = 1337

c, rows = Corpus(root), load(qs)
pages = c.all_pages()


def retrieve(q, k):
    """seed ต่อคำถาม ไม่ใช่ต่อการรัน — ไม่งั้นคะแนนรวมกับคะแนนแยกภาษาไม่ตรงกัน"""
    rng = random.Random(f"{SEED}:{q}")
    return [Chunk(d, p) for d, p in rng.sample(pages, min(k, len(pages)))]

m = score(rows, retrieve, k=5)
art = write_run(out, "01-test-set", "random", {"seed": SEED, "pages": len(pages)}, m)
print(f"recall@5 = {art['metrics']['recall@5']}  (n={art['metrics']['n']})")
for k, v in art["metrics"]["by_lang"].items():
    print(f"  {k}: {v['recall@5']} (n={v['n']})")
print(f"-> {out}")
