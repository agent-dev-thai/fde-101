#!/usr/bin/env python3
"""PDF -> ข้อความต่อหน้า + manifest ที่มี sha256

วิธีใช้
    1. เติม corpus/sources.tsv   (id, ticker, lang, source_url)
    2. วางไฟล์ไว้ที่ corpus/raw/<id>.pdf
    3. python tools/ingest.py

ได้ corpus/pages/<id>/p0001.txt และ corpus/manifest.json
รายงานที่พิมพ์ออกมาคือตัวเลข M2 M3 M4 ของ EP 01 — จำนวนหน้า ตัวอักษรต่อหน้า
และหน้าที่สกัดไม่ออก แยกตามภาษา

ใช้ pdftotext (poppler) ไม่ใช่ pip เพราะตารางกับคอลัมน์คู่ใน 56-1 มันทำได้ดีกว่า
ติดตั้ง: apt install poppler-utils / brew install poppler
"""
from __future__ import annotations

import csv
import hashlib
import unicodedata
import json
import statistics
import subprocess
import sys
from pathlib import Path

ROOT = Path(sys.argv[1] if len(sys.argv) > 1 else "corpus")
SRC, RAW, PAGES = ROOT / "sources.tsv", ROOT / "raw", ROOT / "pages"
FIELDS = ["id", "ticker", "lang", "source_url"]
EMPTY_CHARS = 20  # น้อยกว่านี้ถือว่าสกัดไม่ออก ไม่ใช่หน้าว่างจริง


def base_chars(t: str) -> int:
    """นับอักขระฐาน ตัดช่องว่างและตัดวรรณยุกต์/สระที่เป็น combining mark ออก

    ทำไมต้องตัด: สระและวรรณยุกต์ไทยเป็น codepoint แยก นับ len() ตรงๆ แล้วไทยจะพองขึ้น
    10-15% โดยที่เนื้อหาเท่าเดิม วัดข้ามภาษาด้วย len() จะได้ข้อสรุปที่มั่นใจและผิด
    ตัวเลขที่เทียบข้ามภาษาได้คือตัวนี้ ไม่ใช่ chars/page
    """
    return sum(1 for c in t if not c.isspace() and not unicodedata.combining(c))


def page_count(pdf: Path) -> int:
    out = subprocess.run(["pdfinfo", str(pdf)], capture_output=True, text=True, check=True).stdout
    for line in out.splitlines():
        if line.startswith("Pages:"):
            return int(line.split()[1])
    raise RuntimeError(f"pdfinfo ไม่บอกจำนวนหน้าของ {pdf}")


def extract_all(pdf: Path, pages: int) -> list[str]:
    """สกัดครั้งเดียวจบทั้งเล่ม แล้วตัดด้วย form feed ที่ pdftotext ใส่คั่นหน้า

    เรียกต่อหน้าแบบเดิมคือเปิดไฟล์ 45-68MB ใหม่ทุกหน้า 862 หน้าใช้เวลาเป็นสิบนาที
    แบบนี้ 4 ครั้งจบ
    """
    r = subprocess.run(["pdftotext", "-layout", str(pdf), "-"],
                       capture_output=True, text=True, check=True)
    out = r.stdout.split("\f")
    if out and not out[-1].strip():
        out.pop()
    if len(out) != pages:
        print(f"  เตือน {pdf.name}: ตัดได้ {len(out)} หน้า แต่ pdfinfo บอก {pages}")
        out = (out + [""] * pages)[:pages]
    return out


def main():
    if not SRC.exists():
        SRC.parent.mkdir(parents=True, exist_ok=True)
        SRC.write_text("\t".join(FIELDS) + "\n", encoding="utf-8")
        sys.exit(f"สร้าง {SRC} ให้แล้ว เติมข้อมูลแล้ววางไฟล์ที่ {RAW}/<id>.pdf")

    with open(SRC, encoding="utf-8", newline="") as f:
        r = csv.DictReader(f, delimiter="\t")
        if r.fieldnames != FIELDS:
            sys.exit(f"header ของ sources.tsv ต้องเป็น {FIELDS}, ได้ {r.fieldnames}")
        src = [d for d in r if d["id"].strip()]
    if not src:
        sys.exit(f"{SRC} ยังว่าง")

    docs, report = [], []
    for s in src:
        did, lang = s["id"].strip(), s["lang"].strip()
        pdf = RAW / f"{did}.pdf"
        if not pdf.exists():
            sys.exit(f"ไม่มี {pdf}")
        n = page_count(pdf)
        outdir = PAGES / did
        outdir.mkdir(parents=True, exist_ok=True)
        lens, bases = [], []
        for p, txt in enumerate(extract_all(pdf, n), 1):
            (outdir / f"p{p:04d}.txt").write_text(txt, encoding="utf-8")
            lens.append(len(txt.strip()))
            bases.append(base_chars(txt))
        empty = sum(1 for L in lens if L < EMPTY_CHARS)
        docs.append({"id": did, "ticker": s["ticker"].strip(), "lang": lang, "pages": n,
                     "sha256": hashlib.sha256(pdf.read_bytes()).hexdigest(),
                     "source_url": s["source_url"].strip(),
                     "retrieved_at": __import__("datetime").date.today().isoformat()})
        report.append({"id": did, "ticker": s["ticker"].strip(), "lang": lang, "pages": n,
                       "chars_mean": round(statistics.mean(lens)) if lens else 0,
                       "base_mean": round(statistics.mean(bases)) if bases else 0,
                       "empty": empty})

    (ROOT / "manifest.json").write_text(
        json.dumps({"docs": docs}, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"{'id':22} {'lang':5} {'pages':>6} {'chars/page':>11} {'base/page':>10} {'empty':>6}")
    for d in report:
        print(f"{d['id']:22} {d['lang']:5} {d['pages']:6} {d['chars_mean']:11} "
              f"{d['base_mean']:10} {d['empty']:6}")
    print("\nchars/page เทียบข้ามภาษาไม่ได้ (สระ/วรรณยุกต์ไทยเป็น codepoint แยก) "
          "ใช้ base/page เทียบ")

    print("\n— ความต่างไทย vs อังกฤษ ของบริษัทเดียวกัน (M3 / M4) —")
    by_ticker = {}
    for d in report:
        by_ticker.setdefault(d["ticker"], {})[d["lang"]] = d
    for t, pair in sorted(by_ticker.items()):
        if {"th", "en"} <= pair.keys():
            th, en = pair["th"], pair["en"]
            raw = th["chars_mean"] / en["chars_mean"] if en["chars_mean"] else 0
            base = th["base_mean"] / en["base_mean"] if en["base_mean"] else 0
            print(f"{t}: อัตรา chars/page {raw:.2f}  →  อัตรา base/page {base:.2f}"
                  f"  · หน้าสกัดไม่ออก ไทย {th['empty']} อังกฤษ {en['empty']}")
        else:
            print(f"{t}: ไม่ครบคู่ มีแค่ {sorted(pair)} — จับคู่ไม่ได้")
    print(f"\n-> {ROOT/'manifest.json'}  ({len(docs)} docs, {sum(d['pages'] for d in docs)} pages)")


if __name__ == "__main__":
    main()
