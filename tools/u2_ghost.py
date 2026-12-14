#!/usr/bin/env python3
"""Unit 2: ข้อความที่อยู่ในไฟล์ PDF แต่มองไม่เห็นบนหน้า นับทีละหน้า

    .venv/bin/python tools/u2_ghost.py                       # ทุกหน้าของเล่มไทยที่มี PDF ใน corpus-v2/raw/
    .venv/bin/python tools/u2_ghost.py ivl-2025-th 139       # หน้าเดียว พิมพ์คำที่มองไม่เห็น

ผลไปที่ runs/u2_ghost.json ไม่เรียก API ไม่เสียเงิน ไม่เขียนทับคอร์ปัส ใช้ pdftotext กับ pdftoppm (poppler)

เจอตอนทำเฉลยของ tools/ocr_bench2.py: ตัวอ่านจากรูปทุกตัว "ทำตัวเลขหาย" ชุดเดียวกันทั้งหน้า เปิดรูปดูแล้วตัวเลขพวกนั้นไม่อยู่บนหน้า
เป็นของงบอีกหน้าที่ค้างอยู่ในชั้นข้อความ pdftotext ดึงออกมาปนกับข้อความจริง บอตที่ตอบจากข้อความนี้จะได้ตัวเลขที่ไม่มีใครเห็น

วิธีเช็ค: เรนเดอร์หน้าเป็นรูปเทา 100 dpi แล้วดูในกล่องของแต่ละคำ (pdftotext -tsv คำยาว >= 2 ตัว ไม่นับแท็ก #MARKER
ที่ฟอร์ม One Report ซ่อนไว้เอง) ถ้าจุดสว่างสุดกับมืดสุดในกล่องต่างกันไม่ถึง 40 จาก 255 = ตรงนั้นไม่มีหมึก
หน้า "มีข้อความผี" เมื่อมีคำแบบนี้ >= 3 คำ และเกิน 1% ของคำในหน้า (หน้าที่มีไม่ถึง 20 คำไม่ตัดสิน)
  จับไม่ได้   ข้อความที่ซ่อนอยู่ใต้ตัวหนังสือหรือรูปที่มองเห็น (กล่องมีหมึกของอย่างอื่น) เลขที่ได้เลยเป็นขั้นต่ำ
  อาจจับเกิน  ตัวหนังสือสีอ่อนหรือเส้นบางบนพื้นสีใกล้กัน (ต่างกันไม่ถึง 40)

เปิดรูปดูแล้ว 40 หน้าจากที่ตัวเช็คบอกว่ามี (เล่มละหน้าครบ 25 เล่ม กับอีก 15 หน้าจากเจ็ดเล่มที่มีมากสุด ไม่ใช่การสุ่มเท่ากันทุกหน้า
ผู้เปิดดูคือ AI อีกตัว ดูรูปขยายของกล่องคำทีละหน้า) ผลทีละหน้าอยู่ที่ runs/u2_ghost_check.tsv
  36 หน้า  มีข้อความที่ไม่อยู่บนหน้าจริง: หัว/ท้ายกระดาษหรือเลขหน้าเดิม 17, สำเนาของข้อความที่มองเห็นวางเหลื่อมกัน 8,
           รอยโรงพิมพ์หรือคำบรรยายรูปที่เครื่องใส่เอง 4, เนื้อหาที่ไม่อยู่บนหน้า 7 (ในนั้น 3 หน้ามีจำนวนเงินที่หาบนหน้าไม่เจอเลย)
   4 หน้า  เตือนผิด: คำพวกนั้นพิมพ์อยู่จริง สีอ่อนหรือเส้นบาง (แต่ละหน้าโดนนับแค่ 3-7 คำ)

ฟังก์ชันที่ tool อื่น import ไปใช้ได้ (import แล้วไม่รันอะไร):
  unseen(pdf, page) -> (คำที่มองไม่เห็น, จำนวนคำที่เช็ค)
  is_ghost(n_unseen, n_words) -> bool
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "runs/u2_ghost.json"
V2 = ROOT / "corpus-v2"

INK_DPI = 100      # ความละเอียดของรูปที่ใช้เช็ค
INK_MIN = 40       # สว่างสุดลบมืดสุดในกล่อง (0-255) น้อยกว่านี้ = ไม่มีหมึก
MIN_WORDS = 20     # หน้าที่มีคำน้อยกว่านี้ไม่ตัดสิน
GHOST_WORDS = 3    # คำที่มองไม่เห็นอย่างน้อยกี่คำ
GHOST_SHARE = 0.01  # และเกินกี่ส่วนของคำในหน้า


def page_words(pdf: Path, p: int) -> list[tuple[str, float, float, float, float]]:
    """คำกับกล่อง (pt) จาก pdftotext -tsv: (ข้อความ, ซ้าย, บน, กว้าง, สูง)"""
    r = subprocess.run(["pdftotext", "-tsv", "-f", str(p), "-l", str(p), str(pdf), "-"],
                       capture_output=True, text=True, check=True)
    out = []
    for line in r.stdout.splitlines()[1:]:
        c = line.split("\t")
        if len(c) >= 12 and c[0] == "5":
            out.append((c[11], float(c[6]), float(c[7]), float(c[8]), float(c[9])))
    return out


def unseen(pdf: Path, p: int) -> tuple[list[str], int]:
    """คำในชั้นข้อความของหน้านี้ที่ไม่มีหมึกอยู่ในกล่องของมัน คืน (คำพวกนั้น, จำนวนคำที่เช็ค)"""
    ws = [w for w in page_words(pdf, p) if len(w[0].strip()) >= 2 and not w[0].startswith("#MARKER")]
    if not ws:
        return [], 0
    with tempfile.TemporaryDirectory() as td:
        subprocess.run(["pdftoppm", "-f", str(p), "-l", str(p), "-singlefile", "-gray", "-r", str(INK_DPI),
                        str(pdf), td + "/x"], check=True, capture_output=True)
        b = Path(td, "x.pgm").read_bytes()
    m = re.match(rb"P5\s+(\d+)\s+(\d+)\s+(\d+)\s", b)
    im = np.frombuffer(b[m.end():], dtype=np.uint8).reshape(int(m.group(2)), int(m.group(1))).astype(int)
    k = INK_DPI / 72
    gone = []
    for t, x, y, w, h in ws:
        box = im[max(0, int(y * k)):int((y + h) * k) + 1, max(0, int(x * k)):int((x + w) * k) + 1]
        if box.size == 0 or box.max() - box.min() < INK_MIN:
            gone.append(t)
    return gone, len(ws)


def is_ghost(n_unseen: int, n_words: int) -> bool:
    return n_words >= MIN_WORDS and n_unseen >= GHOST_WORDS and n_unseen > GHOST_SHARE * n_words


def main() -> None:
    docs = {d["id"]: d for d in json.loads((V2 / "manifest.json").read_text(encoding="utf-8"))["docs"]}
    if len(sys.argv) == 3:
        gone, n = unseen(V2 / "raw" / f"{sys.argv[1]}.pdf", int(sys.argv[2]))
        print(f"{len(gone)} จาก {n} คำ มองไม่เห็น ข้อความผี: {is_ghost(len(gone), n)}")
        print(" ".join(gone))
        return
    have = sorted(d for d in docs if docs[d]["lang"] == "th" and (V2 / "raw" / f"{d}.pdf").exists())
    jobs = [(d, p) for d in have for p in range(1, docs[d]["pages"] + 1)]
    t0 = time.time()

    def one(j):
        d, p = j
        gone, n = unseen(V2 / "raw" / f"{d}.pdf", p)
        return d, p, gone, n
    by_doc, pages, done = {}, {}, 0
    with ThreadPoolExecutor(4) as ex:
        for d, p, gone, n in ex.map(one, jobs):
            done += 1
            if done % 1000 == 0:
                print(f"  {done}/{len(jobs)} หน้า {time.time() - t0:.0f}s", flush=True)
            row = by_doc.setdefault(d, {"pages": 0, "judged": 0, "any_unseen": 0, "ghost": 0})
            row["pages"] += 1
            row["judged"] += n >= MIN_WORDS
            row["any_unseen"] += bool(gone) and n >= MIN_WORDS
            if is_ghost(len(gone), n):
                row["ghost"] += 1
                pages[f"{d}-p{p:04d}"] = {"unseen": len(gone), "words": n, "sample": " ".join(gone[:12])[:160]}
    tot = {k: sum(r[k] for r in by_doc.values()) for k in ("pages", "judged", "any_unseen", "ghost")}
    out = {"date": date.today().isoformat(), "tool": "tools/u2_ghost.py",
           "rule": {"ink_dpi": INK_DPI, "ink_min": INK_MIN, "min_words": MIN_WORDS,
                    "ghost_words": GHOST_WORDS, "ghost_share": GHOST_SHARE},
           "docs_checked": len(have), "docs_thai_in_manifest": sum(1 for d in docs.values() if d["lang"] == "th"),
           "totals": tot, "docs_with_ghost_pages": sum(1 for r in by_doc.values() if r["ghost"]),
           "by_doc": by_doc, "ghost_pages": dict(sorted(pages.items(), key=lambda kv: -kv[1]["unseen"]))}
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"เช็ค {len(have)} เล่ม {tot['pages']:,} หน้า ตัดสินได้ {tot['judged']:,} หน้า ใช้ {time.time() - t0:.0f}s")
    print(f"หน้าที่มีข้อความผี {tot['ghost']:,} หน้า ใน {out['docs_with_ghost_pages']} เล่ม"
          f" (มีคำที่มองไม่เห็นอย่างน้อย 1 คำ {tot['any_unseen']:,} หน้า)")
    for d, r in sorted(by_doc.items(), key=lambda kv: -kv[1]["ghost"])[:15]:
        if r["ghost"]:
            print(f"  {d:16s} {r['ghost']:4d} จาก {r['judged']:4d} หน้า")


if __name__ == "__main__":
    main()
