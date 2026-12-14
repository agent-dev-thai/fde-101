#!/usr/bin/env python3
"""เทียบตัวสกัดข้อความบนหน้าไทย — pdftotext vs OCR vs Claude (รอบแรก)

รอบนี้วัดผิดสามอย่าง: มีเฉลยแค่ 12 หน้าร้อยแก้ว, ย่อทุกหน้าเหลือด้านยาว 1,800 พิกเซล (หน้า A3 เหลือราว 109 dpi)
และให้โมเดลอ่านหน้าละครั้งเดียว ตัวเลขที่ใช้เทียบตัวอ่านตอนนี้มาจากรอบสอง tools/ocr_bench2.py
ไฟล์นี้กับผลใน corpus-v2/ocr-bench/ เก็บไว้เป็นบันทึกของรอบแรก และรอบสองยังใช้ฟังก์ชันจากไฟล์นี้

    .venv/bin/python tools/ocr_bench.py corpus-v2
    .venv/bin/python tools/ocr_bench.py corpus-v2 --extractors pdftotext,tesseract,typhoon
    .venv/bin/python tools/ocr_bench.py corpus-v2 --extractors claude:claude-haiku-5-5,claude:claude-opus-5-5
    .venv/bin/python tools/ocr_bench.py corpus-v2 --extractors paxa --groups clean,bad,good
    .venv/bin/python tools/ocr_bench.py corpus-v2 --remeasure      # วัดใหม่จากไฟล์ที่มี ไม่เรียกตัวสกัด

ต้องมีในเครื่องก่อน:
  corpus-v2/manifest.json               อยู่ใน git
  corpus-v2/pages/<doc>/pNNNN.txt       ข้อความ pdftotext -layout ไม่อยู่ใน git
                                        สร้างด้วย python3 tools/fetch.py corpus-v2 (โหลด PDF ใหม่)
  corpus-v2/ocr-bench/pages.tsv         หน้าที่ใช้เทียบ อยู่ใน git — มีไฟล์นี้แล้วจะไม่เลือกหน้าใหม่
  corpus-v2/raw/<doc>.pdf               ใช้ทำภาพหน้า ไม่อยู่ใน git ถ้าไม่มี สคริปต์โหลดจาก source_url
                                        ใน manifest แล้วเทียบ sha256 (ภาพ 36+12 หน้าอยู่ใน git แล้ว ไม่ต้องทำใหม่)
  tools/u2_messy.py                     is_broken() ใช้ตอนเลือกหน้า clean เท่านั้น
  tesseract (brew install tesseract tesseract-lang), Ollama + scb10x/typhoon-ocr1.5-3b,
  ANTHROPIC_API_KEY สำหรับ claude:<model>, PAXA_API_KEY สำหรับ paxa — ตัวไหนไม่มีก็ข้ามตัวนั้น

ทุกตัวได้ภาพหน้าเดียวกัน (ด้านยาว ~1800px) ยกเว้น pdftotext ที่อ่านชั้นข้อความในไฟล์
ผลแต่ละหน้าเก็บไว้ใน <root>/ocr-bench/out/<extractor>/ รันซ้ำแล้วข้ามของที่ทำแล้ว (Claude ไม่จ่ายซ้ำ)
หน้าที่พัง (error หรือ typhoon เกิน 300 วินาที) จดไว้ใน results.json เป็น "failed" รันซ้ำจะลองใหม่ด้วยค่าเดิม

หน้าแบ่งสามกลุ่ม (คอลัมน์ group ใน pages.tsv):
  bad    30 หน้า เลือกรอบแรกด้วยตัววัด marks แบบเก่า (< 8) ซึ่งนับสระ/วรรณยุกต์ได้แค่ 7 จาก 16 ตัว
         ผลคือปนกันสามแบบ: หน้าที่ pdftotext ทำวรรณยุกต์หาย/ซ่อน, แผนผังตัวเล็ก, ตารางที่มีวรรณยุกต์น้อยเอง
  good   6 หน้า เลือกด้วยตัววัดเก่า (>= 20) กลายเป็นหน้าที่ pdftotext เขียนเครื่องหมายซ้ำทุกตัว ไม่ใช่หน้าสะอาด
         36 หน้านี้ไม่เลือกใหม่ เพราะผลที่รันแล้ว (และจ่ายเงินแล้ว) ผูกกับหน้าชุดนี้ marks_v1() เก็บไว้ให้เลือกซ้ำได้
  clean  หน้าที่ชั้นข้อความเกือบถูกทั้งหมด ใช้ pdftotext เป็นเฉลย กลุ่มเดียวที่รู้คำตอบ ดู select_clean()
         เฉลยมีที่ผิดที่เทียบกับภาพแล้วอยู่ไม่กี่ตัว จดไว้ใน KEY_FIXES ตารางยังใช้เฉลยเดิม คำอธิบายใต้ตาราง
         บอกว่าผิดกี่ตัว และ cer ของแต่ละตัวถ้าเทียบกับเฉลยที่แก้แล้ว

วัด:
  fffd       ตัว U+FFFD (อ่านไม่ออก) — ยิ่งน้อยยิ่งดี ตัวอ่านจากภาพไม่เคยเขียนตัวนี้ จึงวัดแค่ pdftotext
  marks      สระบน/ล่าง วรรณยุกต์ ไม้ไต่คู้ การันต์ นิคหิต (16 ตัว) ต่ออักษรไทยที่ไม่ใช่เครื่องหมาย 100 ตัว
             ข้อความ pdftotext ของ 12 หน้า clean ได้ 21.1-27.2 ต่ำกว่านี้มากคือเครื่องหมายหาย สูงกว่ามากคือซ้ำ
             ตารางกับรายชื่อมีเครื่องหมายน้อยเองโดยธรรมชาติ
  dict       สัดส่วนคำไทยที่อยู่ในพจนานุกรม PyThaiNLP — จับได้แค่ตัวอักษรเละ ข้อความสลับลำดับ/วนซ้ำก็ได้คะแนนสูง
  num        ตัวเลขใน pdftotext (3 หลักขึ้นไป หรือมีจุลภาค/จุดทศนิยม) เจอในผลกี่ตัว เก็บ num_ref กับ num_found
             ต่อหน้า ตารางรวมทั้งกลุ่มก่อนหาร (pooled) ไม่เฉลี่ยเปอร์เซ็นต์รายหน้า ตัวเลขที่แต่งเพิ่มไม่โดนหัก
  cer        (clean เท่านั้น) character error rate = edit distance ระหว่างผลกับข้อความ pdftotext
             หารด้วยความยาวข้อความ pdftotext หลังผ่าน plain() (ตัด HTML, norm()) แล้ว bare() ตัดแท็กซ่อน
             #MARKER:..., Markdown (- + * ต้นบรรทัดที่ตามด้วยช่องว่างหรือขึ้นบรรทัดใหม่, # * _ | `)
             และช่องว่างทุกชนิด
             เก็บ edits, ref_chars, out_chars ต่อหน้า — "ผิด X ตัวต่อ 100 ตัว"
ตัวเลขพวกนี้จับ "ไทยไหลลื่นแต่แต่งขึ้นเอง" บนหน้า bad/good ไม่ได้ ต้องเปิด view.html อ่านเทียบกับภาพเอง
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import html
import json
import os
import re
import shutil
import statistics
import subprocess
import sys
import time
import unicodedata
import urllib.error
import urllib.request
import zipfile
from pathlib import Path

import numpy as np

ap = argparse.ArgumentParser()
ap.add_argument("root")
ap.add_argument("--extractors", default="pdftotext,tesseract,typhoon",
                help="คั่นด้วยจุลภาค: pdftotext, tesseract, typhoon, claude:<model>, paxa")
ap.add_argument("--bad", type=int, default=30, help="จำนวนหน้าที่พังที่สุด (ใช้ตอนไม่มี pages.tsv)")
ap.add_argument("--good", type=int, default=6, help="หน้าเครื่องหมายเยอะ (ใช้ตอนไม่มี pages.tsv)")
ap.add_argument("--clean", type=int, default=12, help="หน้าที่ชั้นข้อความเกือบถูกทั้งหมด ใช้ pdftotext เป็นเฉลย")
ap.add_argument("--groups", default="", help="คั่นด้วยจุลภาค รันตามลำดับนี้ เช่น clean,bad (ว่าง = ทุกกลุ่ม)")
ap.add_argument("--remeasure", action="store_true",
                help="วัดใหม่จากไฟล์ใน out/ ทุกไฟล์ ไม่เรียกตัวสกัด เก็บ secs/tokens เดิม")
a = ap.parse_args()

ROOT = Path(a.root)
BENCH = ROOT / "ocr-bench"
IMG, OUT, PDF = BENCH / "img", BENCH / "out", ROOT / "raw"
UA = "fde-101-corpus-fetch (research; one request per second)"
DOCS = {d["id"]: d for d in json.loads((ROOT / "manifest.json").read_text())["docs"]}
NUM = re.compile(r"\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+\.\d+|\d{3,}")
LETTER = re.compile("[\u0e01-\u0e30\u0e32\u0e33\u0e40-\u0e46]")  # พยัญชนะ + สระที่กินที่ (เหมือน u2_messy)
MARK = re.compile("[\u0e31\u0e34-\u0e3a\u0e47-\u0e4e]")          # 16 เครื่องหมายบน/ล่าง
GROUPS = ("bad", "good", "clean")
PRICE_PER_M = {"claude-opus-5-5": (4.0, 20.0), "claude-haiku-5-5": (0.10, 0.50)}  # $ ต่อล้านโทเคน (เข้า, ออก) ณ 2026-12


def page_text(doc, p):
    return (ROOT / "pages" / doc / f"p{p:04d}.txt").read_text(encoding="utf-8")


def norm(t):
    """ํ + า -> ำ  pdftotext เขียน ำ เป็นสองตัว หน้าตาเหมือนกันแต่ค้นหา/เทียบพจนานุกรมไม่เจอ"""
    return unicodedata.normalize("NFC", t.replace("\u0e4d\u0e32", "\u0e33"))


def thai_marks(t):
    """เครื่องหมาย 16 ตัว (U+0E31, U+0E34-0E3A, U+0E47-0E4E) ต่ออักษรไทยที่ไม่ใช่เครื่องหมาย 100 ตัว"""
    base = len(LETTER.findall(t))
    return 100 * len(MARK.findall(t)) / base if base else None


def marks_v1(t):
    """ตัววัดเดิมที่ใช้เลือก 36 หน้า bad/good — unicodedata.combining() นับได้แค่ ุ ู ฺ ่ ้ ๊ ๋ (7 จาก 16)
    เก็บไว้ให้ select() เลือกชุดเดิมได้เมื่อไม่มี pages.tsv ห้ามเอาไปวัดผล"""
    th = [c for c in t if "฀" <= c <= "๿"]
    base = sum(1 for c in th if not unicodedata.combining(c))
    return 100 * (len(th) - base) / base if base else None


# ---- 1. เลือกหน้า (ตายตัว รันซ้ำได้ชุดเดิม) ----
def spread(pool, n):
    """pool เรียงแล้ว (key, doc, page) เอาตามลำดับ อย่างมาก 2 หน้าต่อบริษัท ไม่งั้นได้บริษัทเดียวทั้งชุด"""
    out, per = [], {}
    for _, did, p in pool:
        co = DOCS[did]["ticker"]
        if per.get(co, 0) < 2:
            out.append((did, p))
            per[co] = per.get(co, 0) + 1
        if len(out) == n:
            break
    return out


def select_bad_good():
    """รอบแรก (ตัววัดเก่า): หน้าไทยที่มีอักษรไทย >= 1500 ตัว แล้วเอา marks_v1 ต่ำสุด/สูงสุด"""
    cand = []
    for did, d in DOCS.items():
        if d["lang"] != "th":
            continue
        for p in range(1, d["pages"] + 1):
            t = page_text(did, p)
            # รอบแรกไม่กรองตรงนี้ แล้วได้แต่หน้าแผนผังองค์กร — วัดชนิดหน้า ไม่ได้วัดการสกัด
            if sum(1 for c in t if "\u0e00" <= c <= "\u0e7f") < 1500:
                continue
            cand.append((marks_v1(norm(t)), did, p))
    cand.sort()
    bad = [(d, p, "bad") for d, p in spread([c for c in cand if c[0] < 8], a.bad)]
    good = [(d, p, "good") for d, p in spread([c for c in cand[::-1] if c[0] >= 20], a.good)]
    return bad + good


# ดูภาพทุกหน้าที่ผ่านเกณฑ์แล้ว หน้าพวกนี้ไม่ใช่ร้อยแก้วล้วน ตัดทิ้ง ให้ตัวถัดไปขึ้นมาแทน
NOT_PROSE = {"osp-2025-th-p0241": "ตารางท้ายหน้า",
             "cpn-2025-th-p0066": "แผนภาพ Risk Management Process ครึ่งบน",
             "osp-2025-th-p0136": "ช่องแบบฟอร์ม 'ลิงก์... :' ชิดขวา ลำดับการอ่านไม่ชัด"}
GAP = re.compile(r"\S {3,}\S")


def one_column(t):
    """ร้อยแก้วคอลัมน์เดียว ดูจากข้อความ pdftotext -layout:
    บรรทัดยาว (อักษรไทย >= 30) มีอย่างน้อย 20 บรรทัด, บรรทัดที่มีอักษรไทยแต่ "แปลก" ไม่เกิน 3
    (แปลก = มีช่องว่าง 3 ตัวขึ้นไปกลางบรรทัด แบบคอลัมน์คู่/ตาราง หรือเยื้องขวาเกินขอบซ้ายปกติ 15 ตัว
    แบบช่องกรอกชิดขวา; ขอบซ้ายปกติ = มัธยฐานการเยื้องของบรรทัดยาว) และตัวเลขไม่เกิน 2% ของตัวอักษร"""
    lines = [l.rstrip() for l in t.splitlines() if LETTER.search(l)]
    long_ = [len(l) - len(l.lstrip()) for l in lines if len(LETTER.findall(l)) >= 30]
    if len(long_) < 20:
        return False
    left = statistics.median(long_)
    odd = sum(1 for l in lines if GAP.search(l.strip()) or len(l) - len(l.lstrip()) > left + 15)
    chars = [c for c in t if not c.isspace()]
    return odd <= 3 and sum(c.isdigit() for c in chars) <= 0.02 * len(chars)


def select_clean(have, n):
    """หน้าที่ชั้นข้อความถูก: รายงานไทยที่มี PDF อยู่ใน raw/ แล้ว (ไม่โหลดเพิ่ม), อักษรไทย >= 1500,
    is_broken() ของ u2_messy บอกว่าไม่พัง, one_column() ผ่าน, ไม่อยู่ใน NOT_PROSE
    เรียงตาม sha256 ของชื่อหน้า (เหมือนสุ่ม แต่ได้ลำดับเดิมทุกครั้ง) แล้วเอาอย่างมาก 2 หน้าต่อบริษัท"""
    try:
        from u2_messy import is_broken
    except ImportError as e:
        sys.exit(f"เลือกหน้า clean ต้องใช้ is_broken() จาก tools/u2_messy.py แต่ import ไม่ได้: {e}")
    cand = []
    for did, d in DOCS.items():
        if d["lang"] != "th" or not (PDF / f"{did}.pdf").exists():
            continue
        for p in range(1, d["pages"] + 1):
            key = f"{did}-p{p:04d}"
            if (did, p) in have or key in NOT_PROSE:
                continue
            t = page_text(did, p)
            if len(LETTER.findall(t)) >= 1500 and not is_broken(t) and one_column(t):
                cand.append((hashlib.sha256(key.encode()).hexdigest(), did, p))
    out = spread(sorted(cand), n)
    cos = {DOCS[d]["ticker"] for d, _ in out}
    if len(out) < n or len(cos) < 6:
        sys.exit(f"หน้า clean ได้ {len(out)} หน้า {len(cos)} บริษัท (ต้องการ {n} หน้า อย่างน้อย 6 บริษัท)"
                 f" — ต้องมี PDF ใน {PDF} มากกว่านี้ (python3 tools/fetch.py corpus-v2)")
    print(f"เลือกหน้า clean {len(out)} หน้า จาก {len(cand)} หน้าที่ผ่านเกณฑ์ — เปิดดูภาพ img/ ทุกหน้า"
          " หน้าไหนไม่ใช่ร้อยแก้วล้วน ใส่ใน NOT_PROSE ลบแถว clean ใน pages.tsv แล้วรันใหม่")
    return out


def select():
    f = BENCH / "pages.tsv"
    if f.exists():
        rows = [(l.split("\t")[0], int(l.split("\t")[1]), l.split("\t")[2].strip())
                for l in f.read_text().splitlines()[1:]]
    else:
        rows = select_bad_good()
        BENCH.mkdir(parents=True, exist_ok=True)
        f.write_text("doc\tpage\tgroup\n" + "".join(f"{d}\t{p}\t{g}\n" for d, p, g in rows))
    if not any(g == "clean" for _, _, g in rows):  # ต่อท้าย ไม่แตะแถวเดิม
        clean = select_clean({(d, p) for d, p, _ in rows}, a.clean)
        with f.open("a") as fh:
            fh.write("".join(f"{d}\t{p}\tclean\n" for d, p in clean))
        rows += [(d, p, "clean") for d, p in clean]
    return rows


# ---- 2. PDF กับภาพหน้า: โหลด zip ใหม่ เทียบ sha256 กับ manifest แล้วเก็บ PDF ไว้จนกว่าจะลบเอง ----
def pdf_for(did):
    pdf = PDF / f"{did}.pdf"
    if pdf.exists():
        return pdf
    PDF.mkdir(parents=True, exist_ok=True)
    zf = PDF / f"{did}.zip"
    req = urllib.request.Request(DOCS[did]["source_url"], headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=300) as r, open(zf, "wb") as out:
        shutil.copyfileobj(r, out)
    got = hashlib.sha256(zf.read_bytes()).hexdigest()
    if got != DOCS[did]["sha256"]:
        sys.exit(f"{did}: sha256 ไม่ตรง manifest — ไฟล์ต้นทางเปลี่ยน หยุดก่อน")
    with zipfile.ZipFile(zf) as z:
        big = max((m for m in z.infolist() if m.filename.lower().endswith(".pdf")),
                  key=lambda m: m.file_size)
        with z.open(big) as s, open(pdf, "wb") as out:
            shutil.copyfileobj(s, out)
    zf.unlink()
    time.sleep(1)
    return pdf


def image_for(did, p):
    png = IMG / f"{did}-p{p:04d}.png"
    if not png.exists():
        IMG.mkdir(parents=True, exist_ok=True)
        subprocess.run(["pdftoppm", "-f", str(p), "-l", str(p), "-png", "-singlefile",
                        "-scale-to", "1800", str(pdf_for(did)), str(png.with_suffix(""))],
                       check=True)
    return png


# ---- 3. ตัวสกัด: รับ (doc, page) คืนข้อความ ----
# Typhoon OCR 1.5 ต้องใช้ prompt ของมันเองถึงจะทำงานถูก tools/typhoon_prompt.txt คือ
# PROMPTS_SYS["v1.5"] จาก typhoon-ocr 0.4.1 (typhoon_ocr/ocr_utils.py, figure_language="Thai")
# © SCB 10X, Apache-2.0 — github.com/scb-10x/typhoon-ocr
TYPHOON_PROMPT = Path(__file__).with_name("typhoon_prompt.txt")
OCR_PROMPT = ("Extract all text from this page image exactly as written, in reading order. "
              "Return clean Markdown only, no explanation. Render tables as HTML <table>. "
              "Do not translate, summarize or fix the text.")


def x_pdftotext(did, p):
    return page_text(did, p)


def x_tesseract(did, p):
    r = subprocess.run(["tesseract", str(image_for(did, p)), "-", "-l", "tha+eng", "--psm", "3"],
                       capture_output=True, text=True, check=True)
    return r.stdout


def x_typhoon(did, p):
    body = {"model": os.environ.get("TYPHOON_MODEL", "scb10x/typhoon-ocr1.5-3b"),
            "stream": False,
            "messages": [{"role": "user", "content": TYPHOON_PROMPT.read_text(encoding="utf-8"),
                          "images": [base64.b64encode(image_for(did, p).read_bytes()).decode()]}],
            # ค่าที่ model card แนะนำ: temperature 0.1, top_p 0.6, repetition penalty 1.1
            "options": {"temperature": 0.1, "top_p": 0.6, "repeat_penalty": 1.1,
                        "num_predict": 4096, "num_ctx": 16384}}
    req = urllib.request.Request("http://localhost:11434/api/chat", json.dumps(body).encode(),
                                 {"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=300) as r:  # หน้าที่วนซ้ำไม่จบ = พัง ไม่ใช่รอ 4 ชั่วโมง
        return json.load(r)["message"]["content"]


def x_claude(model):
    def run(did, p):
        import anthropic  # import ตอนใช้ ไม่มี key ก็ยังรันตัวอื่นได้
        msg = anthropic.Anthropic().messages.create(
            model=model, max_tokens=16000,
            messages=[{"role": "user", "content": [
                {"type": "image", "source": {"type": "base64", "media_type": "image/png",
                 "data": base64.b64encode(image_for(did, p).read_bytes()).decode()}},
                {"type": "text", "text": OCR_PROMPT}]}])
        usage = {"in": msg.usage.input_tokens, "out": msg.usage.output_tokens}
        return "".join(b.text for b in msg.content if b.type == "text"), usage
    return run


class OutOfCredits(Exception):
    pass


def x_paxa(did, p):
    """Paxa Labs OCR (paxa-ocr-lite-v1, 6.5 credits/หน้า) ส่งภาพหน้าเดียวกับตัวอื่น ให้เทียบกันแฟร์
    docs: paxalabs.com/docs/api/ocr · free tier 10 req/min จึงเว้น 7 วินาทีต่อหน้า"""
    time.sleep(7)
    body = {"model": os.environ.get("PAXA_OCR_MODEL", "paxa-ocr-lite-v1"), "output": "markdown",
            "document": base64.b64encode(image_for(did, p).read_bytes()).decode()}
    req = urllib.request.Request("https://api.paxalabs.com/v1/ocr", json.dumps(body).encode(),
                                 {"Content-Type": "application/json", "User-Agent": "fde-101-ocr-bench",
                                  "Authorization": f"Bearer {os.environ['PAXA_API_KEY']}"})
    t0 = time.time()
    try:
        with urllib.request.urlopen(req, timeout=300) as r:
            j = json.load(r)
    except urllib.error.HTTPError as e:
        if e.code == 402:  # insufficient_credits: หยุดทั้งชุด ไม่ใช่พังทีละหน้า
            raise OutOfCredits(e.read().decode(errors="replace")[:200])
        raise RuntimeError(f"HTTP {e.code}: {e.read().decode(errors='replace')[:300]}")
    return "\n\n".join(pg.get("markdown", "") for pg in j["pages"]), {"credits": j["usage"]["credits"],
                                                                "api_secs": round(time.time() - t0, 1)}


def extractor(name):
    if name.startswith("claude:"):
        if not os.environ.get("ANTHROPIC_API_KEY"):
            return None, "ไม่มี ANTHROPIC_API_KEY"
        return x_claude(name.split(":", 1)[1]), None
    if name == "paxa":
        return (x_paxa, None) if os.environ.get("PAXA_API_KEY") else (None, "ไม่มี PAXA_API_KEY")
    if name == "tesseract" and not shutil.which("tesseract"):
        return None, "ไม่มี tesseract (brew install tesseract tesseract-lang)"
    if name == "typhoon" and not TYPHOON_PROMPT.exists():
        return None, f"ไม่มี {TYPHOON_PROMPT.name}"
    return {"pdftotext": x_pdftotext, "tesseract": x_tesseract, "typhoon": x_typhoon}[name], None


# ---- 4. วัด ----
def plain(t):
    t = re.sub(r"<[^>]+>", " ", t)  # ตาราง HTML / <figure> -> ข้อความล้วน
    return norm(html.unescape(t))


def bare(t):
    """สำหรับ cer: plain() แล้วตัดสิ่งที่ไม่ใช่การอ่าน ทั้งสองฝั่ง: แท็ก #MARKER:... ที่ฟอร์ม One Report
    ซ่อนไว้ในชั้นข้อความ (ไม่มีบนภาพ 10 จาก 12 หน้า clean มี), - + * ต้นบรรทัดที่ตามด้วยช่องว่าง
    หรือขึ้นบรรทัดใหม่ (ช่องว่างที่ตามมานับขึ้นบรรทัดด้วย ขีดที่อยู่บรรทัดเดียวโดดๆ จึงหายทั้งสองฝั่ง), # * _ | `
    ของ Markdown ที่ prompt ขอ, และช่องว่างทุกชนิด"""
    t = re.sub(r"#MARKER:[A-Z0-9_]+", "", plain(t))
    t = re.sub(r"(?m)^\s*[-+*]\s", "", t)
    return re.sub(r"[\s#*_|`]", "", t)


# ที่ผิดในเฉลยของหน้า clean ที่เปิดภาพ PDF ดูแล้ว (หน้า, ข้อความหลัง bare() ในเฉลย, ที่เห็นบนภาพ, ทำไม)
# ตัวอ่านจากภาพที่อ่านถูกโดนนับผิดตรงนี้ ตารางไม่ใช้ค่านี้ ใช้แค่บอกในคำอธิบายใต้ตารางว่าเฉลยผิดกี่ตัว
KEY_FIXES = [
    ("mtc-2025-th-p0174", "6.ส่วนที่2การกำกับดูแลกิจการ169", "ส่วนที่2การกำกับดูแลกิจการ169",
     "เลขข้อ '6.' ซ่อนท้ายหน้า ไม่มีบนภาพ"),
    ("cpall-2025-th-p0246", "5.ส่วนที่2การกำกับดูแลกิจการ241", "ส่วนที่2การกำกับดูแลกิจการ241",
     "เลขข้อ '5.' ซ่อนท้ายหน้า ไม่มีบนภาพ"),
    ("tcap-2025-th-p0048", "ประจำำ\ufffdปีี", "ประจำปี", "หัวกระดาษ 'ประจำำ �ปี ี' บนภาพคือ 'ประจำปี'"),
    ("tcap-2025-th-p0491", "ประจำำ\ufffdปีี", "ประจำปี", "หัวกระดาษ 'ประจำำ �ปี ี' บนภาพคือ 'ประจำปี'"),
    ("cpn-2025-th-p0086", "กลยุุทธ์", "กลยุทธ์", "สระ ุ ซ้ำใน 'กลยุุทธ์' 2 ที่ บนภาพมีตัวเดียว"),
]


def key_fixed(key, r):
    """r = bare(เฉลย) ของหน้า key แก้ตาม KEY_FIXES ถ้าหาข้อความผิดไม่เจอ หยุด (เฉลยเปลี่ยนไปแล้ว)"""
    for k, wrong, right, _ in KEY_FIXES:
        if k == key:
            if wrong not in r:
                sys.exit(f"KEY_FIXES: ไม่เจอ {wrong!r} ใน {key} — ข้อความ pdftotext เปลี่ยนไป ตรวจใหม่")
            r = r.replace(wrong, right)
    return r


def edits(a, b):
    """edit distance (Levenshtein): แทน ลบ หรือเพิ่มตัวอักษร ครั้งละ 1
    ทำทีละแถวของ a; ในแถว ค่าแทน/ลบคิดพร้อมกันทั้งแถว ส่วนค่าเพิ่ม (ซ้ายไปขวา) ใช้ minimum.accumulate"""
    if not a or not b:
        return len(a) + len(b)
    y = np.frombuffer(b.encode("utf-32-le"), dtype=np.uint32)
    j = np.arange(len(b) + 1)
    row = j.copy()
    for i, c in enumerate(a, 1):
        cur = np.empty_like(row)
        cur[0] = i
        cur[1:] = np.minimum(row[:-1] + (y != ord(c)), row[1:] + 1)
        row = np.minimum.accumulate(cur - j) + j
    return int(row[-1])


_words = None


def dict_rate(t):
    global _words
    from pythainlp.corpus import thai_words
    from pythainlp.tokenize import word_tokenize
    _words = _words or thai_words()
    toks = [w for run in re.findall(r"[฀-๿]+", t)
            for w in word_tokenize(run, engine="newmm") if len(w.strip()) > 1]
    chars = sum(len(w) for w in toks)
    return 100 * sum(len(w) for w in toks if w in _words) / chars if chars else None


def measure(text, ref, grp):
    """text = ผลของตัวสกัด, ref = ข้อความ pdftotext ของหน้าเดียวกัน"""
    t = plain(text)
    ref_nums = set(n.replace(",", "") for n in NUM.findall(ref))
    nums = set(n.replace(",", "") for n in NUM.findall(t))
    mk, dr = thai_marks(t), dict_rate(t)
    m = {"fffd": t.count("�"),
         "marks": round(mk, 1) if mk is not None else None,
         "dict": round(dr, 1) if dr is not None else None,
         "num_ref": len(ref_nums), "num_found": len(ref_nums & nums)}
    if grp == "clean":
        r, o = bare(ref), bare(text)
        e = edits(r, o)
        m.update(cer=round(100 * e / len(r), 2), edits=e, ref_chars=len(r), out_chars=len(o))
    return m


def entry(grp, text, did, p, secs, usage):
    return {"group": grp, **measure(text, page_text(did, p), grp), "secs": round(secs, 1),
            **({"tokens": usage} if usage else {})}


def remeasure(rows, res):
    """วัดใหม่ทุกไฟล์ที่บันทึกไว้ ใช้ secs กับ tokens เดิม ไม่เรียกตัวสกัด"""
    grp_of = {f"{d}-p{p:04d}": g for d, p, g in rows}
    for name, by in res.items():
        for key, old in by.items():
            if "failed" in old:
                continue
            if key not in grp_of:
                sys.exit(f"{name} {key}: อยู่ใน results.json แต่ไม่อยู่ใน pages.tsv")
            did, p = key.rsplit("-p", 1)
            text = (OUT / name.replace(":", "_") / f"{key}.txt").read_text(encoding="utf-8")
            by[key] = entry(grp_of[key], text, did, int(p), old["secs"], old.get("tokens"))
        print(f"  วัดใหม่ {name}: {len(by)} หน้า")


def main():
    rows = select()
    res_f = BENCH / "results.json"
    res = json.loads(res_f.read_text()) if res_f.exists() else {}
    save = lambda: res_f.write_text(json.dumps(res, ensure_ascii=False, indent=1))
    if a.remeasure:
        remeasure(rows, res)
        save()
        return report(rows, res)
    have = list(dict.fromkeys(g for _, _, g in rows))
    groups = [g.strip() for g in a.groups.split(",") if g.strip()] or have
    if set(groups) - set(have):
        sys.exit(f"ไม่มีกลุ่ม {sorted(set(groups) - set(have))} ใน pages.tsv (มี {have})")
    todo = [r for g in groups for r in rows if r[2] == g]
    names = [n.strip() for n in a.extractors.split(",") if n.strip()]
    for name in names:
        fn, why = extractor(name)
        if not fn:
            print(f"ข้าม {name}: {why}")
            continue
        odir = OUT / name.replace(":", "_")
        odir.mkdir(parents=True, exist_ok=True)
        for i, (did, p, grp) in enumerate(todo, 1):
            key = f"{did}-p{p:04d}"
            f = odir / f"{key}.txt"
            if f.exists() and "failed" not in res.get(name, {}).get(key, {"failed": 1}):
                continue
            t0, usage = time.time(), None
            try:
                out = fn(did, p)
                if isinstance(out, tuple):
                    out, usage = out
            except OutOfCredits as e:
                print(f"  {name}: เครดิตหมดที่ [{i}/{len(todo)}] หยุด {name} — {e}")
                break
            except Exception as e:  # หน้าเดียวพังไม่หยุดทั้งชุด แต่จดไว้ในผลด้วย
                print(f"  {name} {key}: พัง — {type(e).__name__}: {e}")
                res.setdefault(name, {})[key] = {"group": grp, "failed": f"{type(e).__name__}: {e}"[:200],
                                                 "secs": round(time.time() - t0, 1)}
                save()
                continue
            f.write_text(out, encoding="utf-8")
            # paxa เว้น 7 วินาทีกัน rate limit ก่อนเรียก: เวลาต่อหน้าใช้เวลาเรียก API จริง ไม่นับที่เว้น
            secs = usage["api_secs"] if usage and "api_secs" in usage else time.time() - t0
            res.setdefault(name, {})[key] = entry(grp, out, did, p, secs, usage)
            save()
            print(f"  {name} [{i}/{len(todo)}] {key} {res[name][key]}")
    report(rows, res)


def report(rows, res):
    def avg(vals):
        v = [x for x in vals if x is not None]
        return round(sum(v) / len(v), 1) if v else "-"

    def pooled(top, bottom, digits=1):
        return f"{100 * top / bottom:.{digits}f} ({top}/{bottom})" if bottom else "-"
    lines = ["| extractor | group | n | failed | fffd | marks/100 | dict % | num kept % | cer % "
             "| s/page median | s/page mean |",
             "|---|---|---|---|---|---|---|---|---|---|---|"]
    for name, by in res.items():
        for grp in GROUPS:
            m = [v for v in by.values() if v["group"] == grp and "failed" not in v]
            bad = sum(1 for v in by.values() if v["group"] == grp and "failed" in v)
            if not m and not bad:
                continue
            secs = [x["secs"] for x in m]
            cer = (pooled(sum(x["edits"] for x in m), sum(x["ref_chars"] for x in m), 2)
                   if grp == "clean" else "-")
            lines.append(f"| {name} | {grp} | {len(m)} | {bad} | {avg([x['fffd'] for x in m])} | "
                         f"{avg([x['marks'] for x in m])} | {avg([x['dict'] for x in m])} | "
                         f"{pooled(sum(x['num_found'] for x in m), sum(x['num_ref'] for x in m))} | {cer} | "
                         f"{round(statistics.median(secs), 1) if secs else '-'} | {avg(secs)} |")
    table = "\n".join(lines)
    n_of = {g: sum(1 for r in rows if r[2] == g) for g in GROUPS}
    cos = sorted({DOCS[d]["ticker"] for d, _, g in rows if g == "clean"})
    slow = [(k, v["secs"]) for k, v in res.get("typhoon", {}).items()
            if v["group"] in ("bad", "good") and v["secs"] > 300 and "failed" not in v]
    cm = [v["marks"] for v in res.get("pdftotext", {}).values() if v["group"] == "clean"]
    clean_marks = f"{min(cm)}-{max(cm)}" if cm else "(ยังไม่ได้รัน)"
    # เฉลยผิดกี่ตัว และ cer ถ้าเทียบกับเฉลยที่แก้ตาม KEY_FIXES (คำนวณใหม่เฉพาะหน้าที่มีที่ผิด)
    fix_keys = list(dict.fromkeys(k for k, *_ in KEY_FIXES))
    ref = {k: bare(page_text(k.rsplit("-p", 1)[0], int(k.rsplit("-p", 1)[1]))) for k in fix_keys}
    fixed = {k: key_fixed(k, ref[k]) for k in fix_keys}
    key_errs = sum(edits(ref[k], fixed[k]) for k in fix_keys)
    ref_total = sum(v["ref_chars"] for v in res.get("pdftotext", {}).values() if v["group"] == "clean")
    vs_fixed = []
    for name, by in res.items():
        m = {k: v for k, v in by.items() if v["group"] == "clean" and "failed" not in v}
        if name == "pdftotext" or not m:
            continue
        e, c = sum(v["edits"] for v in m.values()), sum(v["ref_chars"] for v in m.values())
        for k in fix_keys:
            if k in m:
                o = bare((OUT / name.replace(":", "_") / f"{k}.txt").read_text(encoding="utf-8"))
                e += edits(fixed[k], o) - m[k]["edits"]
                c += len(fixed[k]) - m[k]["ref_chars"]
        vs_fixed.append(f"{name} {100 * e / c:.2f} ({e}/{c})")
    floor = f"{100 * key_errs / ref_total:.2f}" if ref_total else "-"
    # ตัวที่รันไม่ครบกลุ่ม (เช่น paxa ที่เครดิตหมด): บอกไว้ใต้ตาราง จะได้ไม่มีใครเอาแถว n น้อยไปเทียบกับแถวที่ครบ
    part = [f"{name} {g} {sum(1 for v in by.values() if v['group'] == g)}/{n_of[g]}"
            for name, by in res.items() for g in GROUPS
            if sum(1 for v in by.values() if v["group"] == g) < n_of[g]]
    partial = ((f"- รันไม่ครบกลุ่ม (หน้าที่รัน/หน้าทั้งกลุ่ม): {', '.join(part)} "
                f"แถวที่ n ไม่ครบเทียบกับแถวอื่นของกลุ่มเดียวกันไม่ได้"
                + (" paxa รันเท่าที่เครดิตมี" if any(x.startswith("paxa ") for x in part) else "") + "\n")
               if part else "")
    # ค่าต่อหน้า: Claude คิดจากโทเคนที่จดไว้ คูณราคา list, paxa คิดเป็นเครดิต (ไม่ได้อยู่ในตาราง เพราะตัวที่รันในเครื่องไม่มีค่านี้)
    cost = []
    for name, by in res.items():
        price = PRICE_PER_M.get(name.split(":", 1)[-1])
        for g in GROUPS:
            m = [v for v in by.values() if v["group"] == g and "failed" not in v and v.get("tokens")]
            if m and price:
                usd = sum(v["tokens"]["in"] * price[0] + v["tokens"]["out"] * price[1] for v in m) / 1e6
                cost.append(f"{name} {g} ${usd / len(m):.4f}")
            elif m and name == "paxa":
                cost.append(f"paxa {g} {sum(v['tokens']['credits'] for v in m) / len(m):g} เครดิต")
    costs = (f"- ค่าต่อหน้า เฉลี่ยต่อกลุ่ม: {', '.join(cost)} Claude คิดจากโทเคนที่ใช้จริง (รวมโทเคนที่โมเดลใช้คิด) "
             f"คูณราคาต่อล้านโทเคน ณ 2026-12: "
             + ", ".join(f"{k} ${a:g} เข้า ${b:g} ออก" for k, (a, b) in PRICE_PER_M.items())
             + " ส่วน paxa หน้าราคาของ Paxa เขียนว่า 6.5 เครดิตต่อหน้า ราว ฿0.21\n" if cost else "")
    legend = f"""
กลุ่ม (pages.tsv):
- bad ({n_of['bad']} หน้า) กับ good ({n_of['good']} หน้า): เลือกรอบแรกจากหน้าไทยที่มีอักษรไทย >= 1500 ตัว อย่างมาก 2 หน้าต่อบริษัท ด้วยตัววัด marks แบบเก่าที่นับเครื่องหมายได้แค่ 7 จาก 16 ตัว (bad = ต่ำกว่า 8, good = 20 ขึ้นไป) ไม่เลือกใหม่เพราะผลที่รันแล้วผูกกับหน้าชุดนี้ ผลคือ bad ปนกันสามแบบ (pdftotext ทำวรรณยุกต์หาย/ซ่อน, แผนผังตัวเล็ก, ตารางที่มีวรรณยุกต์น้อยเอง) ส่วน good คือหน้าที่ pdftotext เขียนเครื่องหมายซ้ำทุกตัว ไม่ใช่หน้าสะอาด สองกลุ่มนี้ไม่มีเฉลย
- clean ({n_of['clean']} หน้า {len(cos)} บริษัท: {', '.join(cos)}): หน้าที่ชั้นข้อความเกือบถูกทั้งหมด pdftotext จึงเป็นเฉลย (cer ของ pdftotext = 0 โดยนิยาม แต่เฉลยเองมีที่ผิดอยู่บ้าง ดูข้อสุดท้าย) เลือกจากรายงานไทยที่มี PDF ในเครื่อง อักษรไทย >= 1500 ตัว ไม่พังตาม is_broken() ของ tools/u2_messy.py เป็นร้อยแก้วคอลัมน์เดียวตาม one_column() ใน tools/ocr_bench.py เรียงตาม sha256 ของชื่อหน้า อย่างมาก 2 หน้าต่อบริษัท แล้วเปิดดูภาพทุกหน้า ตัดทิ้ง {len(NOT_PROSE)} หน้าที่ไม่ใช่ร้อยแก้วล้วน ({', '.join(f'{k}: {v}' for k, v in NOT_PROSE.items())})

คอลัมน์:
- n = หน้าที่ได้ผล, failed = หน้าที่พัง (error หรือเกิน 300 วินาที) ไม่นับในคอลัมน์อื่น
- fffd = ตัว U+FFFD (อ่านไม่ออก) เฉลี่ยต่อหน้า ตัวอ่านจากภาพไม่เคยเขียนตัวนี้
- marks/100 = สระบน/ล่าง วรรณยุกต์ ไม้ไต่คู้ การันต์ นิคหิต (16 ตัว) ต่ออักษรไทยอื่น 100 ตัว เฉลี่ยต่อหน้า ข้อความ pdftotext ของหน้า clean ได้ {clean_marks} ตารางและรายชื่อได้น้อยกว่าเอง
- dict % = สัดส่วนคำไทยที่อยู่ในพจนานุกรม PyThaiNLP เฉลี่ยต่อหน้า จับได้แค่ตัวอักษรเละ ข้อความสลับลำดับหรือวนซ้ำก็ได้สูง
- num kept % = ตัวเลขในข้อความ pdftotext (3 หลักขึ้นไป หรือมีจุลภาค/จุด) ที่เจอในผล รวมทั้งกลุ่มแล้วหาร (เจอ/ทั้งหมด) ตัวเลขที่แต่งเพิ่มไม่โดนหัก
- cer % = character error rate เฉพาะ clean: edit distance (จำนวนตัวอักษรที่ต้องแทน ลบ หรือเพิ่ม) เทียบข้อความ pdftotext หารด้วยความยาวข้อความ pdftotext รวมทั้งกลุ่ม (edits/ตัวอักษรเฉลย) หลังตัด HTML, แท็ก #MARKER:... ที่ซ่อนในชั้นข้อความ (ไม่มีบนภาพ), Markdown ("- " ต้นบรรทัด, # * _ | `) และช่องว่างทุกชนิด = ผิดกี่ตัวต่อ 100 ตัว ข้อความที่ถูกแต่สลับตำแหน่ง (เช่นหัวกระดาษ) นับเป็นผิดสองเท่าความยาว
- s/page = วินาทีต่อหน้า มัธยฐานกับค่าเฉลี่ย นับเฉพาะหน้าที่ได้ผล pdftotext = เวลาเปิดไฟล์ที่สกัดไว้แล้ว
- typhoon {len(slow)} หน้าทำก่อนจะมี timeout 300 วินาทีในโค้ด: {', '.join(f'{k} {s:,.1f} s' for k, s in slow)} ค่าเฉลี่ยของ bad จึงสูงกว่ามัธยฐานมาก โค้ดตอนนี้จะนับหน้าแบบนี้เป็น failed
{partial}{costs}- เฉลยของ clean ผิดเอง {key_errs} ตัว (edit distance ระหว่างเฉลยเดิมกับเฉลยที่แก้) ใน {len(fix_keys)} หน้า ตรวจโดยเปิดภาพ PDF ดู ({'; '.join(f'{k}: {why}' for k, _, _, why in KEY_FIXES)}) ตัวอ่านจากภาพที่อ่านถูกโดนนับผิดตรงนี้ cer ที่ต่ำกว่าราว {floor}% ({key_errs}/{ref_total}) จึงแยกไม่ออกจากความผิดของเฉลย อาจมีที่ผิดที่ยังไม่เจออีก ตารางด้านบนใช้เฉลยเดิม ถ้าเทียบกับเฉลยที่แก้แล้ว cer % = {', '.join(vs_fixed) or '-'}
"""
    (BENCH / "TABLE.md").write_text(
        "# เทียบตัวสกัดหน้าไทย\n\nสร้างจาก ocr-bench/results.json โดย tools/ocr_bench.py ห้ามแก้มือ\n\n"
        + table + "\n" + legend, encoding="utf-8")
    print("\n" + table)
    # view.html: ภาพหน้าจริงคู่กับผลทุกตัว อ่านเองว่าตัวไหนแต่งเติม
    cols = [n for n in res]
    parts = ["<meta charset=utf-8><style>body{font-family:sans-serif}td{vertical-align:top;"
             "white-space:pre-wrap;font-size:12px;max-width:420px}img{width:420px}</style>"]
    for did, p, grp in rows:
        key = f"{did}-p{p:04d}"
        parts.append(f"<h3>{key} ({grp})</h3><table><tr><td><img src='img/{key}.png'></td>")
        for n in cols:
            f = OUT / n.replace(":", "_") / f"{key}.txt"
            v = res[n].get(key, {})
            txt = (f.read_text(encoding="utf-8") if f.exists() and "failed" not in v
                   else f"(พัง: {v['failed']})" if "failed" in v else "(ยังไม่ได้รัน)")
            tag = f" cer {v['cer']}%" if "cer" in v else ""
            parts.append(f"<td><b>{html.escape(n)}</b>{tag}<br>{html.escape(txt[:6000])}</td>")
        parts.append("</tr></table>")
    (BENCH / "view.html").write_text("".join(parts), encoding="utf-8")
    print(f"-> {BENCH / 'TABLE.md'}\n-> {BENCH / 'view.html'}")


if __name__ == "__main__":  # tools/ocr_bench2.py import ฟังก์ชันจากไฟล์นี้ ไม่รัน bench
    main()
