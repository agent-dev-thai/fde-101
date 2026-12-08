"""ประกอบ runs/*.json เป็นตารางเดียว

นี่คือเหตุผลที่โพสต์ไหนก็ยืนเองได้ ทุกโพสต์พิมพ์ตารางทั้งหมดถึงปัจจุบันได้
ไม่ต้องมีย่อหน้า "ตอนที่แล้วได้เท่าไหร่"
"""
from __future__ import annotations

import json
import sys
from pathlib import Path


def build(paths):
    runs = [json.loads(Path(p).read_text(encoding="utf-8")) for p in paths]
    runs.sort(key=lambda r: r["run_id"])
    lines = ["| run | retriever | recall@5 | th | en |", "|---|---|---|---|---|"]
    for r in runs:
        m, bl = r["metrics"], r["metrics"].get("by_lang", {})
        g = lambda key: bl.get(key, {}).get("recall@5", "—")
        lines.append(f"| {r['run_id']} | {r['retriever']} | {m.get('recall@5','—')} "
                     f"| {g('doc_lang=th')} | {g('doc_lang=en')} |")
    return "\n".join(lines)


if __name__ == "__main__":
    print(build(sys.argv[1:]))
