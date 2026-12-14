#!/usr/bin/env python3
"""ดาวน์โหลด -> sha256 -> สกัดต่อหน้า -> ลบ PDF ทีละไฟล์ สำหรับคอร์ปัสใหญ่ที่เก็บ PDF ทั้งหมดไม่ไหว

    python3 tools/fetch.py corpus-v2            # ลบ PDF หลังสกัด (ค่าเริ่มต้น)
    python3 tools/fetch.py corpus-v2 --keep     # เก็บ PDF ไว้ใน raw/

ต่างจาก tools/ingest.py ตรงที่ไม่ต้องมี PDF ครบทุกไฟล์ในเครื่องพร้อมกัน
รันซ้ำได้ ข้ามไฟล์ที่อยู่ใน manifest แล้ว ไฟล์ที่พังจดไว้ใน failed.tsv ไม่หยุดทั้งชุด
PDF หายจากเครื่องได้ เพราะ manifest มี source_url กับ sha256 — โหลดใหม่แล้วเทียบได้เสมอ
"""
from __future__ import annotations

import argparse
import csv
import datetime
import hashlib
import json
import shutil
import sys
import time
import urllib.request
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ingest import EMPTY_CHARS, FIELDS, base_chars, extract_all, page_count  # noqa: E402

MIN_FREE_GB = 5     # ดิสก์เหลือน้อยกว่านี้ หยุดก่อนโหลดไฟล์ถัดไป
DELAY_S = 1.0       # สุภาพกับเว็บ IR ของบริษัท
UA = "fde-101-corpus-fetch (research; one request per second)"

ap = argparse.ArgumentParser()
ap.add_argument("root")
ap.add_argument("--keep", action="store_true", help="เก็บ PDF ไว้ ไม่ลบหลังสกัด")
a = ap.parse_args()

ROOT = Path(a.root)
SRC, RAW, PAGES = ROOT / "sources.tsv", ROOT / "raw", ROOT / "pages"
MAN, FAILED = ROOT / "manifest.json", ROOT / "failed.tsv"

with open(SRC, encoding="utf-8", newline="") as f:
    r = csv.DictReader(f, delimiter="\t")
    if r.fieldnames[:4] != FIELDS:
        sys.exit(f"header ของ {SRC} ต้องขึ้นต้นด้วย {FIELDS}, ได้ {r.fieldnames}")
    src = [d for d in r if d["id"].strip()]

docs = json.loads(MAN.read_text(encoding="utf-8"))["docs"] if MAN.exists() else []
done = {d["id"] for d in docs}
todo = [s for s in src if s["id"].strip() not in done]
print(f"{len(src)} ใน sources · {len(done)} ทำแล้ว · เหลือ {len(todo)}")

RAW.mkdir(parents=True, exist_ok=True)
for i, s in enumerate(todo, 1):
    did, url = s["id"].strip(), s["source_url"].strip()
    free = shutil.disk_usage(ROOT).free / 2**30
    if free < MIN_FREE_GB:
        sys.exit(f"หยุด: ดิสก์เหลือ {free:.1f}GB (< {MIN_FREE_GB}GB) รันใหม่ได้เมื่อมีที่")
    pdf = RAW / f"{did}.pdf"
    # ไฟล์ของ SET (weblink.set.or.th/dat/f56/*.zip) เป็น zip ข้างในมี One Report กับ PDF โครงสร้างผู้ถือหุ้นเล็กๆ
    # หยิบ PDF ที่ใหญ่สุด sha256 ใน manifest คือของไฟล์ที่อยู่ตรง source_url (zip) — โหลดใหม่แล้วเทียบได้ตรงๆ
    dl = RAW / f"{did}.zip" if url.lower().endswith(".zip") else pdf
    try:
        req = urllib.request.Request(url, headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=300) as resp, open(dl, "wb") as out:
            shutil.copyfileobj(resp, out)
        if dl != pdf:
            with zipfile.ZipFile(dl) as z:
                pdfs = [m for m in z.infolist() if m.filename.lower().endswith(".pdf")]
                if not pdfs:
                    raise ValueError(f"zip ไม่มี PDF: {z.namelist()}")
                big = max(pdfs, key=lambda m: m.file_size)
                with z.open(big) as src_f, open(pdf, "wb") as out:
                    shutil.copyfileobj(src_f, out)
        if pdf.read_bytes()[:5] != b"%PDF-":
            raise ValueError("ไม่ใช่ PDF (อาจเป็นหน้า HTML หรือหน้าบล็อก)")
        n = page_count(pdf)
        outdir = PAGES / did
        outdir.mkdir(parents=True, exist_ok=True)
        texts = extract_all(pdf, n)
        for p, txt in enumerate(texts, 1):
            (outdir / f"p{p:04d}.txt").write_text(txt, encoding="utf-8")
        empty = sum(1 for t in texts if len(t.strip()) < EMPTY_CHARS)
        docs.append({"id": did, "ticker": s["ticker"].strip(), "lang": s["lang"].strip(),
                     "pages": n, "sha256": hashlib.sha256(dl.read_bytes()).hexdigest(),
                     "source_url": url, "retrieved_at": datetime.date.today().isoformat()})
        MAN.write_text(json.dumps({"docs": docs}, ensure_ascii=False, indent=2), encoding="utf-8")
        base = sum(base_chars(t) for t in texts) // max(n, 1)
        print(f"[{i}/{len(todo)}] {did}: {n} หน้า · base/page {base} · สกัดไม่ออก {empty}")
    except Exception as e:  # จดแล้วไปต่อ ไฟล์เดียวพังไม่ควรหยุดทั้งชุด
        new = not FAILED.exists()
        with open(FAILED, "a", encoding="utf-8") as f:
            if new:
                f.write("id\tsource_url\terror\n")
            f.write(f"{did}\t{url}\t{type(e).__name__}: {e}\n")
        print(f"[{i}/{len(todo)}] {did}: พัง — {e}")
    finally:
        if not a.keep:
            for f in {pdf, dl}:
                if f.exists():
                    f.unlink()
    time.sleep(DELAY_S)
