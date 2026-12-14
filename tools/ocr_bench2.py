#!/usr/bin/env python3
"""Unit 2 — เทียบตัวอ่านรอบสอง: ทุกหน้ามีเฉลย ทุกตัวอ่านได้รูปขนาดที่เอกสารของตัวเองบอก

    .venv/bin/python tools/ocr_bench2.py                          # รันตัวที่ยังไม่มีผล แล้ววัดใหม่ทั้งหมด
    .venv/bin/python tools/ocr_bench2.py --readers tesseract,typhoon
    .venv/bin/python tools/ocr_bench2.py --readers paxa,paxa-pdf  # ต้องมี PAXA_API_KEY
    .venv/bin/python tools/ocr_bench2.py --readers akson,akson-pdf  # ต้องมี AKSON_API_KEY
    .venv/bin/python tools/ocr_bench2.py --readers typhoon2       # Typhoon OCR 2 (2B) ผ่าน Ollama ต้องลงแพ็กเกจ typhoon-ocr2 (uv pip install typhoon-ocr2==0.2.0)
    .venv/bin/python tools/ocr_bench2.py --readers claude-pdf:claude-opus-5-5,claude-pdf:claude-haiku-5-5  # ส่งไฟล์ PDF แทนรูป
    .venv/bin/python tools/ocr_bench2.py --readers paxa@a5,paxa@a6 --groups names,chart --layers ok   # ตัดหน้าเป็นท่อนเล็กลง (ชั้น ok กับผังองค์กร)
    .venv/bin/python tools/ocr_bench2.py --readers paxa --layers fix,lost      # เฉพาะหน้าที่ชั้นข้อความเป็นแบบนั้น
    .venv/bin/python tools/ocr_bench2.py --readers paxa@d150,paxa@d400 --only <หน้า,...>   # ส่งรูปที่ความละเอียดอื่น
    .venv/bin/python tools/ocr_bench2.py --readers none           # วัดใหม่จากไฟล์ที่มี ไม่เรียกตัวอ่าน
    .venv/bin/python tools/ocr_bench2.py --audit                  # นับรอยพังแบบที่หกในคอร์ปัส แล้วจบ

รอบแรก (tools/ocr_bench.py) วัดผิดสามอย่าง รอบนี้แก้ทีละอย่าง
  1. มีเฉลยแค่ 12 หน้าร้อยแก้ว หน้าตารางกับหน้ารายชื่อไม่มีเฉลย เลยไม่มีอัตราผิด
     -> รอบนี้เลือกเฉพาะหน้าที่ชั้นข้อความใน PDF ไม่พัง แล้วใช้ชั้นข้อความเป็นเฉลยทุกหน้า
        ตัวอ่านจากรูปไม่เห็นชั้นข้อความ หน้าที่ชั้นข้อความถูกจึงใช้วัดแทนหน้าที่พังได้
        (ข้อจำกัด: ฟอนต์ของเล่มที่พังอาจต่างจากเล่มที่ไม่พัง)
        "ไม่พัง" ที่นี่เข้มกว่า tools/u2_messy.py: รอยเดียวก็ไม่เอา และนับรอยแบบที่หกด้วย (layer_flaws)
  2. ย่อทุกหน้าเหลือด้านยาว 1,800 พิกเซล หน้า A3 เลยเหลือราว 109 dpi
     -> รอบนี้หน้าที่ใหญ่กว่า A4 ตัดเป็นสองท่อนตรงที่ว่าง แล้วแต่ละตัวอ่านได้รูปตามที่เอกสารของมันบอก:
        tesseract 300 dpi (tessdoc: อย่างน้อย 300 dpi), Paxa PNG 300 dpi (ไม่เกิน 10 MiB),
        Typhoon ด้านยาว 1,800 พิกเซล (model card: เทรนด้วยรูปขนาดนี้),
        Claude รูปใหญ่สุดที่ API ไม่ย่อเอง (ด้านยาวไม่เกิน 2,576 พิกเซล และไม่เกิน 4,784 visual tokens
        หน้า A4 ได้ราว 196 dpi) เราย่อเองก่อนส่ง จะได้รู้ว่าโมเดลเห็นกี่พิกเซล
  3. โมเดลอ่านหน้าละครั้งเดียว แต่อ่านสองรอบได้ไม่เท่ากัน
     -> รอบนี้ Claude กับ Paxa อ่านหน้าละ --takes รอบ (ค่าตั้ง 2) ตารางบอกเลขของทุกรอบ

ชุดแรกของไฟล์นี้มี 31 หน้า ทุกหน้าคือหน้าที่ชั้นข้อความดี มันยังตอบไม่ได้สี่เรื่อง เลยขยาย (31 หน้าเดิมกับผลที่อ่านไว้ใช้ต่อทั้งหมด)
  4. หน้าที่ชั้นข้อความดีคือหน้าที่ไม่ต้องใช้ OCR หน้าที่ต้องใช้จริงคือหน้าที่ชั้นข้อความพัง ซึ่งชุดแรกไม่มีสักหน้า
     -> เพิ่มหน้าอีกสองชั้น ชั้นละ 30 หน้า (คอลัมน์ layer ใน pages.tsv):
        ok   = ชั้นข้อความไม่มีรอยพัง (30 หน้าเดิม + ผัง 1 หน้า)                          เฉลย = ชั้นข้อความ
        fix  = มีรอยพัง แต่ซ่อมด้วยกฎของ tools/u2_messy.py แล้วไม่เหลือรอย           เฉลย = ข้อความที่ซ่อมแล้ว
        lost = ซ่อมแล้วตัวอักษรยังหาย (สระ วรรณยุกต์ บางเล่มหายถึงพยัญชนะ)            ไม่มีเฉลยเต็ม
        ชั้น lost วัดได้แค่สิ่งที่ไม่พังไปกับชั้นข้อความ: ตัวเลข กับพยัญชนะ (skel) ตัววัดสองแบบนี้คิดกับทุกชั้น จะได้เทียบข้ามชั้น
        หน้าที่ตัวหนังสือพิมพ์ตะแคงไม่เอา (sideways) ชุดนี้ไม่ได้วัดการอ่านหน้าตะแคง
        หน้าที่ชั้นข้อความมีข้อความซึ่งมองไม่เห็นบนหน้าไม่เอา (ghost): บางหน้ามีตัวเลขของงบอีกหน้าค้างอยู่ในไฟล์
        ใช้เป็นเฉลยแล้วตัวอ่านจากรูปทุกตัวจะ "ทำเลขหาย" ชุดเดียวกัน นับทั้งคอร์ปัสด้วย tools/u2_ghost.py
  5. 31 หน้าบอกไม่ได้ว่าผลต่างของสองตัวอ่านเป็นของจริง หรือเป็นเพราะหน้าที่บังเอิญเลือกมา
     -> ช่วง 95% จากการสุ่มหน้าซ้ำ (boot) ทั้งของแต่ละตัว และของผลต่างระหว่างสองตัวบนหน้าชุดเดียวกัน
  6. หน้าตารางวัดแค่ว่าเลขอยู่ในผลไหม ไม่ได้ดูว่าเลขยังอยู่กับแถวของมันไหม
     -> "แถวไม่ครบ" (key_rows, out_rows): ป้ายของแถวกับเลขทุกตัวของแถวต้องอยู่ในแถวเดียวกันของผล
  7. ชื่อที่ผิดตัวเดียวกับชื่อที่กลายเป็นบริษัทอื่นนับเท่ากัน
     -> แยกชื่อที่ต่างจากท่อนที่ใกล้สุดในผลเกิน 2 ตัวอักษร (nearest)
  8. หน้าร้อยแก้ววัดด้วย edit distance ของทั้งหน้า เรียงตามลำดับของชั้นข้อความ ตัวอ่านที่อ่านสองคอลัมน์คนละลำดับ
     หรือเขียนโลโก้/หัวกระดาษที่ชั้นข้อความไม่มี โดนนับผิดทั้งท่อนทั้งที่อ่านถูกทุกตัว
     -> แบ่งเฉลยเป็นหน่วย (key_units) แต่ละหน่วยไปหาท่อนที่เหมือนที่สุดในผล อยู่ตรงไหนของผลก็ได้ (infix)
        สิ่งที่ตัวอ่านเขียนเกินระหว่างหน่วยไม่นับ ตัวอ่านที่เขียนเกินหน้าดูได้จาก sk_out เทียบ sk_all
  9. ทุกตัวอ่านได้รูปของหน้า แต่คนส่วนใหญ่อัปโหลดไฟล์ PDF ให้โมเดลตรงๆ ไม่ได้แปลงเป็นรูปก่อน
     -> ตัวอ่าน paxa-pdf กับ claude-pdf:<รุ่น> ได้ไฟล์ PDF หน้าเดียว (pdfseparate) ทุกหน้าของชุด
        Claude: API แปลงหน้าเป็นรูปเอง และส่งชั้นข้อความของไฟล์ให้โมเดลด้วย (เอกสาร PDF support ของ Anthropic)
        ชั้น ok เลยไม่ใช่การทดสอบที่เป็นอิสระ (โมเดลเห็นข้อความเดียวกับเฉลย) ที่อยากรู้คือชั้น fix กับ lost:
        ชั้นข้อความที่พังช่วยหรือถ่วงตัวอ่าน Paxa: เอกสารไม่ได้บอกว่าใช้ชั้นข้อความของไฟล์หรือไม่
  และแก้ตัวนับสามจุดที่การตรวจทานชุดแรกเจอ: จุดนำหัวข้อกับเลขยกที่พิมพ์อยู่บนกระดาษไม่นับเป็นผิด (same_form),
  tesseract ยืนยันเฉลยไม่ได้ (collect), หัว/ท้ายกระดาษหาจากหน้าข้างเคียงแทนการเดารูปแบบ ใช้กับเล่มที่ชั้นข้อความพังได้ (running)
  และอีกห้าจุดหลังเปิดรูปเทียบทุกจุดที่นับว่าผิด (tools/ocr_bench2_ledger.py) กับให้ Codex ตรวจโค้ดตัวนับ:
  คำที่หน้าพิมพ์ผิดเองแล้วตัวอ่านเขียนคำที่ถูก ไม่นับ (typos, printed_typos.tsv), backslash ของ Markdown กับเลขยกแบบ LaTeX ($3^3$) ไม่นับ (clean_out),
  หัว/ท้ายกระดาษกับเลขหน้าไม่อยู่ในเฉลยของทุกตัววัด เดิมตัดแค่ร้อยแก้วกับแถว (key_of: body), ตัวอ่านที่ได้ PDF ยืนยันเฉลยไม่ได้
  เพราะเห็นข้อความเดียวกับเฉลย (collect), คำขอที่ API ไม่ยอมตอบ (stop_reason refusal) นับเป็นงานพัง ไม่ใช่ผลของการอ่าน (r_claude)
  Paxa กับ Akson: เอกสารไม่บอกความละเอียดที่แนะนำ เราเลือก 300 dpi เอง -> ตัวอ่าน@d150 @d200 @d400 ไว้เช็คว่าไม่ได้ทำให้มันเสียเปรียบ
  อ่านสองรอบ: Claude กับ Akson ทุกหน้า Paxa ทุกหน้าของชั้น ok และราวหนึ่งในสามของหน้าใหม่ (second_take) เพราะมันได้ข้อความเดิมแทบทุกหน้า

หน้า (corpus-v2/ocr-bench2/pages.tsv มีไฟล์นี้แล้วจะไม่เลือกใหม่):
  text   12 หน้าร้อยแก้วชุดเดิมของรอบแรก (กลุ่ม clean)            วัด: ผิดกี่ตัวต่อ 100 ตัว
  table  หน้าตารางตัวเลข (ตัวเลข >= 15% ของตัวอักษร, เลขไม่ซ้ำ >= 60) วัด: ตัวเลข, ช่องข้อความไทย
  names  หน้าที่มีชื่อบริษัท ("บริษัท...จำกัด") ไม่ซ้ำ >= 12 ชื่อ      วัด: ชื่อบริษัท, ช่องข้อความไทย, ตัวเลข
  chart  หน้าผังองค์กร A3 ของ SCC หน้า 198 เฉลยอ่านจากรูปขยาย (corpus-v2/ocr-bench/names/)  วัด: ชื่อบริษัท
  table/names เรียงตาม sha256 ของชื่อหน้า เอาอย่างมาก 2 หน้าต่อบริษัท ใช้เฉพาะเล่มที่มี PDF ใน corpus-v2/raw/
  ชั้น fix กับ lost: text 12, table 9, names 9 หน้าต่อชั้น เกณฑ์ชนิดหน้าเดียวกัน (page_kind) เรียงตาม sha256 แล้วเอาบริษัทละหน้า
  ก่อน (wide_spread) ชั้น lost นับชื่อบริษัทจากพยัญชนะ ("บรษท...จกด") หน้าที่โดนคัดออกตอนเลือก: sideways, ghost, SKIP

วัด (เทียบหลัง squash(): ตัดแท็ก HTML, Markdown, จุดนำหัวข้อ, เลขเชิงอรรถ, ช่องว่าง, รวม ํ+า, อัญประกาศโค้งเป็นตรง):
  ตัวอักษรผิด   (text ชั้น ok กับ fix) เฉลยเป็นหน่วย: บรรทัดของชั้นข้อความ ตัดหัว/ท้ายกระดาษ (running) แบ่งที่ช่องว่าง 2 ตัวขึ้นไป
               ผ่าน bare() ของ ocr_bench + same_form() แก้ตาม KEY_FIXES แล้ว แต่ละหน่วยหา edit distance กับท่อนที่เหมือน
               ที่สุดในผลของตัวอ่าน (infix) รวมทุกหน่วย หารด้วยจำนวนตัวอักษรของเฉลย ไม่สนลำดับการอ่าน ไม่นับสิ่งที่เขียนเกิน
               หน่วยที่ต่างตั้งแต่ครึ่งขึ้นไป = ตัวอ่านไม่ได้เขียนหน่วยนั้น (units_missed) คิดผิดเต็มความยาวของหน่วย
  พยัญชนะผิด    (text ทุกชั้น) แบบเดียวกัน แต่เหลือแต่พยัญชนะไทย ตัวอังกฤษ ตัวเลข ทั้งเฉลยและผล จับคำหาย พยัญชนะผิด
               ไม่เห็นสระกับวรรณยุกต์ที่ผิด พยัญชนะที่ไม่มีเลยในชั้นข้อความของหน้านั้นตัดออกจากผลก่อนเทียบ (key_of: dead)
  ตัวเลข        เลขในชั้นข้อความ (3 หลักขึ้นไป หรือมีจุลภาค/ทศนิยม) หายไปกี่ตัว และเลขที่ตัวอ่านเขียนเอง
               (ไม่อยู่ในชั้นข้อความ และไม่มีตัวอ่านตระกูลอื่นเขียนเลขเดียวกัน Claude สองรุ่นนับเป็นตระกูลเดียว) มีกี่ตัว
  ช่องข้อความไทย  (ชั้น ok กับ fix) บรรทัดของชั้นข้อความ แบ่งที่ช่องว่าง 2 ตัวขึ้นไปหรือจุดนำหัวข้อ ตัดเลขกับเครื่องหมายหัวท้าย
               เอาท่อนที่มีอักษรไทย >= 6 ตัว และยาวไม่เกิน 60 ตัว ท่อนนั้นต้องอยู่ในผลครบทุกตัวอักษร ไม่สนลำดับการอ่าน
  ชื่อบริษัท     (names ชั้น ok กับ fix) "บริษัท...จำกัด" ในท่อนเดียวกันของชั้นข้อความ (runs) ต้องอยู่ในผลครบทุกตัวอักษร
               ชื่อที่ไม่ครบ แยกเป็นผิดไม่เกิน 2 ตัวอักษร กับเป็นชื่ออื่นหรือหายไป (nearest, SLIP)
  ชื่อ (พยัญชนะ)  (names ทุกชั้น) ชื่อบริษัทที่เหลือแต่พยัญชนะ ต้องอยู่ในผลที่เหลือแต่พยัญชนะ
  แถวไม่ครบ     (table ทุกชั้น เฉพาะหน้าที่ส่งเป็นรูปเดียว) บรรทัดของชั้นข้อความที่เป็น ป้าย + ตัวเลข >= 2 ตัว: ในผลต้องมี
               แถวเดียว (<tr> หรือบรรทัด) ที่มีป้ายนั้น (เทียบพยัญชนะ) และเลขครบทุกตัว บรรทัดที่เลขทุกตัวเป็นปีไม่นับเป็นแถว
               หน้าที่ตัดเป็นสองท่อน แถวโดนตัดกลาง ไม่วัด
ตรวจเฉลย: ท่อน ชื่อ แถว หน่วย หรือตัวเลขที่ไม่มีตัวอ่านเต็มหน้าตัวไหนเขียนตรงเลย (ไม่นับ tesseract) อาจเป็นเฉลยผิด
จดไว้ใน results.json (key_check)
ตัดรูปขยายด้วย tools/ocr_bench2_keycheck.py เปิดดูแล้วจดคำตัดสินใน corpus-v2/ocr-bench2/key_notes.tsv
(ok = เฉลยถูก ทุกตัวอ่านผิดจริง, drop = ไม่มีบนรูป เอาออกจากเฉลย)

ตัดหน้าเป็นท่อนเล็กลง (ต่อท้ายชื่อตัวอ่าน): @a5 = ท่อนไม่เกินราวครึ่ง A4, @a6 = ราวหนึ่งในสี่ ตัดตรงที่ว่างเท่านั้น (tiles)
ลงท้าย x (@x, @a5x, @a6x) = ตัดผ่ากลางตัวหนังสือแล้วให้เหลื่อมกัน 3% แบบที่ไฟล์นี้ใช้ตอนแรก เก็บไว้เทียบ:
รูปที่มีคำโดนตัดครึ่งที่ขอบทำให้ Paxa เขียนชื่อบริษัทข้างเคียงผิดไปด้วย (ดู TABLE.md ตารางที่สอง)

ผล: corpus-v2/ocr-bench2/out/<ตัวอ่าน>/<หน้า>.t<ท่อน>.<รอบ>.txt, results.json, TABLE.md, layer_audit.json (--audit)
รูปอยู่ที่ corpus-v2/raw/bench2/ ไม่ commit สร้างใหม่ได้จาก PDF
"""
from __future__ import annotations

import argparse
import base64
import functools
import hashlib
import html
import json
import math
import os
import re
import statistics
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

ap = argparse.ArgumentParser()
ap.add_argument("--readers", default="tesseract,typhoon,typhoon2,claude:claude-haiku-5-5,claude:claude-opus-5-5,paxa,paxa-pdf,akson,akson-pdf",
                help="คั่นด้วยจุลภาค หรือ none = วัดใหม่อย่างเดียว")
ap.add_argument("--takes", type=int, default=2, help="Claude กับ Paxa อ่านหน้าละกี่รอบ")
ap.add_argument("--only", default="", help="รันเฉพาะหน้าเหล่านี้ (ชื่อหน้า คั่นด้วยจุลภาค)")
ap.add_argument("--audit", action="store_true", help="นับหน้าในคอร์ปัสที่ u2_messy บอกว่าสะอาด แต่มีรอยพังแบบที่หก แล้วจบ")
ap.add_argument("--groups", default="", help="รันเฉพาะกลุ่มหน้าเหล่านี้ (text,table,names,chart)")
ap.add_argument("--layers", default="", help="รันเฉพาะหน้าที่ชั้นข้อความเป็นแบบนี้ (ok,fix,lost,hand)")
a = ap.parse_args()

ROOT = Path(__file__).resolve().parent.parent
os.chdir(ROOT)
sys.argv = ["ocr_bench.py", "corpus-v2"]  # ocr_bench อ่าน argv ตอน import
sys.path.insert(0, str(Path(__file__).parent))
import ocr_bench as B  # noqa: E402
import u2_ghost as GH
import u2_messy as M  # noqa: E402

BENCH = ROOT / "corpus-v2/ocr-bench2"
OUT = BENCH / "out"
IMG = ROOT / "corpus-v2/raw/bench2"
V1 = ROOT / "corpus-v2/ocr-bench"
HAND = {"scc-2025-th-p0198": V1 / "names/scc-2025-th-p0198.tsv"}
GROUPS = ("text", "table", "names", "chart")
LAYERS = ("ok", "fix", "lost")       # สภาพชั้นข้อความของหน้า (คอลัมน์ layer ใน pages.tsv) หน้า chart เป็น hand
LAYER: dict[str, str] = {}             # ชื่อหน้า -> สภาพชั้นข้อความ เติมตอน select()
PER_LAYER = {"text": 12, "table": 9, "names": 9}  # หน้าต่อกลุ่ม ของชั้น fix กับ lost (เท่ากับชั้น ok)
NAME = re.compile(r"บริษัท(?:(?!บริษัท)[^\n|]){2,70}?จำกัด(?:\s*\(มหาชน\))?")
THAI = re.compile("[ก-๛]")
MAX_EDGE, MAX_TOKENS = 2576, 4784   # Claude 4.7 ขึ้นไป: ใหญ่กว่านี้ API ย่อเอง
PAXA_MAX_BYTES = 10_485_760
BAHT_PER_CREDIT = 329 / 10_000      # เติม 329 บาทได้ 10,000 เครดิต (paxalabs.com/pricing ธ.ค. 2569)
BAHT_PER_USD = 32.9                 # อัตราที่หน้าราคาของ Paxa ใช้
AKSON_MAX_BYTES = 10_485_760        # OCR v2 รับไฟล์ไม่เกิน 10 MB (aksonocr.com/docs/rate-limits) ใช้ 10 MiB เท่ากับของ Paxa แล้วให้บริการตัดสินเอง (413 = ใหญ่เกิน)
AKSON_CREDITS_PER_PAGE = 0.25       # AksonOCR-2.0
AKSON_BAHT_PER_CREDIT = 1.0         # เติมไม่ถึง 500 เครดิต เครดิตละ 1 บาทก่อน VAT, เติม 10,000 ขึ้นไปเหลือ 0.75 (aksonocr.com/pricing ธ.ค. 2569)
SKIP: dict[str, str] = {            # หน้าที่เปิดรูปดูแล้วไม่ใช่ชนิดที่ต้องการ -> เหตุผล
    "aot-2025-th-p0183": "ครึ่งหน้าเป็นรูปปกหนังสือกับโปสเตอร์ที่มีตัวหนังสืออยู่ในรูป ชั้นข้อความไม่มีข้อความพวกนั้น",
}


def pkey(did: str, p: int) -> str:
    return f"{did}-p{p:04d}"


def rkey(name: str) -> str:
    return name.replace(":", "_")


CUT = {"": 900.0, "a5": 700.0, "a6": 560.0}  # ด้านยาวสูงสุดของท่อน (pt): A4 เป็น 1, 2, 4 ท่อน และ A3 เป็น 2, 4, 8 ท่อน
VARIANTS = ("", "x", "a5", "a5x", "a6", "a6x")


DPI_VAR = re.compile(r"d(\d{2,3})$")


def variant(name: str) -> str:
    """ตัวอ่าน@a5 / @a6 = ตัวอ่านเดิม แต่ตัดหน้าเป็นท่อนเล็กลง, ลงท้าย x (@x, @a5x, @a6x) = ตัดผ่ากลางตัวหนังสือ
    (แถบหมึกน้อยสุด + เหลื่อม 3% แบบที่ไฟล์นี้เคยใช้) เก็บไว้เทียบกับการตัดตรงที่ว่าง ชื่อโฟลเดอร์ผลใช้ชื่อเดียวกัน
    ตัวอ่าน@d150 / @d200 / @d400 = ตัวอ่านเดิม ตัดหน้าแบบค่าตั้ง แต่ส่งรูปที่ความละเอียดนั้น (ใช้เช็คว่าค่าตั้งของเรายุติธรรมไหม)"""
    v = name.partition("@")[2]
    if v not in VARIANTS and not DPI_VAR.match(v):
        sys.exit(f"ไม่รู้จักแบบ @{v} (มี: {', '.join('@' + x for x in VARIANTS if x)}, @d<dpi>)")
    return v


def cutvar(name: str) -> str:
    """แบบการตัดหน้าของตัวอ่านนี้ (แบบ @d<dpi> ตัดเหมือนค่าตั้ง)"""
    v = variant(name)
    return "" if DPI_VAR.match(v) else v


def takes_of(name: str) -> int:
    return a.takes if name.startswith(("claude:", "claude-pdf:")) or name in ("paxa", "akson") else 1


def is_pdf(name: str) -> bool:
    """ตัวอ่านที่ได้ไฟล์ PDF หน้าเดียว ไม่ใช่รูป (ชื่อตัวอ่านหรือชื่อโฟลเดอร์ผล)"""
    return name.startswith(("paxa-pdf", "claude-pdf", "akson-pdf"))


def second_take(name: str, k: str) -> bool:
    """Paxa ได้ข้อความเดิมแทบทุกหน้าเมื่ออ่านซ้ำ (30 จาก 31 หน้าของชั้น ok) ชั้นที่เพิ่มทีหลังเลยอ่านรอบสองแค่ราวหนึ่งในสาม
    ของหน้า (เลือกจาก sha256 ของชื่อหน้า) พอให้เช็คว่ายังนิ่งอยู่ ตัวอ่านอื่นอ่านรอบสองทุกหน้า"""
    if name != "paxa" or LAYER.get(k, "ok") in ("ok", "hand"):
        return True
    return int(hashlib.sha256(k.encode()).hexdigest(), 16) % 3 == 0


# ---- 1. เลือกหน้า ----
# รอยพังที่ tools/u2_messy.py ไม่นับ เจอตอนตรวจเฉลยรอบแรกของ bench นี้ (ทุกตัวอ่านโดนนับผิดที่เดียวกัน เปิดรูปแล้วรูปถูก)
AM_SWAP = re.compile("กำร|งำน|มหำชน|ธนำคำร|วำคม|รำย")      # า กลายเป็น ำ: การ -> กำร, มหาชน -> มหำชน
TONE_DROP = re.compile("วันที(?!่)|ทีดิน|เพือ(?!่)|หนีสิน|สินสุด|ขึน|เมือ(?![่ง])|ซึง(?!่)|ทังหมด")  # ไม้เอก/ไม้โทหาย
TONE_FIRST = re.compile("[\u0e48-\u0e4b][\u0e31\u0e34-\u0e37]")  # วรรณยุกต์มาก่อนสระบน
AM_AA = re.compile("\u0e33\u0e32")                                # ำ ตามด้วย า: ดำาเนิน, ประจำาปี


def layer_flaws(t: str) -> list[str]:
    """เหตุที่ชั้นข้อความของหน้านี้ใช้เป็นเฉลยไม่ได้ (ว่าง = ใช้ได้) เข้มกว่า is_broken(): รอยเดียวก็ไม่เอา
    ดูหลังตัดช่องว่างออก เพราะการเทียบทุกอย่างในไฟล์นี้ตัดช่องว่างอยู่แล้ว (สระที่ถูกเว้นวรรคแยกออกไปจึงไม่นับ)"""
    f = M.page_flags(t)
    why = [k for k in ("box", "hidden", "doubled", "lost_am") if f[k]]
    s = re.sub(r"\s+", "", t)
    why += [n for n, rx in (("fffd", "\ufffd"), ("pua", "[\ue000-\uf8ff]")) if re.search(rx, s)]
    why += [n for n, rx in (("am_swap", AM_SWAP), ("tone_drop", TONE_DROP), ("tone_first", TONE_FIRST), ("am_aa", AM_AA)) if rx.search(s)]
    return why


def audit() -> dict:
    """รอยพังแบบที่หก (า กับ ำ สลับ/ซ้อนกัน, ไม้เอกไม้โทหาย) มีกี่หน้าในฉบับไทยทั้งชุด และกี่หน้าในนั้นที่
    tools/u2_messy.py บอกว่าไม่พัง ใช้เกณฑ์เดียวกับ u2_messy: อักษรไทย >= 50 และรอย >= 3 จุด
    คำที่ใช้จับมีแค่ไม่กี่คำ เลขนี้จึงเป็นขั้นต่ำ"""
    six = lambda t: len(AM_SWAP.findall(t)) + len(TONE_DROP.findall(t)) + len(AM_AA.findall(t))  # noqa: E731
    out = {"rule": "thai_letters >= 50 and (AM_SWAP + TONE_DROP + AM_AA hits) >= 3, on text with whitespace removed",
           "docs": 0, "text_pages": 0, "messy_says_ok": 0, "sixth": 0, "sixth_and_messy_ok": 0, "by_doc": {}}
    for d in sorted(M.load_docs(Path("corpus-v2")), key=lambda d: d["id"]):
        if d["lang"] != "th":
            continue
        out["docs"] += 1
        row = [0, 0, 0]
        for fp in sorted((Path("corpus-v2/pages") / d["id"]).glob("p*.txt")):
            t = fp.read_text(encoding="utf-8")
            f = M.page_flags(t)
            if f["thai_letters"] < M.MIN_LETTERS:
                continue
            ok, hit = not M.is_broken(t), six(re.sub(r"\s+", "", t)) >= M.MIN_HITS
            out["text_pages"] += 1
            out["messy_says_ok"] += ok
            out["sixth"] += hit
            out["sixth_and_messy_ok"] += ok and hit
            row = [row[0] + ok, row[1] + hit, row[2] + (ok and hit)]
        if row[2]:
            out["by_doc"][d["id"]] = {"messy_says_ok": row[0], "sixth": row[1], "sixth_and_messy_ok": row[2]}
    out["docs_with_hidden_sixth"] = len(out["by_doc"])
    return out


def layer_ok(t: str) -> bool:
    return len(B.LETTER.findall(t)) >= 300 and not layer_flaws(t)


def runs(t: str) -> list[str]:
    """ท่อนข้อความต่อเนื่องของชั้นข้อความ: แต่ละบรรทัดแบ่งที่ช่องว่าง 2 ตัวขึ้นไป (pdftotext -layout วางคอลัมน์ที่อยู่
    บรรทัดเดียวกันห่างกันด้วยช่องว่างหลายตัว)"""
    return [seg for line in B.norm(t).splitlines() for seg in re.split(" {2,}", line) if seg.strip()]


def names_in(t: str) -> set[str]:
    """ชื่อ "บริษัท...จำกัด" ที่อยู่ในท่อนเดียวกัน หาทั้งบรรทัดจะได้ชื่อปลอมที่ขึ้นต้นในคอลัมน์หนึ่งแล้วไปจบอีกคอลัมน์
    (หน้าชั้น ok 9 หน้าได้ชื่อชุดเดิมทั้งสองวิธี)"""
    return {squash(m) for seg in runs(t) for m in NAME.findall(seg)}


SK_NAME = re.compile("บรษท(?:(?!บรษท).){2,40}?จกด")  # "บริษัท...จำกัด" เหลือแต่พยัญชนะ ใช้กับชั้นข้อความที่สระ/วรรณยุกต์หาย


def key_form(did: str, p: int, fix: bool) -> str:
    """ชั้นข้อความในรูปที่ใช้ทำเฉลย fix=True: ซ่อมด้วยกฎของ tools/u2_messy.py (repair)
    กฎยุบ ำ ซ้ำ ("กำำกับ" -> "กำกับ") เพิ่มเข้า repair() เพราะ bench นี้: ทุกตัวอ่านเขียน ำ ตัวเดียว แต่เฉลยมีสองตัว"""
    t = B.page_text(did, p)
    return B.norm(M.repair(t)) if fix else t


@functools.lru_cache(maxsize=None)
def typos() -> dict[str, tuple[tuple[re.Pattern, str], ...]]:
    """printed_typos.tsv: หน้า, คำตามที่หน้าพิมพ์ (พิมพ์ผิดจริง เปิดรูปดูแล้ว), คำที่ถูก, หมายเหตุ
    ตัวอ่านที่เขียนคำที่ถูกให้ ไม่นับว่าอ่านผิด: ทั้งเฉลยและผลของตัวอ่านเปลี่ยนคำที่พิมพ์ผิดเป็นคำที่ถูกก่อนเทียบ
    (ตัวอ่านที่เขียนตามที่พิมพ์ก็ไม่โดนนับ) ใช้กับคำทั่วไปเท่านั้น ชื่อบริษัทที่สะกดไม่เหมือนพจนานุกรมไม่อยู่ในไฟล์นี้:
    ชื่อบริษัทต้องตรงตามที่พิมพ์ จับคู่แบบไม่สนช่องว่างกับการขึ้นบรรทัด"""
    f = BENCH / "printed_typos.tsv"
    out: dict[str, list] = {}
    for line in (f.read_text(encoding="utf-8").splitlines()[1:] if f.exists() else []):
        c = line.split("\t")
        if len(c) >= 3 and c[0].strip():
            rx = re.compile(r"\s*".join(re.escape(ch) for ch in re.sub(r"\s+", "", c[1])))
            out.setdefault(c[0], []).append((rx, c[2]))
    return {k: tuple(v) for k, v in out.items()}


def untypo(k: str, t: str, must: bool = False) -> str:
    for rx, right in typos().get(k, ()):
        t, n = rx.subn(lambda m: right, t)
        if must and not n:
            sys.exit(f"printed_typos.tsv: ไม่เจอ {rx.pattern[:60]!r} ในชั้นข้อความของ {k} — ข้อความ pdftotext เปลี่ยนไป ตรวจใหม่")
    return t


def key_text(did: str, p: int) -> str:
    """ข้อความที่ใช้ทำเฉลยของหน้านี้: ชั้น fix = ชั้นข้อความหลังซ่อม, ชั้นอื่น = ชั้นข้อความตามที่เป็น
    คำที่หน้าพิมพ์ผิด (printed_typos.tsv) เปลี่ยนเป็นคำที่ถูกแล้ว"""
    return untypo(pkey(did, p), key_form(did, p, LAYER.get(pkey(did, p)) == "fix"), must=True)


def sk_names_in(t: str) -> set[str]:
    return {m for seg in runs(t) for m in SK_NAME.findall(skel(seg))}


def page_kind(t: str, lost: bool) -> str | None:
    """ชนิดหน้าจากข้อความ (เกณฑ์เดียวกับชั้น ok): names = ชื่อบริษัทไม่ซ้ำ >= 12, table = ตัวเลข >= 15% และเลขไม่ซ้ำ >= 60,
    text = อักษรไทย >= 1,500 และเป็นร้อยแก้วคอลัมน์เดียว (one_column ของรอบแรก) ชั้น lost นับชื่อจากพยัญชนะ"""
    chars = [c for c in t if not c.isspace()]
    if len(sk_names_in(t) if lost else names_in(t)) >= 12:
        return "names"
    if sum(c.isdigit() for c in chars) >= 0.15 * len(chars) and len(set(B.NUM.findall(t))) >= 60:
        return "table"
    if len(B.LETTER.findall(t)) >= 1500 and B.one_column(t):
        return "text"
    return None


def layer_of(t: str) -> str | None:
    """ok = ชั้นข้อความไม่มีรอยพังเลย, fix = มีรอยพัง แต่ซ่อมด้วยกฎแล้วไม่เหลือรอย, lost = ซ่อมแล้วตัวอักษรยังหาย
    (repair_bucket ของ u2_messy) หน้าที่ไม่เข้าสักแบบ (เช่นยังเหลือรอยอื่น) ไม่ใช้"""
    if not layer_flaws(t):
        return "ok"
    if not layer_flaws(M.repair(t)):
        return "fix"
    return "lost" if M.repair_bucket(t) == "lost" else None


def put(f: Path, text: str) -> None:
    """เขียนไฟล์ผ่านไฟล์ชั่วคราวแล้วสลับชื่อ รันอื่นที่อ่านอยู่จะไม่เจอไฟล์ครึ่งเดียว"""
    tmp = f.with_name(f.name + f".{os.getpid()}.tmp")
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, f)


def sideways(did: str, p: int) -> bool:
    """หน้าที่ตัวหนังสือพิมพ์ตะแคง (ตารางแนวนอนที่หมุน 90 องศา): คำยาว >= 5 ตัวในชั้นข้อความ เกิน 1 ใน 5 มีกล่องสูงกว่ากว้าง
    หน้าแบบนี้ไม่เอาเข้าชุด: ชุดนี้วัดการอ่านหน้าที่ตั้งตรง การอ่านหน้าตะแคงเป็นอีกเรื่องที่ยังไม่ได้วัด"""
    ws = [w for w in words(did, p) if len(w[0]) >= 5]
    return bool(ws) and sum(w[4] > 1.2 * w[3] for w in ws) > 0.2 * len(ws)


def ghost(did: str, p: int) -> bool:
    """หน้าที่ชั้นข้อความมีข้อความซึ่งไม่อยู่บนหน้า (เช่นตัวเลขของงบอีกหน้าที่ค้างอยู่ในไฟล์) ตัวเช็คอยู่ที่เดียวคือ
    tools/u2_ghost.py: คำที่กล่องของมันไม่มีหมึก >= 3 คำ และเกิน 1% ของคำ หน้าแบบนี้ใช้ชั้นข้อความเป็นเฉลยไม่ได้
    ตัวอ่านจากรูปจะโดนนับว่าทำข้อความที่ไม่มีใครเห็นหาย (30 หน้าของชั้น ok กับหน้าผัง มีคำแบบนี้ไม่เกินหน้าละ 1 คำ)"""
    gone, n = GH.unseen(B.pdf_for(did), p)
    return GH.is_ghost(len(gone), n)


def wide_spread(pool, n: int, ok=lambda did, p: True) -> list[tuple[str, int]]:
    """pool เรียงแล้ว (key, doc, page): เอาบริษัทละหน้าก่อนตามลำดับ ครบทุกบริษัทแล้วยังไม่ถึง n ค่อยเอาหน้าที่สอง (อย่างมาก 2)
    ok(doc, page) เช็คตอนจะหยิบหน้านั้น (ต้องเรนเดอร์หน้า เลยไม่เช็คทุกหน้าล่วงหน้า) หน้าที่ไม่ผ่านข้ามไป ผลเท่ากับกรองก่อนแล้วค่อยเลือก"""
    out, per, bad = [], {}, set()
    for rnd in (1, 2):
        for _, did, p in pool:
            co = B.DOCS[did]["ticker"]
            if len(out) < n and per.get(co, 0) == rnd - 1 and (did, p) not in out and (did, p) not in bad:
                if not ok(did, p):
                    bad.add((did, p))
                    continue
                out.append((did, p))
                per[co] = rnd
    return out


def select_layers(have: set) -> list[tuple[str, int, str, str]]:
    """หน้าของชั้น fix กับ lost: ทุกหน้าของเล่มไทยที่มี PDF ในเครื่อง อักษรไทย >= 300 จัดชั้นด้วย layer_of() จัดชนิดด้วย
    page_kind() เรียงตาม sha256 ของชื่อหน้า (เหมือนสุ่ม แต่ได้ชุดเดิมทุกครั้ง) แล้วกระจายให้ได้หลายบริษัทที่สุด (wide_spread)
    ไม่เอาหน้าที่ตัวหนังสือพิมพ์ตะแคง (sideways) กับหน้าที่ชั้นข้อความมีข้อความซึ่งไม่อยู่บนหน้า (ghost)"""
    cand: dict = {(l, g): [] for l in ("fix", "lost") for g in PER_LAYER}
    for did, d in sorted(B.DOCS.items()):
        if d["lang"] != "th" or not (B.PDF / f"{did}.pdf").exists():
            continue
        for p in range(1, d["pages"] + 1):
            k = pkey(did, p)
            t = B.page_text(did, p)
            if (did, p) in have or k in SKIP or len(B.LETTER.findall(t)) < 300:
                continue
            lay = layer_of(t)
            if lay in ("fix", "lost"):
                g = page_kind(M.repair(t) if lay == "fix" else t, lay == "lost")
                if g:
                    cand[(lay, g)].append((hashlib.sha256(k.encode()).hexdigest(), did, p))
    rows = []
    for (lay, g), pool in cand.items():
        got = wide_spread(sorted(pool), PER_LAYER[g], lambda did, p: not sideways(did, p) and not ghost(did, p))
        print(f"  ชั้น {lay} กลุ่ม {g}: ผ่านเกณฑ์ {len(pool)} หน้า เลือก {len(got)}")
        rows += [(d, p, g, lay) for d, p in got]
    return rows


def select() -> list[tuple[str, int, str]]:
    """หน้าทั้งหมดของ bench (doc, page, group) สภาพชั้นข้อความของแต่ละหน้าอยู่ใน LAYER
    pages.tsv มีแล้วไม่เลือกใหม่ ถ้ายังไม่มีแถวของชั้น fix/lost จะเลือกแล้วเขียนต่อท้าย ไม่แตะแถวเดิม"""
    f = BENCH / "pages.tsv"
    if f.exists():
        rows = []
        for l in f.read_text().splitlines()[1:]:
            c = l.split("\t")
            rows.append((c[0], int(c[1]), c[2].strip()))
            LAYER[pkey(c[0], int(c[1]))] = c[3].strip() if len(c) > 3 else ("hand" if c[2].strip() == "chart" else "ok")
    else:
        rows = [(l.split("\t")[0], int(l.split("\t")[1]), "text")
                for l in (V1 / "pages.tsv").read_text().splitlines()[1:] if l.split("\t")[2].strip() == "clean"]
        have = {(d, p) for d, p, _ in rows} | {("scc-2025-th", 198)}
        cand: dict[str, list] = {"table": [], "names": []}
        for did, d in B.DOCS.items():
            if d["lang"] != "th" or not (B.PDF / f"{did}.pdf").exists():
                continue
            for p in range(1, d["pages"] + 1):
                k = pkey(did, p)
                t = B.page_text(did, p)
                if (did, p) in have or k in SKIP or not layer_ok(t):
                    continue
                chars = [c for c in t if not c.isspace()]
                h = hashlib.sha256(k.encode()).hexdigest()
                if len(names_in(t)) >= 12:
                    cand["names"].append((h, did, p))
                elif sum(c.isdigit() for c in chars) >= 0.15 * len(chars) and len(set(B.NUM.findall(t))) >= 60:
                    cand["table"].append((h, did, p))
        for g in ("table", "names"):
            rows += [(d, p, g) for d, p in B.spread(sorted(cand[g]), 12)]
        rows.append(("scc-2025-th", 198, "chart"))
        for d, p, g in rows:
            LAYER[pkey(d, p)] = "hand" if g == "chart" else "ok"
    if not any(v in ("fix", "lost") for v in LAYER.values()):
        print("เลือกหน้าของชั้น fix กับ lost (อ่านทุกหน้าของเล่มไทย ใช้เวลาหลายนาที)")
        for d, p, g, lay in select_layers({(d, p) for d, p, _ in rows}):
            rows.append((d, p, g))
            LAYER[pkey(d, p)] = lay
        print("เปิดรูปดูทุกหน้าที่เลือกใหม่ หน้าไหนไม่ใช่ชนิดนั้น ใส่ใน SKIP ลบแถวของชั้น fix/lost ใน pages.tsv แล้วรันใหม่")
    BENCH.mkdir(parents=True, exist_ok=True)
    body = "doc\tpage\tgroup\tlayer\n" + "".join(f"{d}\t{p}\t{g}\t{LAYER[pkey(d, p)]}\n" for d, p, g in rows)
    if not f.exists() or f.read_text() != body:  # รันซ้อนกันได้: ไม่เขียนทับถ้าไม่มีอะไรเปลี่ยน
        put(f, body)
    return rows


# ---- 2. รูป: ท่อนของหน้า แล้ว render ตามขนาดที่ตัวอ่านแต่ละตัวต้องการ ----
def probe(did: str, p: int) -> np.ndarray:
    """หน้านี้เป็นรูปเทา 36 dpi (1 พิกเซล = 2 pt) ใช้หาขนาดหน้ากับแนวตัด"""
    IMG.mkdir(parents=True, exist_ok=True)
    f = IMG / f"{pkey(did, p)}-probe.pgm"
    if not f.exists():
        subprocess.run(["pdftoppm", "-f", str(p), "-l", str(p), "-gray", "-singlefile", "-r", "36",
                        str(B.pdf_for(did)), str(f.with_suffix(""))], check=True)
    b = f.read_bytes()
    m = re.match(rb"P5\s+(\d+)\s+(\d+)\s+(\d+)\s", b)
    return np.frombuffer(b[m.end():], dtype=np.uint8).reshape(int(m.group(2)), int(m.group(1)))


def gap_cut(ws, box, wide: bool, min_gap: float = 2.0):
    """ตำแหน่งตัดที่ไม่ผ่ากลางตัวหนังสือ: ช่องว่างที่กว้างสุดในช่วงกลาง (40-60%) ของด้านที่จะตัด ซึ่งไม่มีกล่องคำของ
    pdftotext พาดผ่านเลยตลอดทั้งท่อน คืนกึ่งกลางของช่องนั้น ไม่มีช่องกว้างพอคืน None"""
    x0, y0, x1, y1 = box
    a0, a1 = (x0, x1) if wide else (y0, y1)
    lo, hi = a0 + 0.4 * (a1 - a0), a0 + 0.6 * (a1 - a0)
    iv = sorted(((w[1], w[1] + w[3]) if wide else (w[2], w[2] + w[4])) for w in ws
                if w[1] < x1 and w[1] + w[3] > x0 and w[2] < y1 and w[2] + w[4] > y0)
    best, end = (0.0, None), a0
    for s_, e in iv + [(a1, a1)]:
        g0, g1 = max(end, lo), min(s_, hi)
        if g1 - g0 > best[0]:
            best = (g1 - g0, (g0 + g1) / 2)
        end = max(end, e)
    return best[1] if best[0] >= min_gap else None


@functools.lru_cache(maxsize=None)
def tiles(did: str, p: int, var: str = "") -> tuple[tuple[float, float, float, float], ...]:
    """กล่อง (x0, y0, x1, y1) หน่วย pt ท่อนไหนด้านยาวเกิน CUT ของแบบนั้น ตัดด้านยาวเป็นสองท่อน ทำซ้ำจนทุกท่อนไม่เกิน
    ค่าตั้ง 900 pt: หน้าไม่เกิน A4 = ท่อนเดียว, หน้า A3 = สองท่อน
    ตัดตรงที่ว่าง (gap_cut) ไม่เหลื่อมกัน ตัวหนังสือจะไม่โดนตัดครึ่งที่ขอบรูป: รูปที่มีคำโดนตัดครึ่งที่ขอบ ทำให้ตัวอ่านบางตัว
    เติมคำเอง แล้วเขียนชื่อข้างเคียงผิดไปด้วย (ดูแถว "ผ่าตัวหนังสือ" ใน TABLE.md) ถ้าไม่มีที่ว่างให้ตัด:
    แบบ @a5/@a6 ไม่ตัดท่อนนั้นต่อ ส่วนค่าตั้ง (หน้าใหญ่กว่า A4 ต้องตัด) ใช้วิธีของแบบ x
    แบบ x: ตัดตรงแถบที่หมึกน้อยสุดช่วงกลาง (40-60%) แล้วให้เหลื่อมกันข้างละ 3% ของด้านยาว ไม่สนว่าผ่าตัวหนังสือไหม"""
    limit, through = CUT[var.rstrip("x")], var.endswith("x")
    g = probe(did, p)
    ink = 255 - g.astype(np.int64)
    ws = None if through else words(did, p)

    def split(box):
        x0, y0, x1, y1 = box
        w, h = x1 - x0, y1 - y0
        if max(w, h) <= limit:
            return [box]
        wide = w >= h
        cut = None if through else gap_cut(ws, box, wide)
        if cut is not None:
            a_, b = ((x0, y0, cut, y1), (cut, y0, x1, y1)) if wide else ((x0, y0, x1, cut), (x0, cut, x1, y1))
        elif through or limit == CUT[""]:
            prof = ink[int(y0 / 2):int(y1 / 2), int(x0 / 2):int(x1 / 2)].sum(axis=0 if wide else 1)
            lo, hi = int(0.4 * len(prof)), int(0.6 * len(prof))
            at = int(np.argmin([int(prof[i:i + 4].sum()) for i in range(lo, hi)]))
            cut = (x0 if wide else y0) + (lo + at + 2) * 2.0
            ov = 0.03 * max(w, h)
            a_, b = ((x0, y0, cut + ov, y1), (cut - ov, y0, x1, y1)) if wide else ((x0, y0, x1, cut + ov), (x0, cut - ov, x1, y1))
        else:
            return [box]
        return split(a_) + split(b)

    h, w = (x * 2.0 for x in g.shape)
    return tuple(split((0.0, 0.0, w, h)))


def fits(w: int, h: int) -> bool:
    return (math.ceil(w / 28) * 28 <= MAX_EDGE and math.ceil(h / 28) * 28 <= MAX_EDGE
            and math.ceil(w / 28) * math.ceil(h / 28) <= MAX_TOKENS)


def png_size(f: Path) -> tuple[int, int]:
    b = f.read_bytes()[:24]
    return int.from_bytes(b[16:20], "big"), int.from_bytes(b[20:24], "big")


_render = threading.Lock()
LONG_SIDE = ("1800", "2048")  # ชนิดรูปที่กำหนดด้านยาวเป็นพิกเซล (typhoon 1.5 กับ typhoon 2) เลขอื่นคือ dpi


def image(did: str, p: int, i: int, box, kind: str, var: str = "") -> tuple[Path, float]:
    """kind: "300" (หรือเลขอื่น) = dpi เท่านั้น, "1800" / "2048" = ด้านยาวเท่านั้นพิกเซล, "claude" = ใหญ่สุดที่ API ไม่ย่อ (ไม่เกิน 300 dpi)"""
    x0, y0, x1, y1 = box
    wpt, hpt = x1 - x0, y1 - y0
    if kind in LONG_SIDE:
        dpi = int(kind) * 72 / max(wpt, hpt)
    elif kind.isdigit():
        dpi = float(kind)
    else:
        lo, hi = 36.0, 300.0
        if fits(round(wpt * hi / 72), round(hpt * hi / 72)):
            lo = hi
        for _ in range(40):
            mid = (lo + hi) / 2
            lo, hi = (mid, hi) if fits(round(wpt * mid / 72), round(hpt * mid / 72)) else (lo, mid)
        dpi = lo
    png = IMG / f"{pkey(did, p)}.{var}t{i}-{kind}.png"
    with _render:
        while not png.exists():
            s = dpi / 72
            subprocess.run(["pdftoppm", "-f", str(p), "-l", str(p), "-png", "-singlefile", "-r", f"{dpi:.3f}",
                            "-x", str(round(x0 * s)), "-y", str(round(y0 * s)),
                            "-W", str(round(wpt * s)), "-H", str(round(hpt * s)),
                            str(B.pdf_for(did)), str(png.with_suffix(""))], check=True)
            if kind == "claude" and not fits(*png_size(png)):
                png.unlink()
                dpi *= 0.995
    return png, round(png_size(png)[0] * 72 / wpt, 1)


# ---- 3. ตัวอ่าน: รับไฟล์รูป คืน (ข้อความ, ข้อมูลการเรียก) ----
def r_tesseract(png: Path):
    r = subprocess.run(["tesseract", str(png), "-", "-l", "tha+eng", "--psm", "3"],
                       capture_output=True, text=True, check=True)
    return r.stdout, {}


def r_typhoon(png: Path):
    """prompt กับค่า sampling เดิมของรอบแรก (ตาม model card) ต่างที่ num_predict 8192 (เดิม 4096) กันตารางยาวโดนตัด"""
    body = {"model": os.environ.get("TYPHOON_MODEL", "scb10x/typhoon-ocr1.5-3b"), "stream": False,
            "messages": [{"role": "user", "content": B.TYPHOON_PROMPT.read_text(encoding="utf-8"),
                          "images": [base64.b64encode(png.read_bytes()).decode()]}],
            "options": {"temperature": 0.1, "top_p": 0.6, "repeat_penalty": 1.1,
                        "num_predict": 8192, "num_ctx": 16384}}
    req = urllib.request.Request("http://localhost:11434/api/chat", json.dumps(body).encode(),
                                 {"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=900) as r:
        j = json.load(r)
    return j["message"]["content"], {"stop": j.get("done_reason"), "out": j.get("eval_count")}


T2_MODEL = os.environ.get("TYPHOON2_MODEL", "SuraponOCR/typhoon-ocr2-2b:bf16")


def r_typhoon2(png: Path):
    """Typhoon OCR 2 (2B) รันในเครื่องผ่าน Ollama เรียกด้วยแพ็กเกจ typhoon-ocr2 ของผู้ทำโมเดลเอง (0.2.0) ไม่ได้ตั้งค่าเอง:
    พรอมป์ อุณหภูมิ 0 เพดานผล 16,384 โทเคน กับ context 40,960 เป็นค่าของแพ็กเกจ รูปด้านยาว 2,048 พิกเซลคือขนาดที่แพ็กเกจ
    ใช้ตอนแปลงหน้า PDF เอง (PDF_LONG_SIDE) โมเดลคือตัวที่ model card ลิงก์ไว้ให้ใช้กับ Ollama แบบ bf16 (ไม่บีบน้ำหนัก)
    ผลของโมเดลเป็น JSON ของชิ้นส่วนหน้า (bbox, category, text) ข้อความที่เอาไปวัดคือทุกชิ้นต่อกันตามลำดับ รวมหัวกระดาษ
    ท้ายกระดาษ และเชิงอรรถ (to_markdown ของแพ็กเกจ แบบ exclude=[]) เหมือนตัวอ่านอื่นที่เขียนทุกอย่างบนหน้า ตัววัดไม่นับ
    หัว/ท้ายกระดาษอยู่แล้ว ค่าตั้งของแพ็กเกจตัดสามชนิดนั้นทิ้ง: เก็บ JSON ดิบไว้ใน out/typhoon2/raw ให้วัดแบบนั้นซ้ำได้
    กติกาพวกนี้ตั้งก่อนเห็นผล"""
    from typhoon_ocr2 import TyphoonOCR
    with TyphoonOCR(base_url="http://localhost:11434", model=T2_MODEL, version="v2", upscale=True, timeout=3600.0) as ocr:
        page = ocr.parse(str(png), exclude=[])[0]
    info = {"stop": page.finish_reason, "elements": len(page.elements), "raw": page.raw}
    if page.parse_error:
        info["parse_error"] = page.parse_error
    return page.markdown, info


def r_claude(model: str):
    def run(png: Path):
        import anthropic
        msg = anthropic.Anthropic(max_retries=4, timeout=300).messages.create(
            model=model, max_tokens=16000,
            messages=[{"role": "user", "content": [
                {"type": "image", "source": {"type": "base64", "media_type": "image/png",
                 "data": base64.b64encode(png.read_bytes()).decode()}},
                {"type": "text", "text": B.OCR_PROMPT}]}])
        if msg.stop_reason == "refusal":  # API ไม่ยอมตอบ ไม่ใช่ผลของการอ่าน: นับเป็นงานพัง รันใหม่ได้
            raise RuntimeError("stop_reason=refusal: API ไม่ยอมตอบคำขอนี้")
        return ("".join(b.text for b in msg.content if b.type == "text"),
                {"in": msg.usage.input_tokens, "out": msg.usage.output_tokens, "stop": msg.stop_reason})
    return run


def r_claude_pdf(model: str):
    """Claude ได้ไฟล์ PDF หน้าเดียว (document block) ไม่ใช่รูป พรอมป์เดียวกับตอนส่งรูป เปลี่ยนแค่ page image เป็น PDF page
    ค่าอื่นเหมือน r_claude ทุกอย่าง จะได้เทียบกันได้"""
    def run(pdf: Path):
        import anthropic
        msg = anthropic.Anthropic(max_retries=4, timeout=300).messages.create(
            model=model, max_tokens=16000,
            messages=[{"role": "user", "content": [
                {"type": "document", "source": {"type": "base64", "media_type": "application/pdf",
                 "data": base64.b64encode(pdf.read_bytes()).decode()}},
                {"type": "text", "text": B.OCR_PROMPT.replace("this page image", "this PDF page")}]}])
        if msg.stop_reason == "refusal":  # API ไม่ยอมตอบ ไม่ใช่ผลของการอ่าน: นับเป็นงานพัง รันใหม่ได้
            raise RuntimeError("stop_reason=refusal: API ไม่ยอมตอบคำขอนี้")
        return ("".join(b.text for b in msg.content if b.type == "text"),
                {"in": msg.usage.input_tokens, "out": msg.usage.output_tokens, "stop": msg.stop_reason})
    return run


class TooBig(Exception):
    pass


def r_paxa(path: Path):
    """Paxa OCR (paxa-ocr-lite-v1 ตัวเดียวที่มี, 6.5 เครดิตต่อหน้า) path = PNG 300 dpi หรือ PDF หน้าเดียว"""
    data = path.read_bytes()
    if len(data) > PAXA_MAX_BYTES:
        raise TooBig(f"ไฟล์ {len(data):,} ไบต์ เกิน {PAXA_MAX_BYTES:,} ที่ Paxa รับ")
    time.sleep(float(os.environ.get("PAXA_SLEEP", "7")))  # แผนฟรี 10 request ต่อนาที แผนที่จ่ายเงินตั้งให้สั้นลงได้
    body = {"model": os.environ.get("PAXA_OCR_MODEL", "paxa-ocr-lite-v1"), "output": "markdown",
            "document": base64.b64encode(data).decode()}
    req = urllib.request.Request("https://api.paxalabs.com/v1/ocr", json.dumps(body).encode(),
                                 {"Content-Type": "application/json", "User-Agent": "fde-101-ocr-bench",
                                  "Authorization": f"Bearer {os.environ['PAXA_API_KEY']}"})
    t0 = time.time()
    try:
        with urllib.request.urlopen(req, timeout=300) as r:
            j = json.load(r)
    except urllib.error.HTTPError as e:
        if e.code == 402:
            raise B.OutOfCredits(e.read().decode(errors="replace")[:200])
        raise RuntimeError(f"HTTP {e.code}: {e.read().decode(errors='replace')[:300]}")
    return ("\n\n".join(pg.get("markdown", "") for pg in j["pages"]),
            {"credits": j["usage"]["credits"], "api_secs": round(time.time() - t0, 1)})


def r_akson(path: Path):
    """AksonOCR-2.0 (โมเดลที่คู่มือแนะนำ, 0.25 เครดิตต่อหน้า) path = PNG 300 dpi หรือ PDF หน้าเดียว
    ส่งไฟล์แบบ multipart ไปที่ /v2/upload ตามคู่มือ (aksonocr.com/docs/api/ocr-v2) API นี้ไม่มีพรอมป์หรือค่าตั้งอื่นให้เลือก
    ลิมิตของโมเดลนี้คือ 20 request ต่อนาที: เว้น 3.2 วินาทีก่อนทุก request ถ้าโดน 429 รอแล้วลองใหม่ไม่เกิน 4 ครั้ง"""
    data = path.read_bytes()
    if len(data) > AKSON_MAX_BYTES:
        raise TooBig(f"ไฟล์ {len(data):,} ไบต์ เกิน {AKSON_MAX_BYTES:,} ที่ Akson รับ")
    pdf = path.suffix == ".pdf"
    bd = "----ocrbench" + hashlib.sha256(data).hexdigest()[:24]
    body = (f'--{bd}\r\nContent-Disposition: form-data; name="model"\r\n\r\n'
            f'{os.environ.get("AKSON_OCR_MODEL", "AksonOCR-2.0")}\r\n'
            f'--{bd}\r\nContent-Disposition: form-data; name="file"; filename="page.{"pdf" if pdf else "png"}"\r\n'
            f'Content-Type: {"application/pdf" if pdf else "image/png"}\r\n\r\n').encode() + data + f"\r\n--{bd}--\r\n".encode()
    for attempt in range(5):
        time.sleep(float(os.environ.get("AKSON_SLEEP", "3.2")))
        req = urllib.request.Request("https://api.aksonocr.com/v2/upload", body,
                                     {"Content-Type": f"multipart/form-data; boundary={bd}", "User-Agent": "ocr-bench",
                                      "X-API-Key": os.environ["AKSON_API_KEY"]})
        t0 = time.time()
        try:
            with urllib.request.urlopen(req, timeout=300) as r:
                j = json.load(r)
            break
        except urllib.error.HTTPError as e:
            msg = e.read().decode(errors="replace")[:300]
            if e.code == 402:
                raise B.OutOfCredits(msg)
            if e.code == 413:
                raise TooBig(f"ไฟล์ {len(data):,} ไบต์ บริการตอบ 413: {msg[:120]}")
            if e.code == 429 and attempt < 4:
                time.sleep(20 * (attempt + 1))
                continue
            raise RuntimeError(f"HTTP {e.code}: {msg}")
    return ("\n\n".join(pg.get("markdown") or "" for pg in j["pages"]),
            {"credits": j["usage"]["pages_processed"] * AKSON_CREDITS_PER_PAGE, "api_secs": round(time.time() - t0, 1),
             "model": j.get("model"), "confidence": j.get("confidence")})


def one_page_pdf(did: str, p: int) -> Path:
    f = IMG / f"{pkey(did, p)}.pdf"
    if not f.exists():
        IMG.mkdir(parents=True, exist_ok=True)
        subprocess.run(["pdfseparate", "-f", str(p), "-l", str(p), str(B.pdf_for(did)), str(f)], check=True)
    return f


def reader(name: str):
    """คืน (ฟังก์ชัน, ชนิดรูป, จำนวนงานพร้อมกัน) หรือ (None, เหตุผล, 0)"""
    name = name.partition("@")[0]
    if name.startswith(("claude:", "claude-pdf:")):
        if not os.environ.get("ANTHROPIC_API_KEY"):
            return None, "ไม่มี ANTHROPIC_API_KEY", 0
        if name.startswith("claude-pdf:"):
            return r_claude_pdf(name.split(":", 1)[1]), "pdf", 4
        return r_claude(name.split(":", 1)[1]), "claude", 4
    if name in ("paxa", "paxa-pdf"):
        if not os.environ.get("PAXA_API_KEY"):
            return None, "ไม่มี PAXA_API_KEY", 0
        return r_paxa, "pdf" if name == "paxa-pdf" else "300", 1
    if name in ("akson", "akson-pdf"):
        if not os.environ.get("AKSON_API_KEY"):
            return None, "ไม่มี AKSON_API_KEY", 0
        return r_akson, "pdf" if name == "akson-pdf" else "300", 1
    if name == "tesseract":
        return r_tesseract, "300", 4
    if name == "typhoon":
        return r_typhoon, "1800", 1
    if name == "typhoon2":
        return r_typhoon2, "2048", 1
    sys.exit(f"ไม่รู้จักตัวอ่าน {name}")


_meta = threading.Lock()


def run(name: str, rows) -> list[str]:
    fn, kind, workers = reader(name)
    if fn is None:
        print(f"  ข้าม {name}: {kind}")
        return []
    d = OUT / rkey(name)
    d.mkdir(parents=True, exist_ok=True)
    mf = d / "meta.json"
    meta = json.loads(mf.read_text(encoding="utf-8")) if mf.exists() else {}
    jobs, failed, stop = [], [], threading.Event()
    dv = DPI_VAR.match(variant(name))
    if dv and kind != "pdf":
        kind = dv.group(1)
    for did, p, _ in rows:
        boxes = [None] if kind == "pdf" else tiles(did, p, cutvar(name))
        for take in range(1, takes_of(name) + 1):
            if take > 1 and not second_take(name, pkey(did, p)):
                continue
            for i, box in enumerate(boxes):
                f = d / f"{pkey(did, p)}.t{i}.{take}.txt"
                if not f.exists():
                    jobs.append((did, p, i, box, f))

    def job(j):
        did, p, i, box, f = j
        if stop.is_set():
            return
        try:
            path, dpi = (one_page_pdf(did, p), None) if kind == "pdf" else image(did, p, i, box, kind, cutvar(name))
            t0 = time.time()
            text, info = fn(path)
        except TooBig as e:  # ข้อจำกัดของบริการ ไม่ใช่งานพัง: บอกแล้วข้าม
            print(f"  ข้าม {name} {f.name}: {e}", flush=True)
            return
        except B.OutOfCredits as e:
            stop.set()
            failed.append(f"{name}: เครดิตหมด หยุดที่ {f.name}: {e}")
            return
        except Exception as e:  # หน้าหนึ่งพัง หน้าอื่นต้องได้ผล: จดไว้ รายงานตอนจบ ไม่กลืน
            failed.append(f"{name} {f.name}: {type(e).__name__}: {str(e)[:200]}")
            return
        f.write_text(text, encoding="utf-8")
        raw = info.pop("raw", None)  # ผลดิบของตัวอ่าน (เช่น JSON ของ typhoon 2) เก็บไว้ข้างไฟล์ข้อความ
        if raw is not None:
            (d / "raw").mkdir(exist_ok=True)
            (d / "raw" / f.with_suffix(".json").name).write_text(raw, encoding="utf-8")
        with _meta:
            meta[f.name] = {"date": time.strftime("%Y-%m-%d"), "secs": info.pop("api_secs", round(time.time() - t0, 1)), **info,
                            **({"px": list(png_size(path)), "dpi": dpi} if kind != "pdf" else {"input": "pdf"})}
            mf.write_text(json.dumps(meta, ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8")
        print(f"  {name} {f.name} {meta[f.name]['secs']}s", flush=True)

    print(f"{name}: {len(jobs)} งาน")
    with ThreadPoolExecutor(workers) as ex:
        list(ex.map(job, jobs))
    return failed


# ---- 4. เฉลยกับการวัด ----
# อักขระควบคุมที่ชั้นข้อความบางเล่มใช้แทนจุดนำหัวข้อ (เช่น U+0007 ในเล่ม SCGP) ไม่ใช่ตัวหนังสือบนหน้า
CTRL = re.compile("[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")
QUOTES = str.maketrans({"“": '"', "”": '"', "‘": "'", "’": "'", "–": "-", "—": "-"})
SUPER = str.maketrans("⁰¹²³⁴⁵⁶⁷⁸⁹", "0123456789")
BULLET = "•●▪◦○■□·"
SKELETON = re.compile("[^ก-ฮa-z0-9]")  # เหลือแต่พยัญชนะไทย ตัวอังกฤษ ตัวเลข
CONS = "".join(chr(c) for c in range(0x0e01, 0x0e2f))  # ก ถึง ฮ


def squash(s: str) -> str:
    """รูปที่ใช้เทียบ "ตรงทุกตัวอักษร" ทั้งฝั่งเฉลยและฝั่งตัวอ่าน: ตัดแท็ก HTML, เลขเชิงอรรถ (1) * ¹ และทุกอย่างใน
    <sup>...</sup> (Claude เขียนเลขเชิงอรรถแบบนี้), Markdown # _ ` |,
    จุดนำหัวข้อ (• ● และ - + * ต้นบรรทัด), ตัวกว้างศูนย์ และช่องว่างทุกชนิด แล้วค่อยรวม ํ + า เป็น ำ (ชั้นข้อความบางหน้า
    เขียน "สํ าหรับ" มีช่องว่างคั่น), เเ เป็น แ, อัญประกาศโค้งกับขีดยาวเป็นแบบตรง ไม่สนตัวพิมพ์เล็กใหญ่
    (ต่อยอดจาก flat() ของ tools/u2_names.py)"""
    s = CTRL.sub("", html.unescape(s)).translate(QUOTES)
    s = re.sub(r"<sup>.*?</sup>", "", s)
    s = re.sub(r"<[^>]+>", "\n", s)
    s = re.sub(r"(?m)^\s*[-+*]\s", "", s)
    s = re.sub(r"\(\d\)|[\*¹²³⁰-₟|#_`​-‍﻿" + BULLET + "]", "", s)
    return B.norm(re.sub(r"\s+", "", s)).replace("เเ", "แ").casefold()


def skel(s: str) -> str:
    """squash() แล้วเหลือแต่พยัญชนะไทย ตัวอังกฤษ และตัวเลข ชั้นข้อความที่สระ/วรรณยุกต์พังหรือหายยังเทียบแบบนี้ได้
    จับได้: คำหาย คำเกิน พยัญชนะผิด  จับไม่ได้: สระกับวรรณยุกต์ผิด"""
    return SKELETON.sub("", squash(s))


def notes() -> dict[tuple[str, str], str]:
    """key_notes.tsv: หน้า, ชนิด (cell|name|num|row|line), ท่อนตามที่ key check พิมพ์ออกมา, คำตัดสิน (ok|drop), เหตุผล
    row = ป้ายของแถวตาราง (เหลือแต่พยัญชนะ), line = หน่วยของหน้าร้อยแก้ว, name ของชั้น lost = ชื่อเหลือแต่พยัญชนะ"""
    f = BENCH / "key_notes.tsv"
    if not f.exists():
        return {}
    return {(r[0], r[2]): r[3] for r in (l.split("\t") for l in f.read_text(encoding="utf-8").splitlines()[1:]) if len(r) >= 4}


EDGE = " \t0123456789.,()%:;/-"
AM_SPLIT = re.compile("\u0e4d([\u0e48-\u0e4b])\u0e32")   # ํ + วรรณยุกต์ + า (เช่น "สมํ่าเสมอ") = วรรณยุกต์ + ำ
FENCE = re.compile(r"(?m)^\s*```[A-Za-z]*\s*$")            # ```markdown ที่ตัวอ่านบางตัวครอบผลไว้ ไม่ใช่ข้อความของหน้า
MD_ESC = re.compile(r"\\([!-/:-@\[-`{-~])")               # \. \* \( ของ Markdown: typhoon เขียน "4\." กับ "\*" ตัวหนังสือถูก โดนนับผิดเพราะ backslash


MATH = re.compile(r"\$([^$\n]{0,24}[\^_][^$\n]{0,24})\$")  # $3^3$ กับ 3$^{3}$: เลขยก/เลขห้อยที่ตัวอ่านเขียนแบบ LaTeX (Akson, typhoon 2)


def clean_out(text: str, k: str = "") -> str:
    """ผลของตัวอ่านก่อนวัด: ตัดรั้ว ``` กับ backslash ที่ Markdown ใช้ escape เครื่องหมาย, เลขยก/เลขห้อยที่เขียนแบบ LaTeX
    ($3^3$ -> 33 เหมือนที่ same_form() ทำกับ ³) แล้วเปลี่ยนคำที่หน้า k พิมพ์ผิดเป็นคำที่ถูก (typos)"""
    text = MATH.sub(lambda m: re.sub(r"[\^_{}]", "", m.group(1)), text)
    return untypo(k, MD_ESC.sub(r"\1", FENCE.sub("", text)))


def same_form(s: str) -> str:
    """ต่อจาก bare() ของรอบแรก ทั้งฝั่งเฉลยและฝั่งตัวอ่าน: รวม ํ + า ที่เคยมีช่องว่างคั่น, อัญประกาศโค้ง/ขีดยาวเป็นแบบตรง,
    เลขยก ¹²³ เป็นเลขธรรมดา และตัดจุดนำหัวข้อ (• ●) ทิ้ง: ชั้นข้อความบางหน้าไม่มีจุดที่พิมพ์อยู่บนกระดาษ ตัวอ่านที่เขียน
    จุดตามที่เห็นเลยโดนนับผิด (bare() ตัดให้แค่ - + * ต้นบรรทัด)"""
    s = AM_SPLIT.sub("\\1\u0e33", s).replace("\u0e4d\u0e32", "\u0e33").translate(QUOTES).translate(SUPER)
    return re.sub("[" + BULLET + "]", "", CTRL.sub("", s))


def sk_form(s: str) -> str:
    """รูปพยัญชนะของหน้าร้อยแก้ว: รับข้อความที่ผ่าน bare() + same_form() แล้ว"""
    return SKELETON.sub("", s.casefold())


def _nd(line: str) -> str:
    return re.sub(r"\d", "", SKELETON.sub("", B.norm(line).casefold()))


def _lines(t: str) -> list[str]:
    return [l for l in t.splitlines() if l.strip() and not l.strip().startswith("#MARKER")]


HEAD_ZONE, TAIL_ZONE = 6, 4


@functools.lru_cache(maxsize=None)
def _edges(did: str, p: int, fix: bool) -> frozenset:
    ls = _lines(key_form(did, p, fix))
    return frozenset(_nd(l) for l in ls[:HEAD_ZONE] + ls[-TAIL_ZONE:])


def running(did: str, p: int, lines: list[str]) -> tuple[list[str], list[str]]:
    """หัวกระดาษกับท้ายกระดาษของหน้านี้: บรรทัดบนสุดที่ติดกัน (ไม่เกิน 6) กับล่างสุดที่ติดกัน (ไม่เกิน 4) ที่เป็น
    เลขหน้า (ตัวอักษรไม่ถึง 3 ตัว มีตัวเลข ยาวไม่เกิน 12 ตัว เช่น "26", "108 of 238") หรือพยัญชนะของบรรทัด (ไม่นับตัวเลข)
    ไปตรงกับบรรทัดขอบของอย่างน้อย 3 หน้า ใน 10 หน้าข้างเคียงของเล่มเดียวกัน เทียบด้วยพยัญชนะ เลยใช้กับเล่มที่ชั้นข้อความพังได้
    หัว/ท้ายกระดาษไม่อยู่ในเฉลยของหน้าร้อยแก้ว: บางเล่มมีเลขหน้าเดิมหรือหัวกระดาษเดิมซ่อนอยู่ในชั้นข้อความ มองไม่เห็นบนหน้า"""
    fix = LAYER.get(pkey(did, p)) == "fix"
    near = [_edges(did, q, fix) for q in range(max(1, p - 5), min(B.DOCS[did]["pages"], p + 5) + 1) if q != p]

    def is_running(l: str) -> bool:
        n = _nd(l)
        if len(n) < 3:
            return bool(re.search(r"\d", l)) and len(l.strip()) <= 12
        return sum(n in e for e in near) >= 3
    head, tail = [], []
    for l in lines[:HEAD_ZONE]:
        if not is_running(l):
            break
        head.append(l)
    for l in reversed(lines[-TAIL_ZONE:]):
        if not is_running(l):
            break
        tail.insert(0, l)
    return head, tail


def key_units(did: str, p: int, drop: dict) -> tuple[list[str], int]:
    """เฉลยของหน้าร้อยแก้ว เป็นหน่วย: บรรทัดของชั้นข้อความ ตัดหัว/ท้ายกระดาษ (running) แล้วแบ่งที่ช่องว่าง 2 ตัวขึ้นไป
    (สองคอลัมน์ที่อยู่บรรทัดเดียวกันไม่ใช่ข้อความต่อเนื่อง) แต่ละหน่วยผ่าน bare() + same_form() แก้ตาม KEY_FIXES ของรอบแรก
    หน่วยที่ key_notes.tsv บอกว่าไม่มีบนรูป (line, drop) เอาออก
    คืน (หน่วย, จำนวนพยัญชนะของทั้งหน้ารวมหัว/ท้ายกระดาษ ไว้เช็คว่าตัวอ่านเขียนเกินหน้าไหม)"""
    k = pkey(did, p)
    t = B.norm(key_text(did, p))
    lines = _lines(t)
    head, tail = running(did, p, lines) if len(lines) >= 12 else ([], [])
    units = []
    for line in lines[len(head):len(lines) - len(tail)]:
        for seg in re.split(" {2,}", line.strip()):
            u = same_form(B.bare(seg))
            for kk, wrong, right, _ in B.KEY_FIXES:
                if kk == k:
                    u = u.replace(wrong, right)
            if re.search("[0-9A-Za-zก-๙]", u) and drop.get((k, u)) != "drop":  # ขีดหรือจุดนำหัวข้อโดดๆ ไม่ใช่หน่วย
                units.append(u)
    return units, len(sk_form(same_form(B.bare(t))))


def key_rows(t: str) -> list[tuple[str, tuple[str, ...]]]:
    """แถวของตารางในชั้นข้อความ: บรรทัดที่ขึ้นด้วยป้าย (พยัญชนะไทย/ตัวอังกฤษ >= 4 ตัว) ตามด้วยตัวเลข (NUM) >= 2 ตัว
    และหลังตัวเลขตัวแรกไม่มีข้อความยาวอีก (กันบรรทัดที่สองตารางวางชนกัน) คืน [(ป้ายเหลือแต่พยัญชนะ, (เลข, ...))] ไม่ซ้ำ
    บรรทัดที่เลขทุกตัวเป็นปี (25xx หรือ 20xx) คือหัวคอลัมน์ ไม่ใช่แถวข้อมูล: ตัวอ่านที่เขียนปีไว้คนละแถวกับป้ายทำตารางถูกแล้ว
    (ผู้ตรวจทานอิสระเจอ: แถวเดียวที่ Paxa โดนนับว่าไม่ครบในชั้น ok คือแถวแบบนี้)"""
    out = {}
    for line in t.splitlines():
        m = B.NUM.search(line)
        if not m:
            continue
        raw = B.NUM.findall(line)
        nums = tuple(n.replace(",", "") for n in raw)
        label = _nd(line[:m.start()])
        if len(nums) >= 2 and len(label) >= 4 and len(_nd(line[m.start():])) < 4 \
                and not all(YEAR.fullmatch(n) for n in raw):
            out[(label, nums)] = None
    return list(out)


YEAR = re.compile(r"(25|20)\d\d")


def amount(line: str) -> bool:
    return any(len(re.sub(r"\D", "", n)) > 3 and not YEAR.fullmatch(n) for n in B.NUM.findall(line))
ROWSPAN = re.compile(r"rowspan\s*=\s*[\"']?(\d+)", re.I)


def out_rows(text: str) -> list[tuple[str, set[str]]]:
    """แถวในผลของตัวอ่าน: <tr> ของตาราง HTML หนึ่งแถว (ช่องที่ rowspan ลงมา นับเป็นของแถวล่างด้วย) กับบรรทัดที่เหลือ
    บรรทัดละแถว (ตาราง Markdown ของ Paxa หรือข้อความล้วนของ tesseract) คืน [(พยัญชนะของแถว, เลขในแถว)]"""
    rows: list[str] = []

    def table(m: re.Match) -> str:
        carry: list[list] = []  # [ข้อความ, เหลืออีกกี่แถว]
        for tr in re.findall(r"<tr[^>]*>(.*?)</tr>", m.group(0), re.S | re.I):
            cells = re.findall(r"<t[dh]([^>]*)>(.*?)</t[dh]>", tr, re.S | re.I)
            rows.append(" ".join([c[1] for c in cells] + [c[0] for c in carry]))
            carry = [[x, n - 1] for x, n in carry if n > 1]
            for attr, body in cells:
                sp = ROWSPAN.search(attr)
                if sp and int(sp.group(1)) > 1:
                    carry.append([body, int(sp.group(1)) - 1])
        return "\n"
    rest = re.sub(r"<table.*?</table>", table, text, flags=re.S | re.I)
    rows += rest.splitlines()
    out = []
    for r in rows:
        p_ = B.plain(r)
        nums = {n.replace(",", "") for n in B.NUM.findall(p_)}
        if nums:
            out.append((_nd(squash(r)), nums))
    return out


def key_of(did: str, p: int, grp: str, drop: dict) -> dict:
    """เฉลยของหน้านี้ตามสภาพชั้นข้อความ: ok = ชั้นข้อความ, fix = ชั้นข้อความที่ซ่อมด้วยกฎแล้ว (วัดได้ทุกอย่างเหมือน ok),
    lost = ตัวอักษรหายจากชั้นข้อความ วัดได้แค่สิ่งที่ไม่พังไปด้วย: ตัวเลข กับพยัญชนะ (units เทียบแบบ sk_form, names_sk, rows)"""
    k = pkey(did, p)
    lost = LAYER.get(k, "ok") == "lost"
    keep = lambda xs: sorted(x for x in xs if drop.get((k, x)) != "drop")  # noqa: E731
    if grp == "chart":
        gold = [l.split("\t")[1] for l in HAND[k].read_text(encoding="utf-8").splitlines() if l.strip()]
        return {"names": sorted({squash(g) for g in gold if THAI.search(g)}),
                "latin": sorted({squash(g) for g in gold if not THAI.search(g)})}
    t = B.norm(key_text(did, p))
    # หัวกระดาษ ท้ายกระดาษ แถบเมนู เลขหน้า ไม่ใช่เนื้อหา: ตัวอ่านที่ข้ามไม่โดนนับ ทุกตัววัดใช้ body (เดิมตัดให้แค่ร้อยแก้วกับแถว)
    # ตารางต่อเนื่องหลายหน้า แถวล่างสุด (เช่น "มูลค่าตามบัญชีสุทธิ ...") ซ้ำกับหน้าข้างเคียงจนดูเหมือนท้ายกระดาษ
    # บรรทัดขอบที่มีจำนวนเงิน (เลขเกิน 3 หลักที่ไม่ใช่ปี) คือแถวข้อมูล เก็บไว้ หัว/ท้ายกระดาษจริงมีแค่ปีกับเลขหน้า
    ls = _lines(t)
    head, tail = running(did, p, ls) if len(ls) >= 12 else ([], [])
    nh = next((i for i, l in enumerate(head) if amount(l)), len(head))
    nt = next((i for i, l in enumerate(reversed(tail)) if amount(l)), len(tail))
    body = "\n".join(ls[nh:len(ls) - nt])
    # พยัญชนะที่ไม่มีเลยในชั้นข้อความของหน้านี้: ตัววัดจากพยัญชนะจะตัดตัวพวกนี้ออกจากผลของตัวอ่านก่อนเทียบ
    # บางเล่มฟอนต์ทำพยัญชนะหายทั้งตัว (เช่น ธ ในเล่ม RATCH: "สิทธิ" เหลือ "สิท ิ") ไม่ตัดออกทุกตัวอ่านจะโดนนับผิดเท่ากันทุกที่ที่มีตัวนั้น
    # ราคาที่จ่าย: ตัวอ่านที่เขียนพยัญชนะซึ่งไม่มีบนหน้านั้นจริงๆ จะไม่โดนนับ
    present = set(skel(t))
    out: dict = {"nums": set(keep({n.replace(",", "") for n in B.NUM.findall(body)})), "page": k,
                 "nums_all": {n.replace(",", "") for n in B.NUM.findall(t)},  # เลขที่ตัวอ่านเขียนจากหัว/ท้ายกระดาษไม่ใช่เลขที่แต่งเอง
                 "dead": "".join(c for c in CONS if c not in present)}
    if grp == "text":
        out["units"], out["sk_all"] = key_units(did, p, drop)
        out["full"] = not lost
    elif not lost:
        cells = {squash(seg.strip(EDGE)) for line in body.splitlines() for seg in re.split("\t+| {2,}|[" + BULLET + "]", line)
                 if len(B.LETTER.findall(seg)) >= 6}
        out["cells"] = keep(c for c in cells if len(c) <= 60)
    if grp == "table" and len(tiles(did, p)) == 1:  # หน้าที่ส่งเป็นสองท่อน แถวโดนตัดกลาง วัดแบบนี้ไม่ได้
        out["rows"] = [r for r in key_rows(body) if all(n in out["nums"] for n in r[1]) and drop.get((k, r[0])) != "drop"]
    if grp == "names":
        if lost:
            out["names_sk"] = keep(sk_names_in(body))
        else:
            out["names"] = keep(names_in(body))
            out["names_sk"] = keep({SKELETON.sub("", n) for n in out["names"]})
    return out


@functools.lru_cache(maxsize=None)
def words(did: str, p: int):
    """คำกับกล่อง (pt) ตามลำดับของ pdftotext -tsv (ตัดจุลภาคออก ให้ตรงกับรูปของตัวเลขในเฉลย)"""
    r = subprocess.run(["pdftotext", "-tsv", "-f", str(p), "-l", str(p), str(B.pdf_for(did)), "-"],
                       capture_output=True, text=True, check=True)
    out = []
    for line in r.stdout.splitlines()[1:]:
        c = line.split("\t")
        if len(c) >= 12 and c[0] == "5":
            out.append((squash(c[11]).replace(",", ""), float(c[6]), float(c[7]), float(c[8]), float(c[9])))
    return tuple(out)


def locate(ws, item: str, loose: bool = False):
    """กล่องที่ครอบคำต่อเนื่องซึ่งต่อกันแล้วมีท่อนนี้อยู่ ไม่เจอคืน None  loose=True เทียบแค่พยัญชนะ (ใช้หาตำแหน่ง ไม่ใช้วัด)"""
    f = (lambda x: SKELETON.sub("", x)) if loose else (lambda x: x)
    joined, owner = "", []
    for i, (w, *_) in enumerate(ws):
        joined += f(w)
        owner += [i] * len(f(w))
    it = f(item.casefold())
    at = joined.find(it) if it else -1
    if at < 0:
        return None
    use = ws[owner[at]:owner[at + len(it) - 1] + 1]
    return (min(w[1] for w in use), min(w[2] for w in use),
            max(w[1] + w[3] for w in use), max(w[2] + w[4] for w in use))


def whole_only(did: str, p: int, key: dict, boxes) -> dict:
    """เฉลยสำหรับตัวอ่านที่ได้หน้าเป็นท่อนเล็ก (แบบการตัด @a5 @a6 @x ...): ท่อนที่เส้นตัดผ่ากลาง (กล่องของมันไม่อยู่ในท่อนไหน
    ครบทั้งกล่อง) เอาออกจากเฉลยของตัวอ่านนั้น ไม่งั้นจะโทษตัวอ่านในสิ่งที่การตัดรูปของเราทำเอง ท่อนที่หาตำแหน่งไม่เจอเก็บไว้
    ตัววัดที่ต้องเห็นทั้งหน้า (แถวตาราง) ไม่ใช้กับตัวอ่านพวกนี้"""
    ws = words(did, p)
    inside = lambda b: any(b[0] >= x0 - 1 and b[1] >= y0 - 1 and b[2] <= x1 + 1 and b[3] <= y1 + 1  # noqa: E731
                           for x0, y0, x1, y1 in boxes)
    out, split, lost = dict(key), 0, 0
    for f in ("names", "latin", "cells", "nums"):
        if f not in key:
            continue
        keep = []
        for c in sorted(key[f]):
            b = locate(ws, c) or locate(ws, c, loose=True)
            lost += b is None
            if b is None or inside(b):
                keep.append(c)
            else:
                split += 1
        out[f] = set(keep) if isinstance(key[f], set) else keep
    out.pop("rows", None)
    if "names_sk" in out and "names" in out:
        out["names_sk"] = sorted({SKELETON.sub("", n) for n in out["names"]})
    out["split"], out["unlocated"] = split, lost
    return out


_INFIX: dict = {}


def infix(u: str, y: np.ndarray) -> int:
    """edit distance ระหว่าง u กับท่อนที่เหมือน u ที่สุดในข้อความ y (เริ่มและจบตรงไหนของ y ก็ได้ ไม่เสียแต้ม)
    ตารางเดียวกับ edits() ของรอบแรก ต่างกันที่แถวแรกเป็น 0 ทั้งแถว และคำตอบคือค่าน้อยสุดของแถวสุดท้าย"""
    if not len(y):
        return len(u)
    j = np.arange(len(y) + 1)
    row = np.zeros(len(y) + 1, dtype=np.int64)
    for i, c in enumerate(u, 1):
        cur = np.empty_like(row)
        cur[0] = i
        cur[1:] = np.minimum(row[:-1] + (y != ord(c)), row[1:] + 1)
        row = np.minimum.accumulate(cur - j) + j
    return int(row.min())


def infix_all(units: list[str], o: str) -> list[int]:
    """infix() ของทุกหน่วยกับผลของตัวอ่าน จำผลไว้ในไฟล์ (corpus-v2/raw/bench2/infix-cache.json ไม่ commit)"""
    f = IMG / "infix-cache.json"
    if not _INFIX:
        _INFIX.update(json.loads(f.read_text()) if f.exists() else {"": []})
    h = hashlib.sha1(("\x01".join(units) + "\0" + o).encode()).hexdigest()
    if h not in _INFIX:
        y = np.frombuffer(o.encode("utf-32-le"), dtype=np.uint32)
        _INFIX[h] = [infix(u, y) for u in units]
        _INFIX["_dirty"] = 1
    return _INFIX[h]


def save_infix() -> None:
    if _INFIX.pop("_dirty", 0):
        IMG.mkdir(parents=True, exist_ok=True)
        put(IMG / "infix-cache.json", json.dumps(_INFIX))


def nearest(item: str, sq: str) -> tuple[int, str]:
    """ท่อนในผลของตัวอ่านที่ใกล้ชื่อนี้ที่สุด คืน (ระยะแก้ไข, ท่อนนั้น) ใช้ตารางเดียวกับ infix() คือลองทุกตำแหน่งในผล
    รุ่นแรกยึดท่อนร่วมที่ยาวสุดจุดแรกจุดเดียว หน้าที่หลายชื่อขึ้นต้นเหมือนกัน (ไทยพนาดร ไทยพนาราม ไทยพนาบูรณ์) เลยไปเทียบกับ
    ชื่ออื่นในหน้า แล้วนับชื่อที่ผิดตัวเดียวเป็น "ชื่ออื่น" ชื่อที่ต่างเกินครึ่งคืนท่อนว่าง (ไม่มีท่อนไหนในผลที่เรียกว่าใกล้ได้)"""
    if not sq:
        return len(item), ""
    y = np.frombuffer(sq.encode("utf-32-le"), dtype=np.uint32)
    j = np.arange(len(y) + 1)
    row = np.zeros(len(y) + 1, dtype=np.int64)
    for i, c in enumerate(item, 1):
        cur = np.empty_like(row)
        cur[0] = i
        cur[1:] = np.minimum(row[:-1] + (y != ord(c)), row[1:] + 1)
        row = np.minimum.accumulate(cur - j) + j
    end = int(row.argmin())
    d = int(row[end])
    if d > len(item) // 2:
        return d, ""
    best = (len(item), "")
    for ln in range(max(1, len(item) - d), len(item) + d + 1):  # ท่อนที่ดีสุดจบที่ end และยาวต่างจากชื่อไม่เกิน d
        w = sq[max(0, end - ln):end]
        dd = B.edits(item, w)
        if dd < best[0]:
            best = (dd, w)
    return best


SLIP = 2  # ชื่อที่ต่างจากเฉลยไม่เกินกี่ตัวอักษร นับเป็น "ผิดตัวสองตัว" เกินนั้นคือเป็นชื่ออื่นหรือหายไป


def measure(text: str, key: dict, single: bool = True) -> dict:
    """single=False: หน้านี้ส่งเป็นหลายท่อน ท่อนอาจเหลื่อมกัน เลยไม่คิด cer (ข้อความซ้ำจะโดนนับผิด) ตัววัดอื่นไม่สนลำดับและการซ้ำ"""
    text = clean_out(text, key.get("page", ""))
    sq = squash(text)
    m: dict = {f: key[f] for f in ("split", "unlocated") if f in key}
    undead = (lambda x: re.sub("[" + key["dead"] + "]", "", x)) if key.get("dead") else (lambda x: x)
    if "nums" in key:
        nums = {n.replace(",", "") for n in B.NUM.findall(B.plain(text))}
        m.update(num_ref=len(key["nums"]), num_missed=sorted(key["nums"] - nums),
                 num_extra=sorted(nums - key.get("nums_all", key["nums"])))
    for f in ("cells", "names", "latin"):
        if f in key:
            m[f + "_ref"] = len(key[f])
            m[f + "_missed"] = [c for c in key[f] if c not in sq]
    if "names" in key:  # ชื่อที่ผิด: ผิดตัวสองตัว หรือเป็นชื่ออื่น/หายไป
        near = {c: nearest(c, sq) for c in m["names_missed"]}
        m["names_far"] = [c for c in m["names_missed"] if near[c][0] > SLIP]
        m["names_wrote"] = {c: near[c][1] for c in m["names_missed"]}
    if "names_sk" in key:
        sks = undead(SKELETON.sub("", sq))
        m.update(names_sk_ref=len(key["names_sk"]), names_sk_missed=[c for c in key["names_sk"] if c not in sks])
    if "rows" in key:
        rows = [(undead(rs), rn) for rs, rn in out_rows(text)]
        m.update(rows_ref=len(key["rows"]),
                 rows_missed=[lab for lab, ns in key["rows"] if not any(lab in rs and set(ns) <= rn for rs, rn in rows)])
    if single and "units" in key:  # ร้อยแก้ว: แต่ละหน่วยของเฉลยไปหาท่อนที่เหมือนที่สุดในผล ไม่สนลำดับการอ่าน
        o = same_form(B.bare(text))
        # ต่างตั้งแต่ครึ่งขึ้นไป = ตัวอ่านไม่ได้เขียนหน่วยนี้ คิดผิดเต็มความยาวของหน่วย: infix() ของหน่วยที่ไม่มีในผลเลย
        # ยังไปจับคู่กับข้อความอื่นได้ราวหนึ่งในสี่ ไม่คิดเต็มตัวอ่านที่ข้ามทั้งย่อหน้าจะดูดีกว่าตัวที่อ่านผิด
        gone = lambda us, d: [u for u, x in zip(us, d) if 2 * x >= len(u)]  # noqa: E731
        cost = lambda us, d: sum(len(u) if 2 * x >= len(u) else x for u, x in zip(us, d))  # noqa: E731
        if key["full"]:
            d = infix_all(key["units"], o)
            m.update(edits=cost(key["units"], d), ref_chars=sum(map(len, key["units"])), units_missed=gone(key["units"], d))
        so = undead(sk_form(o))
        sk = [(u, sk_form(u)) for u in key["units"] if sk_form(u)]
        d = infix_all([x for _, x in sk], so)
        m.update(sk_edits=cost([x for _, x in sk], d), sk_ref=sum(len(x) for _, x in sk), sk_out=len(so), sk_all=key["sk_all"],
                 sk_units_missed=[u for (u, x), dd in zip(sk, d) if 2 * dd >= len(x)])
    return m


def family(name: str) -> str:
    name = name.partition("@")[0]
    return "paxa" if name.startswith("paxa") else "claude" if name.startswith("claude") else "akson" if name.startswith("akson") else name


def collect(rows) -> dict:
    drop = notes()
    names = sorted(d.name for d in OUT.iterdir() if d.is_dir()) if OUT.exists() else []
    res: dict = {"pages": {pkey(d, p): g for d, p, g in rows}, "layer": {pkey(d, p): LAYER[pkey(d, p)] for d, p, g in rows},
                 "readers": {}, "key_check": {}}
    texts: dict = {}  # (reader, page, take) -> text
    for rk in names:
        if not (OUT / rk / "meta.json").exists():  # โฟลเดอร์ของตัวอ่านที่ยังไม่มีผลสักไฟล์
            continue
        meta = json.loads((OUT / rk / "meta.json").read_text(encoding="utf-8"))
        for did, p, grp in rows:
            k = pkey(did, p)
            n_t = 1 if is_pdf(rk) else len(tiles(did, p, cutvar(rk)))
            take = 1
            while all((OUT / rk / f"{k}.t{i}.{take}.txt").exists() for i in range(n_t)):
                fs = [OUT / rk / f"{k}.t{i}.{take}.txt" for i in range(n_t)]
                texts[(rk, k, take)] = "\n\n".join(f.read_text(encoding="utf-8") for f in fs)
                ms = [meta[f.name] for f in fs]
                info = {"secs": round(sum(x.get("api_secs", x["secs"]) for x in ms), 1), "tiles": n_t}
                for f_ in ("in", "out", "credits"):
                    if any(f_ in x and x[f_] is not None for x in ms):
                        info[f_] = round(sum(x.get(f_) or 0 for x in ms), 2)
                if any(x.get("stop") in ("max_tokens", "length") for x in ms):
                    info["cut_off"] = True
                if any(x.get("slept") for x in ms):     # เครื่องหลับระหว่างอ่าน: ข้อความใช้ได้ เวลาใช้ไม่ได้
                    info["slept"] = True
                if "dpi" in ms[0]:
                    info["dpi"] = ms[0]["dpi"]
                res["readers"].setdefault(rk, {}).setdefault(k, []).append(info)
                take += 1
    for did, p, grp in rows:
        k = pkey(did, p)
        key = key_of(did, p, grp, drop)
        keys = {"": key}
        for v in {cutvar(rk) for (rk, kk, _) in texts if kk == k} - {""}:
            keys[v] = whole_only(did, p, key, tiles(did, p, v))
        mine = {(rk, t): measure(tx, keys[cutvar(rk)], single=res["readers"][rk][k][t - 1]["tiles"] == 1)
                for (rk, kk, t), tx in texts.items() if kk == k}
        # เลขที่ตัวอ่านเขียนเอง: ไม่อยู่ในชั้นข้อความ และไม่มีตัวอ่านตระกูลอื่นเขียนเลขเดียวกัน
        extra = {rt: set(m["num_extra"]) for rt, m in mine.items() if "num_extra" in m}
        for (rk, t), m in mine.items():
            if (rk, t) in extra:
                others = set().union(*[v for (r2, _), v in extra.items() if family(r2) != family(rk) and not is_pdf(r2)])
                m["num_solo"] = len(extra[(rk, t)] - others)
                m["num_extra"] = len(extra[(rk, t)])
            res["readers"][rk][k][t - 1].update(m)
        # ตรวจเฉลย: ท่อนที่ไม่มีตัวอ่านจากรูปตัวไหนเขียนตรงเลย ดูเฉพาะตัวอ่านที่ได้หน้าเต็มแบบค่าตั้ง และไม่นับ tesseract:
        # มันต่อหัวคอลัมน์ที่อยู่ติดกันเป็นท่อนเดียวเหมือนชั้นข้อความ เลยยืนยันท่อนที่เป็นของสองช่องได้ทั้งที่ท่อนนั้นไม่ใช่ช่องจริง
        chk = {}
        full = [m for (rk, _), m in mine.items() if not variant(rk) and family(rk) != "tesseract" and not is_pdf(rk)]
        for f, miss in (("cells", "cells_missed"), ("names", "names_missed"), ("nums", "num_missed"),
                        ("names_sk", "names_sk_missed"), ("rows", "rows_missed"),
                        ("units", "units_missed" if key.get("full") else "sk_units_missed")):
            if f in key and full:
                items = [r[0] for r in key[f]] if f == "rows" else sorted(key[f])
                un = [c for c in items if all(c in m.get(miss, ()) for m in full)]
                if un:
                    chk[f + "_unconfirmed"] = [{"text": c, "note": drop.get((k, c), "")} for c in un]
        if chk:
            res["key_check"][k] = chk
        for (rk, t), m in mine.items():
            e = res["readers"][rk][k][t - 1]
            for f in ("num_missed", "units_missed", "sk_units_missed"):
                if f in e:
                    e[f] = len(e[f])
    save_infix()
    # อ่านสองรอบได้ข้อความเดิมทุกไบต์กี่หน้า
    res["same_takes"] = {}
    for rk in names:
        ks = [kk for (r, kk, t) in texts if r == rk and t == 2]
        if ks:
            res["same_takes"][rk] = [sum(texts[(rk, kk, 1)] == texts[(rk, kk, 2)] for kk in ks), len(ks)]
    res["key_notes"] = {"drop": sum(v == "drop" for (k, _), v in drop.items() if k in res["pages"]),
                        "ok": sum(x["note"] == "ok" for v in res["key_check"].values() for f in v.values() for x in f)}
    return res


# ---- 5. ตาราง ----
def pages_of(res, grp: str, layers=None) -> list[str]:
    return [k for k, g in res["pages"].items() if g == grp and (layers is None or res["layer"][k] in layers)]


def having(res, ks, field: str) -> list[str]:
    """หน้าในชุด ks ที่มีตัววัดนี้ (แถวตารางไม่มีในหน้าที่ส่งเป็นหลายท่อน)"""
    return [k for k in ks if any(field in e for by in res["readers"].values() for e in by.get(k, [])[:1])]


def pooled(res, rk, ks, take, num, den):
    """รวมทุกหน้าในชุด ks ก่อนหาร คืน None ถ้ารอบนี้ไม่ครบทุกหน้า"""
    by = res["readers"][rk]
    if not ks or any(len(by.get(k, [])) < take for k in ks):
        return None
    try:
        n = sum(num(by[k][take - 1]) for k in ks)
        d = sum(den(by[k][take - 1]) for k in ks) if den else len(ks)
    except KeyError:
        return None
    return n, d


def cell(res, rk, ks, num, den, fmt):
    vals = []
    for take in (1, 2, 3):
        v = pooled(res, rk, ks, take, num, den)
        if v is None:
            break
        vals.append(fmt(*v))
    return "-" if not vals else vals[0] if len(set(vals)) == 1 else " / ".join(vals)


def per_page(res, rk, ks, num, den):
    """(ตัวตั้ง, ตัวหาร) ต่อหน้า เฉลี่ยทุกรอบที่มี คืน None ถ้ามีหน้าไหนไม่มีผล"""
    by = res["readers"].get(rk, {})
    try:
        rows = [(statistics.mean(num(e) for e in by[k]), statistics.mean(den(e) for e in by[k])) for k in ks]
    except (KeyError, statistics.StatisticsError):
        return None
    return np.array(rows, dtype=float) if rows else None


BOOT_N, BOOT_SEED = 4000, 20261214


def boot(res, rk, ks, num, den, other=None):
    """ช่วง 95% ของอัตรา (ตัวตั้งรวม / ตัวหารรวม) จากการสุ่มหน้าซ้ำแบบใส่คืน BOOT_N ครั้ง หน่วยที่สุ่มคือหน้า
    สุ่มแยกในแต่ละชั้นข้อความ (จำนวนหน้าของแต่ละชั้นเท่าเดิมทุกครั้ง เพราะเราเลือกหน้าแยกชั้นมาตั้งแต่ต้น)
    other = ตัวอ่านอีกตัว: คืนช่วงของผลต่าง (ตัวนี้ ลบ อีกตัว) โดยสุ่มหน้าชุดเดียวกันทั้งสองตัว
    คืน (ค่า, ล่าง, บน) หรือ None"""
    x = per_page(res, rk, ks, num, den)
    y = per_page(res, other, ks, num, den) if other else None
    if x is None or (other and y is None) or x[:, 1].sum() == 0:
        return None
    rng, strata = np.random.default_rng(BOOT_SEED), {}
    for i, k in enumerate(ks):
        strata.setdefault(res["layer"][k], []).append(i)
    idx = np.concatenate([np.array(g)[rng.integers(0, len(g), (BOOT_N, len(g)))] for g in strata.values()], axis=1)
    rate = lambda z: z[idx, 0].sum(1) / np.maximum(z[idx, 1].sum(1), 1e-9)  # noqa: E731
    r, point = rate(x), x[:, 0].sum() / x[:, 1].sum()
    if other:
        r, point = r - rate(y), point - y[:, 0].sum() / y[:, 1].sum()
    lo, hi = np.percentile(r, [2.5, 97.5])
    return float(point), float(lo), float(hi)


def table(res) -> str:
    L = lambda f: (lambda e: len(e[f]))  # noqa: E731
    G = lambda f: (lambda e: e[f])       # noqa: E731
    pct = lambda a_, b: f"{100 * a_ / b:.2f}" if b else "-"  # noqa: E731
    cnt = lambda a_, b: f"{a_}/{b}"            # noqa: E731
    full_l, all_l = ("ok", "fix"), LAYERS
    P = lambda g, ls=None: pages_of(res, g, ls)  # noqa: E731
    R = lambda ls=None: having(res, P("table", ls), "rows_ref")  # noqa: E731  หน้าตารางที่วัดแถวได้
    order = ["claude_claude-opus-5-5", "claude-pdf_claude-opus-5-5", "claude_claude-haiku-5-5", "claude-pdf_claude-haiku-5-5",
             "paxa", "paxa-pdf", "akson", "akson-pdf", "typhoon2", "typhoon", "tesseract"]

    def baht_of(rk, first):
        if rk.startswith(("claude_", "claude-pdf_")):
            pi, po = B.PRICE_PER_M[rk.split("_", 1)[1].partition("@")[0]]
            return statistics.mean((e["in"] * pi + e["out"] * po) / 1e6 for e in first) * BAHT_PER_USD
        if rk.startswith("akson"):
            return statistics.mean(e["credits"] for e in first) * AKSON_BAHT_PER_CREDIT
        return statistics.mean(e["credits"] for e in first) * BAHT_PER_CREDIT if rk.startswith("paxa") else 0.0

    def label(rk):
        b = rk.partition("@")[0]
        n = b.replace("claude-pdf_claude-", "").replace("claude_claude-", "").replace("paxa-pdf", "paxa").replace("-5-5", " 5.5")
        n = {"typhoon2": "typhoon 2 (2B)", "typhoon": "typhoon 1.5 (รุ่นก่อน)"}.get(n, n).replace("akson-pdf", "akson")
        return n + (" (ส่ง PDF)" if is_pdf(b) else "")
    plain_ = [r for r in res["readers"] if not variant(r)]
    readers = [r for r in order if r in plain_] + sorted(set(plain_) - set(order))
    nl = {l: sum(1 for v in res["layer"].values() if v == l) for l in LAYERS}
    # --- ตารางหลัก ---
    head = ["ตัวอ่าน", "รูปที่ได้ (A4)",
            f"ร้อยแก้ว {len(P('text', full_l))} หน้า: ผิดต่อ 100 ตัว",
            f"ร้อยแก้ว {len(P('text'))} หน้า: พยัญชนะผิดต่อ 100",
            f"ตาราง {len(P('table'))} หน้า: เลขหาย %", "ตาราง: เลขที่เขียนเอง", f"ตาราง {len(R())} หน้า: แถวไม่ครบ %",
            f"ตาราง {len(P('table', full_l))} หน้า: ช่องไทยผิด %",
            f"รายชื่อ {len(P('names', full_l))} หน้า: ชื่อบริษัทผิด", "ในนั้น: ผิดเกิน 2 ตัว",
            f"รายชื่อ {len(P('names'))} หน้า: ชื่อผิด (ดูแค่พยัญชนะ)", "ผังองค์กร A3: ชื่อไทยผิด",
            "วินาทีต่อหน้า", "บาทต่อหน้า"]
    out = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    for rk in readers:
        by = res["readers"][rk]
        a4 = [e[0]["dpi"] for k, e in by.items() if e and "dpi" in e[0] and e[0]["tiles"] == 1]
        first = [e[0] for e in by.values() if e]
        cut = sum(1 for e in by.values() for t in e if t.get("cut_off"))
        row = [label(rk) + (f" (โดนตัด {cut})" if cut else ""),
               f"{statistics.median(a4):.0f} dpi" if a4 else "PDF",
               cell(res, rk, P("text", full_l), G("edits"), G("ref_chars"), pct),
               cell(res, rk, P("text"), G("sk_edits"), G("sk_ref"), pct),
               cell(res, rk, P("table"), G("num_missed"), G("num_ref"), pct),
               cell(res, rk, P("table"), G("num_solo"), None, lambda a_, b: str(a_)),
               cell(res, rk, R(), L("rows_missed"), G("rows_ref"), pct),
               cell(res, rk, P("table", full_l), L("cells_missed"), G("cells_ref"), pct),
               cell(res, rk, P("names", full_l), L("names_missed"), G("names_ref"), cnt),
               cell(res, rk, P("names", full_l), L("names_far"), None, lambda a_, b: str(a_)),
               cell(res, rk, P("names"), L("names_sk_missed"), G("names_sk_ref"), cnt),
               cell(res, rk, P("chart"), L("names_missed"), G("names_ref"), cnt),
               f"{statistics.mean(e['secs'] for e in first if not e.get('slept')):.1f}", f"{baht_of(rk, first):.2f}" if baht_of(rk, first) else "รันเอง"]
        out.append("| " + " | ".join(row) + " |")
    # --- แยกตามสภาพชั้นข้อความ (เฉลี่ยทุกรอบที่อ่าน) ---
    M_ = [("ร้อยแก้ว: พยัญชนะผิดต่อ 100", lambda l: P("text", (l,)), G("sk_edits"), G("sk_ref")),
          ("ตาราง: เลขหาย %", lambda l: P("table", (l,)), G("num_missed"), G("num_ref")),
          ("ตาราง: แถวไม่ครบ %", lambda l: R((l,)), L("rows_missed"), G("rows_ref")),
          ("รายชื่อ: ชื่อผิด % (ดูแค่พยัญชนะ)", lambda l: P("names", (l,)), L("names_sk_missed"), G("names_sk_ref"))]

    def rate(rk, ks, num, den):
        x = per_page(res, rk, ks, num, den)
        return "-" if x is None or not x[:, 1].sum() else f"{100 * x[:, 0].sum() / x[:, 1].sum():.2f}"
    lay = []
    if nl["fix"] or nl["lost"]:
        head3 = ["ตัวอ่าน"] + [f"{t}: {l}" for t, *_ in M_ for l in LAYERS]
        lay = ["", "## แยกตามสภาพชั้นข้อความของหน้า", "", "| " + " | ".join(head3) + " |", "|" + "---|" * len(head3)]
        for rk in readers:
            lay.append("| " + " | ".join([label(rk)]
                                         + [rate(rk, ks(l), num, den) for _, ks, num, den in M_ for l in LAYERS]) + " |")
        lay += ["",
                f"- ok = ชั้นข้อความใน PDF ไม่มีรอยพัง ({nl['ok']} หน้า) ใช้เป็นเฉลยได้ตรงๆ (3 หน้ามีรอยพังที่หัวกระดาษหรือจุดที่แก้ในเฉลยแล้ว ไม่เหลือในส่วนที่วัด)",
                f"- fix = ชั้นข้อความพัง แต่ซ่อมด้วยกฎของ tools/u2_messy.py แล้วไม่เหลือรอย ({nl['fix']} หน้า) ใช้ข้อความที่ซ่อมแล้วเป็นเฉลย",
                f"- lost = ตัวอักษรหายไปจากชั้นข้อความ ({nl['lost']} หน้า) คือหน้าที่ต้องใช้ OCR จริง เฉลยเต็มไม่มี วัดได้แค่ตัวเลขกับพยัญชนะ",
                "- ช่องนี้เฉลี่ยทุกรอบที่อ่าน ตัวหารของแต่ละชั้นเล็ก (กลุ่มละไม่เกิน 12 หน้า) ดูช่วงความไม่แน่นอนในตารางถัดไปประกอบ"]
    # --- ช่วงความไม่แน่นอน ---
    H = [("ร้อยแก้ว: ผิดต่อ 100 ตัว", P("text", full_l), G("edits"), G("ref_chars")),
         ("ร้อยแก้ว: พยัญชนะผิดต่อ 100", P("text"), G("sk_edits"), G("sk_ref")),
         ("ตาราง: เลขหาย %", P("table"), G("num_missed"), G("num_ref")),
         ("ตาราง: แถวไม่ครบ %", R(), L("rows_missed"), G("rows_ref")),
         ("รายชื่อ: ชื่อบริษัทผิด %", P("names", full_l), L("names_missed"), G("names_ref")),
         ("รายชื่อ: ชื่อผิด % (พยัญชนะ)", P("names"), L("names_sk_missed"), G("names_sk_ref"))]
    span = lambda b: "-" if b is None else f"{100 * b[0]:.2f} ({100 * b[1]:.2f} ถึง {100 * b[2]:.2f})"  # noqa: E731
    ci = ["", "## ช่วงความไม่แน่นอน", "",
          "| " + " | ".join(["ตัวอ่าน"] + [h[0] for h in H]) + " |", "|" + "---|" * (len(H) + 1)]
    for rk in readers:
        ci.append("| " + " | ".join([label(rk)]
                                    + [span(boot(res, rk, ks, num, den)) for _, ks, num, den in H]) + " |")
    pairs = [(x, y) for i, x in enumerate(readers) for y in readers[i + 1:] if not (is_pdf(x) or is_pdf(y))]
    dspan = lambda b: "-" if b is None else f"{100 * b[0]:+.2f} ({100 * b[1]:+.2f} ถึง {100 * b[2]:+.2f})" + (" *" if b[1] > 0 or b[2] < 0 else "")  # noqa: E731
    ci += ["", "| " + " | ".join(["ตัวแรก ลบ ตัวหลัง"] + [h[0] for h in H]) + " |", "|" + "---|" * (len(H) + 1)]
    for x, y in pairs:
        ci.append("| " + " | ".join([f"{label(x)} ลบ {label(y)}"] + [dspan(boot(res, x, ks, num, den, other=y)) for _, ks, num, den in H]) + " |")
    ci += ["",
           f"- ช่วง 95% จากการสุ่มหน้าซ้ำแบบใส่คืน {BOOT_N:,} ครั้ง (bootstrap หน่วยที่สุ่มคือหน้า สุ่มแยกในแต่ละชั้นข้อความ) ค่าของแต่ละหน้าเฉลี่ยทุกรอบที่อ่าน",
           "- ตารางล่างคือผลต่างของสองตัวอ่านบนหน้าชุดเดียวกัน ค่าลบ = ตัวแรกผิดน้อยกว่า มี * = ช่วงไม่คร่อมศูนย์ (ต่างกันชัดบนหน้าชุดนี้)",
           "- ช่วงนี้บอกแค่ความไม่แน่นอนจากการเลือกหน้า ไม่รวมความผิดของเฉลย และไม่ได้บอกว่าเล่มอื่นจะได้ผลแบบเดียวกัน"]
    # --- ตัดหน้าเป็นท่อนเล็กลง (เฉพาะชั้น ok กลุ่ม names กับ chart) ---
    cuts = []
    bases = [r for r in order if any(x.partition("@")[0] == r and cutvar(x) for x in res["readers"])]
    if bases:
        gk = {"names": P("names", ("ok",)), "chart": P("chart")}
        size = {"": "เต็มหน้า", "a5": "ครึ่งหน้า", "a6": "หนึ่งในสี่หน้า"}
        head2 = ["ตัวอ่าน", "ขนาดท่อน", "ตัดตรงไหน", f"รายชื่อ {len(gk['names'])} หน้า: ท่อนต่อหน้า", "รายชื่อ: ชื่อบริษัทผิด",
                 "รายชื่อ: ช่องไทยผิด %", "ผัง A3: กี่ท่อน", "ผัง A3: ชื่อไทยผิด"]
        cuts = ["", "## ตัดหน้าเป็นท่อนเล็กลงก่อนส่ง และตัดตรงไหน", "", "| " + " | ".join(head2) + " |", "|" + "---|" * len(head2)]
        for b in bases:
            for v in VARIANTS:
                rk = b + ("@" + v if v else "")
                by = res["readers"].get(rk, {})
                have = {g: bool(gk[g]) and all(by.get(k) for k in gk[g]) for g in gk}
                if not any(have.values()):
                    continue
                tl = lambda g: "/".join(sorted({str(by[k][0]["tiles"]) for k in gk[g]})) if have[g] else "-"  # noqa: E731
                cuts.append("| " + " | ".join([
                    label(rk), size[v.rstrip("x")], "ผ่าตัวหนังสือ" if v.endswith("x") else "ที่ว่าง" if v or have["chart"] else "ไม่ตัด",
                    tl("names"),
                    cell(res, rk, gk["names"], L("names_missed"), G("names_ref"), cnt) if have["names"] else "-",
                    cell(res, rk, gk["names"], L("cells_missed"), G("cells_ref"), pct) if have["names"] else "-",
                    tl("chart"),
                    cell(res, rk, gk["chart"], L("names_missed"), G("names_ref"), cnt) if have["chart"] else "-"]) + " |")
        cuts += ["",
                 "- ทำกับหน้ารายชื่อของชั้น ok กับหน้าผังองค์กรเท่านั้น",
                 "- ที่ว่าง = ตัดตรงช่องว่างที่ไม่มีคำของชั้นข้อความพาดผ่าน ท่อนไม่เหลื่อมกัน ถ้าไม่มีช่องว่างให้ตัดก็ไม่ตัดท่อนนั้นต่อ (จำนวนท่อนต่อหน้าเลยไม่เท่ากัน) ตัวหนังสือที่วาดเป็นรูป ไม่อยู่ในชั้นข้อความ ยังโดนตัดได้",
                 "- ผ่าตัวหนังสือ = ตัดตรงแถบที่หมึกน้อยสุดช่วงกลาง แล้วให้ท่อนเหลื่อมกันข้างละ 3% ขอบรูปเลยมีคำที่โดนตัดครึ่ง (วิธีที่ไฟล์นี้ใช้ตอนแรก)",
                 "- แถว เต็มหน้า/ที่ว่าง คือแถวเดียวกับตารางบน หน้า A3 ตัดสองท่อนตรงกลางหน้าคู่ หน้ารายชื่อ (A4) ไม่ตัด",
                 "- ท่อนของเฉลยที่เส้นตัดผ่ากลาง (ไม่อยู่ครบในท่อนไหนเลย) เอาออกจากตัวหารของแถวนั้น ตัวหารเลยไม่เท่ากันทุกแถว",
                 "- ตัวอ่านเดียวกัน พรอมป์เดียวกัน ความละเอียดต่อท่อนตามกติกาเดิมของตัวอ่านนั้น Paxa อ่านแถวที่ตัดเล็กลงรอบเดียว (ยกเว้นแถว เต็มหน้า/ผ่าตัวหนังสือ ของผัง A3 ที่อ่านสองรอบ)"]
    # --- ความละเอียดของรูป (ตัวอ่าน@d<dpi>) ---
    dp = []
    dvs = sorted((r for r in res["readers"] if DPI_VAR.match(variant(r))), key=lambda r: (r.partition("@")[0], int(variant(r)[1:])))
    if dvs:
        head4 = ["ตัวอ่าน", "dpi ของรูป", "หน้า", "ร้อยแก้ว: พยัญชนะผิดต่อ 100", "ตาราง: เลขหาย %", "ตาราง: แถวไม่ครบ %", "รายชื่อ: ชื่อผิด (พยัญชนะ)"]
        dp = ["", "## ความละเอียดของรูปที่ส่ง", "", "| " + " | ".join(head4) + " |", "|" + "---|" * len(head4)]
        for base in dict.fromkeys(r.partition("@")[0] for r in dvs):
            vs = [r for r in dvs if r.partition("@")[0] == base]
            ks = [k for k in res["pages"] if all(res["readers"][r].get(k) for r in vs)]
            sub_ = lambda g: [k for k in ks if res["pages"][k] == g]  # noqa: E731
            base_dpi = statistics.median(e[0]["dpi"] for k, e in res["readers"][base].items() if k in ks and "dpi" in e[0])
            for r, d in sorted([(r, int(variant(r)[1:])) for r in vs] + [(base, round(base_dpi))], key=lambda x: x[1]):
                dp.append("| " + " | ".join([
                    label(r), f"{d}" + (" (ค่าตั้ง)" if r == base else ""), str(len(ks)),
                    rate(r, sub_("text"), G("sk_edits"), G("sk_ref")), rate(r, sub_("table"), G("num_missed"), G("num_ref")),
                    rate(r, having(res, sub_("table"), "rows_ref"), L("rows_missed"), G("rows_ref")),
                    cell(res, r, sub_("names"), L("names_sk_missed"), G("names_sk_ref"), cnt)]) + " |")
        dp += ["", "- หน้าชุดเดียวกันทุกแถว: สองหน้าแรกของแต่ละ (ชั้น, กลุ่ม) ใน pages.tsv รวม 18 หน้า อ่านรอบเดียว แถวค่าตั้งคือผลของตารางหลักบนหน้าชุดนี้ (รอบแรก)",
               "- เอกสารของ Paxa กับ Akson ไม่ได้บอกความละเอียดที่แนะนำ ตารางนี้ไว้เช็คว่า 300 dpi ที่เราเลือกไม่ได้ทำให้สองตัวนี้เสียเปรียบ",
               "- typhoon 2: ค่าตั้งคือรูปด้านยาว 2,048 พิกเซล (ขนาดที่แพ็กเกจของผู้ทำโมเดลใช้ตอนแปลงหน้า PDF เอง หน้า A4 ราว 175 dpi) แถว 300 คือส่งรูป 300 dpi ให้โมเดลเดิม ไว้ดูว่ารูปใหญ่ขึ้นช่วยไหม"]
    kinds = ("cells", "names", "nums", "names_sk", "rows", "units")
    un = {f: sum(len(v.get(f + "_unconfirmed", [])) for v in res["key_check"].values()) for f in kinds}
    open_ = sum(1 for v in res["key_check"].values() for xs in v.values() for x in xs if not x["note"])

    def wrote(rk):  # ผลของตัวอ่านยาวกี่เท่าของหน้า (พยัญชนะ) รวมทุกหน้าร้อยแก้ว รอบแรก และกี่หน้าที่ยาวเกิน 1.1 เท่า
        es = [res["readers"][rk][k][0] for k in P("text") if res["readers"][rk].get(k) and "sk_out" in res["readers"][rk][k][0]]
        if not es:
            return None
        return sum(e["sk_out"] for e in es) / sum(e["sk_all"] for e in es), sum(e["sk_out"] > 1.1 * e["sk_all"] for e in es), len(es)
    over = ", ".join(f"{label(rk)} {w[0]:.2f} เท่า ({w[1]} จาก {w[2]} หน้ายาวเกิน 1.1 เท่า)" for rk in readers if (w := wrote(rk)))
    same = ", ".join(f"{label(rk)} {a_} จาก {b}" for rk, (a_, b) in sorted(res["same_takes"].items()) if not variant(rk))

    def total(rk):  # เวลารวมของรอบแรก: บวกเวลาของทุกหน้า หน้าที่จับเวลาไม่ได้ (slept) ใช้ค่าเฉลี่ยของหน้าที่เหลือ
        first = [e[0] for e in res["readers"][rk].values() if e]
        ok = [e["secs"] for e in first if not e.get("slept")]
        h, m = divmod(round(statistics.mean(ok) * len(first) / 60), 60)
        return (f"{h} ชม. {m} นาที" if h else f"{m} นาที") + (f" (ประมาณจาก {len(ok)} หน้าที่จับเวลาได้)" if len(ok) < len(first) else "")
    runtime = ", ".join(f"{label(rk)} {total(rk)}" for rk in readers if not is_pdf(rk))
    return "\n".join([
        "# เทียบตัวอ่านรอบสอง", "",
        "สร้างจาก `tools/ocr_bench2.py` อย่าแก้มือ วิธีเลือกหน้า วิธีทำรูป และวิธีวัดอยู่หัวไฟล์นั้น", "",
        *out, *lay, *ci, *cuts, *dp, "",
        "## หมายเหตุ", "",
        "- ช่องที่มีสองเลข (a / b) คือการอ่านรอบที่หนึ่งกับรอบที่สองของหน้าชุดเดียวกัน เลขเดียว = สองรอบได้เท่ากัน หรือรอบสองไม่ครบทุกหน้า",
        f"- อ่านสองรอบแล้วได้ข้อความเดิมทุกตัวอักษรกี่หน้า: {same}",
        "- รูปที่ได้: ความละเอียดของรูปหน้า A4 ที่ตัวอ่านนั้นได้ หน้า A3 ตัดเป็นสองท่อนก่อน ตรงที่ว่างกลางหน้า",
        "- ร้อยแก้ว ผิดต่อ 100 ตัว: เฉลยแบ่งเป็นท่อน (บรรทัดของชั้นข้อความ แบ่งที่ช่องว่างกว้าง) แต่ละท่อนไปหาท่อนที่เหมือนที่สุดในผลของตัวอ่าน อยู่ตรงไหนของผลก็ได้ แล้วนับตัวอักษรที่ต่าง ทำได้เฉพาะชั้น ok กับ fix ลำดับการอ่านไม่มีผล หัว/ท้ายกระดาษที่พิมพ์ซ้ำทุกหน้ากับเลขหน้าไม่อยู่ในเฉลย",
        "- ตัววัดนี้ไม่นับสิ่งที่ตัวอ่านเขียนเกินจากหน้า (โลโก้ หัวกระดาษ หรือข้อความที่แต่งเอง) และถ้าท่อนเดียวกันพิมพ์ซ้ำสองที่ในหน้า ตัวอ่านเขียนที่เดียวก็ผ่านทั้งสองท่อน",
        f"- ผลของตัวอ่านยาวกี่เท่าของหน้า (นับพยัญชนะ หน้าร้อยแก้วทุกชั้น รอบแรก): {over}",
        "- พยัญชนะผิด: วิธีเดียวกัน แต่เทียบเฉพาะพยัญชนะไทย ตัวอังกฤษ และตัวเลข (ทิ้งสระกับวรรณยุกต์) ทำได้ทุกชั้น จับคำหายกับพยัญชนะผิด ไม่เห็นสระหรือวรรณยุกต์ที่ผิด",
        f"- คำที่หน้าพิมพ์ผิดเอง {sum(len(v) for v in typos().values())} จุด (corpus-v2/ocr-bench2/printed_typos.tsv เปิดรูปดูแล้วทุกจุด เช่น ลงุทน กฏหมาย สิงค์โปร์): ตัวอ่านที่เขียนคำที่ถูกให้ไม่นับเป็นผิด ตัวที่เขียนตามที่พิมพ์ก็ไม่นับ ใช้กับคำทั่วไปเท่านั้น ชื่อบริษัทที่สะกดไม่เหมือนพจนานุกรม (แม๊กซ์ เอเซีย โกบอล เอททีลีน) ต้องตรงตามที่พิมพ์",
        "- หัวกระดาษ ท้ายกระดาษ แถบเมนู เลขหน้า และหัวตารางที่พิมพ์ซ้ำทุกหน้า (บรรทัดบนสุด/ล่างสุดที่ซ้ำกับหน้าข้างเคียง) ไม่อยู่ในเฉลยของตัววัดไหนเลย ตัวอ่านที่ข้ามไม่โดนนับ บรรทัดขอบที่มีจำนวนเงินยังนับเป็นแถวข้อมูล",
        "- ก่อนวัด ผลของตัวอ่านโดนตัดรั้ว ``` กับ backslash ที่ Markdown ใช้ escape เครื่องหมาย (typhoon เขียน 4\\. กับ \\*) และเครื่องหมายของเลขยก/เลขห้อยแบบ LaTeX ($3^3$ นับเป็น 33 เหมือนเลขยก ³: Akson กับ typhoon 2 เขียนแบบนี้ ตัวอื่นไม่มี) ตาราง Markdown แบบขีดตั้งกับตาราง HTML วัดได้ผลเท่ากัน (ลองแปลงผลของ Paxa 54 ไฟล์เป็น HTML แล้ววัดใหม่ ไม่มีช่องไหนเปลี่ยน)",
        "- ตัววัดชื่อบริษัท ช่องไทย และตัวเลข ดูแค่ว่าข้อความนั้นอยู่ในผลไหม ไม่ได้ดูว่าอยู่ถูกแถว: หน้า wha-2025-th-p0039 เป็นตารางตัวย่อคู่กับชื่อบริษัท ชื่อไทย 38 ชื่อ typhoon เขียนออกมา 33 ชื่อ (เทียบพยัญชนะ) แต่อยู่ข้างตัวย่อที่ถูกแค่ 3 ชื่อ อีก 30 ชื่ออยู่ข้างตัวย่อของบริษัทอื่น (Opus 0 ชื่อ Paxa 0 ชื่อ Haiku 1 ชื่อ) ตัววัดนี้ไม่เห็น",
        "- แถวไม่ครบ ดูป้ายของแถวกับเลขของแถว ไม่ได้ดูหัวข้อที่แถวนั้นอยู่ใต้ (การตรวจโค้ดรอบสองนับได้ 11 แถวของ typhoon ในหน้า ptt-2025-th-p0059 ที่อยู่ใต้ผลิตภัณฑ์ผิดตัวแต่ยังนับว่าครบ เลขนี้ยังไม่ได้นับซ้ำ) ป้ายที่มีพยัญชนะไม่ถึง 4 ตัวไม่นับเป็นแถว และเครื่องหมายบวกลบของตัวเลขไม่ได้เทียบ",
        "- ชื่อบริษัทที่ขึ้นบรรทัดใหม่ก่อนคำว่า จำกัด ไม่อยู่ในเฉลย เช่น บริษัท ตลาดสัญญาซื้อขายล่วงหน้า (ประเทศไทย) จำกัด (มหาชน) ใน scgp-2025-th-p0158 (การตรวจโค้ดรอบสองเจอ 5 ชื่อแบบนี้ในสามหน้า) ตัวหารของชื่อเลยขาดชื่อพวกนี้ไป",
        "- ผังองค์กร: typhoon ใช้พรอมป์ทางการของมัน ซึ่งขอให้บรรยายรูปภาพ และท่อนที่สองของหน้านี้เขียนจนชนเพดานความยาวของผล 39/39 คือผลของการรันแบบนี้ ไม่ใช่เพดานความสามารถของโมเดล",
        "- ทุกจุดที่นับว่าผิดของ Opus Haiku Paxa Akson และ typhoon 1.5 (ทั้งสองรอบ) มีรูปตัดของหน้าและคำตัดสินใน corpus-v2/ocr-bench2/ledger.json กับ ledger_verdicts.tsv: AI ตัวหนึ่งเปิดรูปเทียบทีละจุด แล้ว AI อีกตัวจากอีกค่ายตรวจซ้ำโดยไม่เห็นคำตัดสินรอบแรก (tools/ocr_bench2_ledger.py) ไม่มีคนตรวจ และไม่ครอบคลุม tesseract, typhoon 2 กับแถว (ส่ง PDF)",
        "- typhoon 2 (2B) คือ Typhoon OCR 2 รุ่น 2B รันในเครื่อง (MacBook M1 Max) ผ่าน Ollama (SuraponOCR/typhoon-ocr2-2b:bf16) ด้วยแพ็กเกจ typhoon-ocr2 0.2.0 ของผู้ทำโมเดล ใช้ค่าตั้งของแพ็กเกจ อ่านรอบเดียว ผู้ทำโมเดลเขียนไว้ว่าความแม่นขึ้นกับตัวรัน และแนะนำ vLLM เลขของแถวนี้เลยเป็นผลของการรันแบบนี้ ไม่ใช่ของโมเดลบนเซิร์ฟเวอร์ของผู้ทำ และจุดที่นับว่าผิดของแถวนี้ยังไม่ได้เปิดรูปเช็คทีละจุด (เหมือน tesseract) ในหมายเหตุข้ออื่น คำว่า typhoon เฉยๆ หมายถึง typhoon 1.5",
        "- typhoon 2: 25 จาก 99 รูปอ่านตอนเครื่องหลับ (พับจอ) ข้อความใช้ได้ แต่เวลาของรูปพวกนั้นใช้ไม่ได้ วินาทีต่อหน้าของแถวนี้เลยเฉลี่ยจากหน้าที่เหลือ (ใน meta.json รูปพวกนี้มี slept) และหน้า bdms-2025-th-p0032 ไม่มีไฟล์ JSON ดิบ",
        "- เลขที่เขียนเอง: เลขที่ไม่อยู่ในชั้นข้อความของหน้า และไม่มีตัวอ่านเจ้าอื่นเขียนเลขเดียวกัน นับรวมทุกหน้าตาราง",
        "- แถวไม่ครบ: แถวของตาราง (ป้ายข้อความตามด้วยตัวเลขตั้งแต่ 2 ตัว) ที่ในผลของตัวอ่านไม่มีแถวไหนมีทั้งป้าย (เทียบพยัญชนะ) และเลขครบทุกตัวของแถวนั้น วัดเฉพาะหน้าที่ส่งเป็นรูปเดียว (หน้าที่ตัดเป็นสองท่อน แถวโดนตัดกลาง)",
        "- ช่องไทย: ท่อนข้อความไทยในชั้นข้อความ (ยาวไม่เกิน 60 ตัว) ต้องอยู่ในผลครบทุกตัวอักษร ท่อนสั้นผ่านง่ายกว่าท่อนยาว",
        f"- ชื่อบริษัทผิด: ชื่อ \"บริษัท...จำกัด\" ต้องอยู่ในผลครบทุกตัวอักษร คอลัมน์ถัดไปคือชื่อที่ต่างจากท่อนที่ใกล้สุดในผลเกิน {SLIP} ตัวอักษร (เป็นชื่ออื่น หรือหายไป)",
        "- บาทต่อหน้า: Claude คิดจากโทเคนจริงคูณราคาตั้ง แปลงที่ 32.9 บาทต่อดอลลาร์ Paxa คิดจากเครดิตจริง (เติม 329 บาทได้ 10,000 เครดิต) Akson คิดรูปละ 0.25 เครดิต ที่เครดิตละ 1.00 บาท (ราคาเติมก้อนเล็กสุด ยังไม่รวม VAT เติมก้อนใหญ่ลดลงได้ถึงเครดิตละ 0.75 บาท) สองเจ้านี้คิดที่ราคาเติมเงินก้อนเล็กสุดของแต่ละเจ้าเหมือนกัน หน้า A3 ส่งเป็นสองรูป นับเป็นหน้าเดียว",
        "- วินาทีต่อหน้า: tesseract กับ typhoon ทั้งสองรุ่นรันในเครื่อง (MacBook Pro ชิป M1 Max แรม 64 GB) ตัวอื่นคือเวลารอ API",
        f"- เวลารวมของการอ่าน 91 หน้าหนึ่งรอบ (บวกเวลาของทุกหน้า): {runtime} typhoon ทั้งสองรุ่น (ผ่าน Ollama) Paxa กับ Akson อ่านทีละหน้า Claude กับ tesseract อ่านพร้อมกัน 4 หน้า เวลาตามนาฬิกาของสองตัวนี้เลยสั้นกว่าเลขรวม",
        "- บาทต่อหน้า: ค่าบริการต่อหน้าของตัวที่เป็น API เท่านั้น ตัวที่รันในเครื่อง (tesseract, typhoon ทั้งสองรุ่น) ไม่มีค่าต่อหน้า แต่มีค่าเครื่องกับเวลารัน ซึ่งไม่ได้คิดเป็นเงินในตารางนี้ ช่องนั้นเลยเขียนว่า รันเอง และไม่เอามาเทียบราคากับตัวที่คิดเงินต่อหน้า",
        f"- ตรวจเฉลย: ช่องไทย {un['cells']} ช่อง ชื่อบริษัท {un['names']} ชื่อ ชื่อ (พยัญชนะ) {un['names_sk']} ชื่อ ตัวเลข {un['nums']} ตัว แถวตาราง {un['rows']} แถว"
        f" ท่อนร้อยแก้ว {un['units']} ท่อน ไม่มีตัวอ่านในตารางหลัก (ไม่นับ tesseract) เขียนตรงเลย"
        f" เปิดรูปขยายดูแล้ว {res['key_notes']['ok']} รายการที่เฉลยถูก ยังไม่ได้ดู {open_} รายการ (ยังนับอยู่ในตัวหาร)"
        f" ที่เฉลยไม่ตรงกับรูปเอาออกไปแล้ว {res['key_notes']['drop']} รายการ (corpus-v2/ocr-bench2/key_notes.tsv)",
        "- หน้าที่ชั้นข้อความมีข้อความซึ่งมองไม่เห็นบนหน้า (ตัวเลขของงบอีกหน้าที่ค้างอยู่ในไฟล์) ไม่อยู่ในชุดนี้ คัดออกตอนเลือกหน้า (ghost) นับทั้งคอร์ปัสได้ด้วย tools/u2_ghost.py",
        "- แถว (ส่ง PDF) = ตัวอ่านได้ไฟล์ PDF หน้าเดียวทั้งไฟล์ ไม่ใช่รูป Claude ที่ได้ PDF เห็นชั้นข้อความของไฟล์ด้วย ชั้น ok เลยไม่ใช่การทดสอบที่เป็นอิสระ (เฉลยคือชั้นข้อความเดียวกัน) ดูชั้น fix กับ lost ในตารางแยกตามสภาพชั้นข้อความ ผังองค์กรส่งเป็น PDF หน้า A3 ทั้งหน้า ไม่ได้ตัดสองท่อน",
        "- paxa (ส่ง PDF) อ่านได้ 73 จาก 91 หน้า: ไฟล์หน้าเดียวที่ pdfseparate ตัดออกมา 18 หน้าใหญ่เกิน 10 MiB (บริการไม่รับ) และ 2 หน้าได้ข้อความกลับมาไม่ถึงหนึ่งในสี่ของตอนส่งรูป แถวนี้เลยไม่มีเลขรวม และไม่ใช้ตัดสิน Paxa",
        "- akson (ส่ง PDF) อ่านได้ 73 จาก 91 หน้า: 18 หน้าเดียวกันใหญ่เกิน 10 MB ที่ Akson รับ เลยไม่ได้ส่ง แถวนี้ไม่มีเลขรวม และไม่ใช้ตัดสิน Akson",
        ""])


def main() -> None:
    if a.audit:
        res = audit()
        (BENCH / "layer_audit.json").write_text(json.dumps(res, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        print({k: v for k, v in res.items() if k != "by_doc"})
        for k, v in sorted(res["by_doc"].items(), key=lambda kv: -kv[1]["sixth_and_messy_ok"])[:12]:
            print(" ", k, v)
        return
    rows = select()
    only = set(a.only.split(",")) - {""}
    grps = set(a.groups.split(",")) - {""}
    lays = set(a.layers.split(",")) - {""}
    todo = [r for r in rows if (not only or pkey(r[0], r[1]) in only) and (not grps or r[2] in grps)
            and (not lays or LAYER[pkey(r[0], r[1])] in lays)]
    failed: list[str] = []
    if a.readers != "none":
        for name in a.readers.split(","):
            failed += run(name, todo)
    res = collect(rows)
    res["failed"] = failed
    (BENCH / "results.json").write_text(json.dumps(res, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    (BENCH / "TABLE.md").write_text(table(res), encoding="utf-8")
    print(table(res))
    for f in failed:
        print("พัง:", f)
    if failed:
        sys.exit(1)


if __name__ == "__main__":
    main()
