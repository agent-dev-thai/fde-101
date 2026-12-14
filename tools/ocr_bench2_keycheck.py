#!/usr/bin/env python3
"""Unit 2 — ตรวจเฉลยของ bench รอบสอง: ตัดรูปขยายของท่อนที่ไม่มีตัวอ่านตัวไหนเขียนตรง ไว้เปิดดูด้วยตา

    .venv/bin/python tools/ocr_bench2_keycheck.py        # -> corpus-v2/raw/bench2/keycheck/index.html

เฉลยของ tools/ocr_bench2.py มาจากชั้นข้อความใน PDF ท่อนที่ตัวอ่านจากรูปอย่างน้อยหนึ่งตัวเขียนตรงทุกตัวอักษร
ถือว่ายืนยันแล้ว (สองแหล่งที่ไม่เกี่ยวกันได้ข้อความเดียวกัน) ท่อนที่ไม่มีใครเขียนตรงเลยมีได้สองแบบ:
ทุกตัวอ่านผิด หรือเฉลยเองผิด (ชั้นข้อความไม่ตรงกับที่พิมพ์) ไฟล์นี้หาตำแหน่งของท่อนนั้นบนหน้าด้วย
pdftotext -tsv แล้วตัดรูป 600 dpi ออกมาวางคู่กับข้อความในเฉลย ให้คนเปิดดูแล้วจดคำตัดสินใน
corpus-v2/ocr-bench2/key_notes.tsv (หน้า, ชนิด cell|name|num|row|line, ท่อน, ok|drop, เหตุผล)
  ok   = บนรูปตรงกับเฉลย ทุกตัวอ่านผิดจริง
  drop = บนรูปไม่ตรงกับเฉลย หรือไม่มีบนรูป เอาออกจากเฉลย
รูปกับ index.html ไม่ commit (อยู่ใต้ corpus-v2/raw/) สร้างใหม่ได้จาก PDF
"""
from __future__ import annotations

import html
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
os.chdir(ROOT)
sys.argv = ["ocr_bench2.py", "--readers", "none"]
sys.path.insert(0, str(Path(__file__).parent))
import ocr_bench2 as B2  # noqa: E402

OUT = B2.IMG / "keycheck"
# ชนิดใน key_check ของ results.json -> ชื่อชนิดที่จดใน key_notes.tsv (names_sk กับ rows เป็นท่อนที่เหลือแต่พยัญชนะ)
KINDS = {"names": "name", "names_sk": "name", "cells": "cell", "nums": "num", "rows": "row", "units": "line"}


def crop(did: str, p: int, box, name: str) -> Path:
    x0, y0, x1, y1 = box
    x0, y0, x1, y1 = max(0, x0 - 12), max(0, y0 - 6), x1 + 12, y1 + 6
    s = 600 / 72
    f = OUT / name
    subprocess.run(["pdftoppm", "-f", str(p), "-l", str(p), "-png", "-singlefile", "-r", "600",
                    "-x", str(round(x0 * s)), "-y", str(round(y0 * s)),
                    "-W", str(round((x1 - x0) * s)), "-H", str(round((y1 - y0) * s)),
                    str(B2.B.pdf_for(did)), str(f.with_suffix(""))], check=True)
    return f


def main() -> None:
    res = json.loads((B2.BENCH / "results.json").read_text(encoding="utf-8"))
    OUT.mkdir(parents=True, exist_ok=True)
    rows, n, lost = [], 0, 0
    for k, chk in sorted(res["key_check"].items()):
        did, p = k.rsplit("-p", 1)
        ws = None
        for kind in KINDS:
            for it in chk.get(kind + "_unconfirmed", []):
                if kind == "cells" and any(it["text"] in x["text"] for x in chk.get("names_unconfirmed", [])):
                    continue  # ช่องที่เป็นส่วนของชื่อบริษัทที่อยู่ในรายการแล้ว
                ws = ws or B2.words(did, int(p))
                # หน้าชั้น fix: เฉลยคือข้อความที่ซ่อมแล้ว คำในไฟล์ยังเป็นแบบพัง เลยหาแบบตรงตัวไม่เจอ ลองเทียบแค่พยัญชนะต่อ
                box = B2.locate(ws, it["text"].replace(",", "")) or B2.locate(ws, it["text"], loose=True)
                n += 1
                if box is None:
                    lost += 1
                    img = "<i>หาตำแหน่งบนหน้าไม่เจอ</i>"
                else:
                    img = f'<img src="{crop(did, int(p), box, f"{n:03d}.png").name}">'
                rows.append(f"<tr><td>{n}</td><td>{k}<br>{KINDS[kind]}</td><td>{img}</td>"
                            f"<td class=k>{html.escape(it['text'])}</td><td>{html.escape(it['note'])}</td></tr>")
    (OUT / "index.html").write_text(
        "<!doctype html><meta charset=utf-8><title>ตรวจเฉลย bench รอบสอง</title>"
        "<style>body{font:15px/1.5 'Sarabun','Thonburi',sans-serif;margin:24px}td{border-top:1px solid #ccc;"
        "padding:8px;vertical-align:middle}img{max-width:760px;max-height:120px;border:1px solid #999}"
        ".k{font-size:22px}</style><h1>ท่อนในเฉลยที่ไม่มีตัวอ่านตัวไหนเขียนตรง</h1>"
        "<p>รูป = หน้า PDF ที่ 600 dpi · ข้อความ = เฉลยจากชั้นข้อความ (ตัดช่องว่างแล้ว) · ตรงกัน = ok ไม่ตรง = drop</p>"
        "<table><tr><th>#</th><th>หน้า</th><th>บนหน้า</th><th>ในเฉลย</th><th>คำตัดสิน</th></tr>"
        + "".join(rows) + "</table>", encoding="utf-8")
    print(f"{n} ท่อน (หาตำแหน่งไม่เจอ {lost}) -> {OUT / 'index.html'}")


if __name__ == "__main__":
    main()
