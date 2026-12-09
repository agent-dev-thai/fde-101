#!/usr/bin/env python3
"""เช็กว่าเครื่องนี้พร้อมรันหรือยัง — รันอันนี้ก่อนทุกอย่าง

    python3 tools/doctor.py
"""
import importlib
import os
import shutil
import subprocess
import sys
from pathlib import Path

ok, warn, bad = [], [], []


def have(cmd):
    p = shutil.which(cmd)
    if not p:
        return None
    try:
        v = subprocess.run([cmd, "-v"], capture_output=True, text=True, timeout=10)
        first = (v.stdout or v.stderr).splitlines()
        return f"{p} ({first[0].strip()})" if first else p
    except Exception:
        return p


# ---- จำเป็นต้องมี ----
if sys.version_info >= (3, 10):
    ok.append(f"python {sys.version_info.major}.{sys.version_info.minor}")
else:
    bad.append(f"python {sys.version_info.major}.{sys.version_info.minor} — ต้อง 3.10+ "
               "(โค้ดใช้ syntax `int | None`)")

for cmd, why in (("pdftotext", "สกัดข้อความต่อหน้า"), ("pdfinfo", "นับจำนวนหน้า")):
    got = have(cmd)
    (ok.append(f"{cmd} — {got}") if got else
     bad.append(f"{cmd} ไม่มี ({why}) → mac: brew install poppler · "
                "ubuntu: apt install poppler-utils · win: scoop install poppler"))

for m in ("numpy",):
    try:
        importlib.import_module(m); ok.append(m)
    except ImportError:
        bad.append(f"{m} ไม่มี → pip install {m}")

# ---- ยังไม่จำเป็นวันนี้ แต่ต้องมีตอน v2_vector ----
emb = [k for k in ("GEMINI_API_KEY", "GOOGLE_API_KEY", "OPENAI_API_KEY",
                   "VOYAGE_API_KEY", "COHERE_API_KEY") if os.environ.get(k)]
(ok.append(f"embedding key: {emb[0]}") if emb else
 warn.append("ยังไม่มี key สำหรับ embedding (EP 04 ค่อยใช้) — Gemini, OpenAI, Voyage หรือ Cohere "
             "ตัวใดตัวหนึ่ง  **Anthropic ไม่มี embedding API**"))

(ok.append("ANTHROPIC_API_KEY") if os.environ.get("ANTHROPIC_API_KEY") else
 warn.append("ยังไม่มี ANTHROPIC_API_KEY (ใช้ตอนทำชั้นตอบคำถาม)"))

# ---- สถานะข้อมูล ----
root = Path("corpus")
src, raw = root / "sources.tsv", root / "raw"
if not src.exists():
    warn.append("ยังไม่มี corpus/sources.tsv → `python3 tools/ingest.py` จะสร้างเปล่าให้")
else:
    n = max(0, len(src.read_text(encoding="utf-8").strip().splitlines()) - 1)
    pdfs = len(list(raw.glob("*.pdf"))) if raw.exists() else 0
    (ok.append(f"sources.tsv {n} แถว · raw/ {pdfs} ไฟล์") if n and n == pdfs else
     warn.append(f"sources.tsv {n} แถว แต่ raw/ มี {pdfs} ไฟล์ — ต้องเท่ากัน"))

q = Path("sessions/01-test-set/questions.tsv")
qn = max(0, len(q.read_text(encoding="utf-8").strip().splitlines()) - 1) if q.exists() else 0
(ok.append(f"questions.tsv {qn} แถว") if qn else
 warn.append("questions.tsv ยังมีแค่ header — ต้องมี 30 แถว (25 ตอบได้ + 5 ปฏิเสธ)"))

for line, items in (("พร้อม", ok), ("ยังขาด (ไม่บล็อกวันนี้)", warn), ("ต้องแก้ก่อนรัน", bad)):
    if items:
        print(f"\n{line}")
        for i in items:
            print(f"  {'✗' if items is bad else '·'} {i}")

print("\nรันต่อได้" if not bad else "\nแก้ที่ ✗ ก่อน")
sys.exit(1 if bad else 0)
