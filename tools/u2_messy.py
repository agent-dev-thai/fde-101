#!/usr/bin/env python3
"""Unit 2: ข้อความไทยที่ pdftotext ดึงออกมาจากรายงานประจำปี พังแค่ไหน นับทีละหน้า ทีละเล่ม

    .venv/bin/python tools/u2_messy.py

ผลไปที่ runs/u2_messy.json ตารางสรุปพิมพ์ออกจอ ไม่เรียก API ไม่เสียเงิน ไม่เขียนทับคอร์ปัส

ต้องมีในเครื่องก่อน:
  corpus/pages/<doc>/pNNNN.txt          คอร์ปัสแรก 4 เล่ม 862 หน้า อยู่ใน git แล้ว
  corpus-v2/pages/<doc>/pNNNN.txt       SET50 FY2025 96 เล่ม ไม่อยู่ใน git
                                        สร้างด้วย python3 tools/fetch.py corpus-v2 (โหลด PDF ใหม่)
                                        ถ้าไม่มี สคริปต์รันคอร์ปัสแรกอย่างเดียวแล้วบอกว่าข้าม
  ข้อความที่รู้ว่าสะอาด ใช้วัดว่าตัวตรวจร้องผิดบ่อยแค่ไหน (ไม่มีก็ข้ามส่วนนี้):
  corpus-v2/ocr-full/ptt-2025-th/*.md   Claude OCR ทั้งเล่ม ปตท. สร้างด้วย tools/u1_recount.py (ราว $1)
  corpus-v2/ocr-bench/out/claude_claude-opus-5-5/*.txt   Opus อ่าน 36 หน้า อยู่ใน git

หน้าไทยหนึ่งหน้า "พัง" เมื่อมีอักษรไทยอย่างน้อย 50 ตัว และเจออาการใดอาการหนึ่งอย่างน้อย 3 ครั้ง:
  box      ตัว U+FFFD (กล่อง) ห่างอักษรไทยไม่เกิน 2 ตัว  ฟอนต์ไม่บอกว่ารูปนี้คือตัวอะไร
  hidden   สระ/วรรณยุกต์ที่เก็บเป็นรหัส private-use ติดท้ายอักษรไทย (U+F700-F71A, U+F000-F0FF,
           U+F880-F89F) ไม่นับ bullet U+F0B7 U+F0A7 U+F0FC
  doubled  สระบน/ล่างหรือวรรณยุกต์ตัวเดียวกันซ้ำติดกัน หรือ ำ ที่มีนิคหิตเกินมาข้างหน้า
  lost_am  คำที่มี ำ แต่นิคหิตหาย กลายเป็น า เช่น "จากัด" "สาหรับ" (นับจากรายการคำตายตัวด้านล่าง)
  torn     สระบน/ล่างหรือวรรณยุกต์ที่โดนช่องว่างคั่นจากพยัญชนะ หรือวรรณยุกต์ที่มาก่อนสระบน
นิยาม "แคบ" (narrow) นับแค่ box, hidden, doubled แบบที่ agent รอบแรกใช้ ได้ 36 จาก 49 เล่ม
ผู้ตรวจพบว่าพลาด lost_am กับ torn ไป นับครบได้ 47 สคริปต์นี้รายงานทั้งสองแบบ

ฟังก์ชันที่ tool อื่น import ไปใช้ได้ (import แล้วไม่รันอะไร):
  page_flags(text) -> {"thai_letters": n, "box": n, "hidden": n, "doubled": n, "lost_am": n, "torn": n}
  is_broken(text, narrow=False) -> bool
"""
from __future__ import annotations

import html
import json
import re
import sys
import time
import unicodedata
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "runs/u2_messy.json"
V2 = ROOT / "corpus-v2"
CLEAN_SETS = {  # ข้อความที่รู้ว่าสะอาด (Claude อ่านจากรูป ไม่ใช่ชั้นข้อความใน PDF)
    "haiku_ocr_ptt_2025_th": ("corpus-v2/ocr-full/ptt-2025-th", "p*.md", "tools/u1_recount.py"),
    "opus_bench_36_pages": ("corpus-v2/ocr-bench/out/claude_claude-opus-5-5", "*.txt", "tools/ocr_bench.py"),
}

MIN_LETTERS = 50  # หน้าที่มีอักษรไทยน้อยกว่านี้ไม่ตัดสิน (ปก หน้าตัวเลข หน้าภาษาอังกฤษ)
MIN_HITS = 3      # อาการเดียวกันกี่ครั้งถึงนับว่าพัง
TYPES = ["box", "hidden", "doubled", "lost_am", "torn"]
NARROW = ["box", "hidden", "doubled"]
CUTS = [0.05, 0.10, 0.25, 0.50]  # เล่มที่หน้าไทยพังอย่างน้อยเท่านี้

THAI = "\u0e01-\u0e5b"
LETTER = "[\u0e01-\u0e30\u0e32\u0e33\u0e40-\u0e46]"   # พยัญชนะ + สระที่กินที่ (ไม่รวมสระบนล่าง/วรรณยุกต์)
MARK = "[\u0e31\u0e34-\u0e3a\u0e47-\u0e4e]"            # สระบน/ล่าง ไม้ไต่คู้ วรรณยุกต์ การันต์ นิคหิต (16 ตัว)
TONE = "[\u0e48-\u0e4b]"                                # ่ ้ ๊ ๋
UPPER = "[\u0e31\u0e34-\u0e37]"                         # สระบน ั ิ ี ึ ื
# สระล่าง (ุ ู) ตามหลังวรรณยุกต์ไม่นับเป็น torn เพราะ Unicode NFC จัดลำดับให้เองอยู่แล้ว
BULLETS = "\uf0a7\uf0b7\uf0fc"
HIDDEN_CLASS = "[\uf700-\uf71a\uf000-\uf0a6\uf0a8-\uf0b6\uf0b8-\uf0fb\uf0fd-\uf0ff\uf880-\uf89f]"
# คำที่มี ำ ใช้บ่อยในรายงาน ถ้านิคหิตหายจะได้สตริงที่ไม่ใช่คำไทย (ไม่มีในพจนานุกรม PyThaiNLP
# และไม่เจอเลยในข้อความสะอาด ดู calibration ใน json) ตัด ทำให้/กำกับ ออก เพราะ "ทาให้" "กา กับ" เป็นไทยจริงได้
AM_WORDS = ["สำหรับ", "จำนวน", "ดำเนิน", "กำหนด", "ทำงาน", "จำกัด", "สำคัญ",
            "อำนาจ", "ประจำปี", "กำไร", "นำเสนอ", "คำนวณ", "จำหน่าย"]
LOST_AM = [w.replace("\u0e33", "\u0e32") for w in AM_WORDS]

RE_LETTER = re.compile(LETTER)
RE_THAI = re.compile(f"[{THAI}]")
RE_HIDDEN = re.compile(f"(?<=[{THAI}]){HIDDEN_CLASS}+")
RE_DOUBLED = re.compile(f"({MARK})\\1|\u0e4d{TONE}?\u0e33")
RE_LOST_AM = re.compile("|".join(LOST_AM))
RE_TORN = re.compile(f"\\s{MARK}|{TONE}{UPPER}")
RE_PUA = re.compile("[\ue000-\uf8ff]")

# ซ่อมด้วยกฎ (ทำในหน่วยความจำเท่านั้น): ตาราง private-use -> อักษรไทย
# U+F700-F71A ตารางมาตรฐานของฟอนต์ไทย (รูปที่ขยับซ้าย/ลง) ตัวเดียวกับที่ใช้กันใน pdf.js/libthai
PUA_MAP = {0xF700: "\u0e10", 0xF701: "\u0e34", 0xF702: "\u0e35", 0xF703: "\u0e36", 0xF704: "\u0e37",
           0xF705: "\u0e48", 0xF706: "\u0e49", 0xF707: "\u0e4a", 0xF708: "\u0e4b", 0xF709: "\u0e4c",
           0xF70A: "\u0e48", 0xF70B: "\u0e49", 0xF70C: "\u0e4a", 0xF70D: "\u0e4b", 0xF70E: "\u0e4c",
           0xF70F: "\u0e0d", 0xF710: "\u0e31", 0xF711: "\u0e4d", 0xF712: "\u0e47", 0xF713: "\u0e48",
           0xF714: "\u0e49", 0xF715: "\u0e4a", 0xF716: "\u0e4b", 0xF717: "\u0e4c", 0xF718: "\u0e38",
           0xF719: "\u0e39", 0xF71A: "\u0e3a",
           # U+F88x ใน GPSC MRDIYT TCAP เดาจากบริบทในข้อมูล เฉพาะรหัสที่เจอจริง
           # เช่น "เป\uf889น" = เป็น, "ค\uf88bา" = ค่า, "เรียนรู\uf88e" = เรียนรู้, "เพาเวอร\uf897" = เพาเวอร์
           0xF884: "\u0e31", 0xF885: "\u0e34", 0xF886: "\u0e35", 0xF887: "\u0e36", 0xF888: "\u0e37",
           0xF889: "\u0e47", 0xF88B: "\u0e48", 0xF88C: "\u0e48", 0xF88D: "\u0e49", 0xF88E: "\u0e49",
           0xF88F: "\u0e49", 0xF891: "\u0e4a", 0xF897: "\u0e4c"}
# U+F000-F0FF (การบินไทย) เป็นตารางเฉพาะฟอนต์ ไม่รู้ครบ ไม่ map -> นับเป็น "ต้องมีตารางต่อฟอนต์"
# กล่องที่ลบได้: ตามหลัง ำ ที่ครบแล้ว หรือหลังวรรณยุกต์/การันต์ที่อยู่บนสระหรือเครื่องหมายอีกตัว
# (คั่นด้วยช่องว่างได้หนึ่งตัว) เช่น "ดำ�เนิน", "ดำ � เนิน", "ยั่่�ง", "ศักดิ์�"
# กล่องหลังพยัญชนะ สระ หรือวรรณยุกต์ที่อยู่บนพยัญชนะตรงๆ ("ชั�นนำ", "ท่�" = ที่, "คว�ม") คือของหายจริง
RE_JUNK_BOX = re.compile(f"(\u0e33|\u0e4d\u0e32|{MARK}[\u0e48-\u0e4c]) ?\ufffd+")
RE_DOUBLE_RUN = re.compile(f"({MARK})\\1+")
RE_AM_EXTRA = re.compile(f"\u0e4d({TONE}?)\u0e33")
# ำ ซ้ำ ("กำำ�กับ" ลบกล่องแล้วเหลือ "กำำกับ"): ำ ไม่อยู่ใน MARK กฎยุบเครื่องหมายซ้ำเลยไม่เห็น เจอตอนใช้ข้อความที่ซ่อมแล้ว
# เป็นเฉลยใน tools/ocr_bench2.py: 4,430 จาก 6,710 หน้าที่นับว่าซ่อมได้ ยังมี ำ ซ้ำ (26 เล่ม) ตัวเช็คไม่นับ ำ ซ้ำ เลยไม่ร้อง
# ยังเหลือ: ำ ซ้ำที่ตัวหนึ่งเขียนแยกเป็น ํ + า หรือมีช่องว่างคั่นกลาง กฎนี้ไม่เห็น (ผู้ตรวจทานนับได้ 9 หน้าหลังรวม ํ + า ทั้งหมดอยู่เล่ม GPSC
# และ 110 หน้าถ้าตัดช่องว่างออกก่อน) หน้าของ ocr_bench2 ไม่โดนสักหน้า
RE_AM_RUN = re.compile("\u0e33{2,}")

# ตัวอย่างจริงให้โพสต์ยกไปใช้ สคริปต์ตรวจว่าสตริงนี้อยู่ในหน้านั้นจริง ไม่งั้นหยุด
EXAMPLES = [
    # (corpus, doc, page, สตริงที่พัง, อาการ, ควรอ่านว่า)
    ("corpus", "ptt-th", 1, "ผลการดำ\ufffdเนินงาน", "box", "ผลการดำเนินงาน"),
    ("corpus-v2", "ratch-2025-th", 6, "ความเสี\ufffdยง", "box", "ความเสี่ยง"),
    ("corpus", "bdms-th", 3, "ยั่งยืนด\uf70bวยยุทธศาสตร\uf70e", "hidden", "ยั่งยืนด้วยยุทธศาสตร์"),
    ("corpus-v2", "thai-2025-th", 57, "ที่มีอยู\uf020", "hidden", "ที่มีอยู่"),
    ("corpus-v2", "ptt-2025-th", 21, "รััฐวิิสาหกิิจ", "doubled", "รัฐวิสาหกิจ"),
    ("corpus-v2", "bjc-2025-th", 3, "ยุคเกอร์ จากัด (มหาชน)", "lost_am", "ยุคเกอร์ จำกัด (มหาชน)"),
    ("corpus-v2", "mtc-2025-th", 226, "กลุ่มบริ ษ ัทและบริ ษ ัท", "torn", "กลุ่มบริษัทและบริษัท"),
    ("corpus-v2", "gulf-2025-th", 77, "ที่ต\u0e49\u0e31งอยู่", "torn", "ที่ตั้งอยู่"),
]


def page_flags(text: str) -> dict:
    """นับอาการต่อหน้า คืน dict จำนวนครั้งต่ออาการ + จำนวนอักษรไทย"""
    box = 0
    i = text.find("\ufffd")
    while i >= 0:
        if RE_THAI.search(text[max(0, i - 2):i] + text[i + 1:i + 3]):
            box += 1
        i = text.find("\ufffd", i + 1)
    return {"thai_letters": len(RE_LETTER.findall(text)),
            "box": box,
            "hidden": sum(len(m) for m in RE_HIDDEN.findall(text)),
            "doubled": len(RE_DOUBLED.findall(text)),
            "lost_am": len(RE_LOST_AM.findall(text)),
            "torn": len(RE_TORN.findall(text))}


def _broken(f: dict, narrow: bool = False, min_hits: int = MIN_HITS) -> bool:
    return f["thai_letters"] >= MIN_LETTERS and any(f[k] >= min_hits for k in (NARROW if narrow else TYPES))


def is_broken(text: str, narrow: bool = False) -> bool:
    """หน้านี้พังไหม (อักษรไทย >= 50 และอาการใดอาการหนึ่ง >= 3) narrow=True นับแค่ box/hidden/doubled"""
    return _broken(page_flags(text), narrow)


def repair(text: str) -> str:
    """ซ่อมด้วยกฎสี่ข้อ: map private-use, ลบกล่องที่เกินมา, ยุบเครื่องหมายซ้ำ, ยุบ ำ ซ้ำ ไม่แตะไฟล์"""
    t = text.translate(PUA_MAP)
    t = RE_JUNK_BOX.sub(r"\1", t)  # ลบกล่องก่อนยุบ: "ต่่�อ" ต้องเห็นว่ากล่องตามหลังวรรณยุกต์ซ้อน
    t = RE_DOUBLE_RUN.sub(r"\1", t)
    t = RE_AM_RUN.sub("\u0e33", t)
    return RE_AM_EXTRA.sub("\\1\u0e33", t)


def repair_bucket(text: str) -> str:
    """หน้าที่พังแล้ว ซ่อมด้วยกฎได้ไหม หรือข้อมูลหายไปแล้ว"""
    f = page_flags(repair(text))
    if f["lost_am"] >= MIN_HITS or f["box"] >= MIN_HITS:
        return "lost"             # นิคหิตหาย หรือกล่องที่ยืนแทนสระ/วรรณยุกต์ ต้อง OCR
    if f["hidden"] >= MIN_HITS:
        return "needs_font_table"  # private-use ที่ไม่มีในตาราง (การบินไทย)
    if _broken(f):
        return "still_broken"     # ส่วนใหญ่ torn กฎสี่ข้อไม่ได้ซ่อม
    return "repaired"


# เหมือน plain()/norm() ใน tools/ocr_bench.py (ไม่ import เพราะไฟล์นั้นรันตอน import)
def plain(t):
    t = re.sub(r"<[^>]+>", " ", t)  # ตาราง HTML / <figure> -> ข้อความล้วน
    return unicodedata.normalize("NFC", html.unescape(t).replace("\u0e4d\u0e32", "\u0e33"))


def text_page(f: dict, text: str, lang: str) -> bool:
    """หน้าที่มีข้อความ: ไทย = อักษรไทย >= 50, อังกฤษ = ตัวอักษรไม่นับช่องว่าง >= 50"""
    if lang == "th":
        return f["thai_letters"] >= MIN_LETTERS
    return sum(1 for c in text if not c.isspace()) >= MIN_LETTERS


def load_docs(base: Path) -> list[dict]:
    m = base / "manifest.json"
    if not m.exists():
        sys.exit(f"ไม่มี {m} — คอร์ปัสนี้ต้องมี manifest.json")
    return json.loads(m.read_text(encoding="utf-8"))["docs"]


def scan_corpus(base: Path) -> tuple[list[dict], dict]:
    """อ่านทุกหน้า คืนแถวต่อเล่ม + ผลต่อหน้า (เก็บไว้คิด sensitivity ไม่ลง json)"""
    rows, per_page = [], {}
    for d in sorted(load_docs(base), key=lambda d: d["id"]):
        folder = base / "pages" / d["id"]
        files = sorted(folder.glob("p*.txt"))
        if len(files) != d["pages"]:
            sys.exit(f"{folder}: มี {len(files)} หน้า แต่ manifest บอก {d['pages']} — สกัดใหม่ด้วย tools/fetch.py")
        hits = dict.fromkeys(TYPES, 0)
        pages_by_type = dict.fromkeys(TYPES, 0)
        buckets = dict.fromkeys(["repaired", "needs_font_table", "still_broken", "lost"], 0)
        n_text = n_broken = n_narrow = fffd_all = pua_all = 0
        flags = []
        for fp in files:
            t = fp.read_text(encoding="utf-8")
            f = page_flags(t)
            fffd_all += t.count("\ufffd")
            pua_all += len(RE_PUA.findall(t))
            for k in TYPES:
                hits[k] += f[k]
            if not text_page(f, t, d["lang"]):
                continue
            n_text += 1
            flags.append(f)
            for k in TYPES:
                pages_by_type[k] += f["thai_letters"] >= MIN_LETTERS and f[k] >= MIN_HITS
            if _broken(f):
                n_broken += 1
                buckets[repair_bucket(t)] += 1
            n_narrow += _broken(f, narrow=True)
        per_page[d["id"]] = flags
        rows.append({"id": d["id"], "ticker": d["ticker"], "lang": d["lang"], "pages": d["pages"],
                     "text_pages": n_text, "broken": n_broken,
                     "share": round(n_broken / n_text, 4) if n_text else None,
                     "broken_narrow": n_narrow,
                     "share_narrow": round(n_narrow / n_text, 4) if n_text else None,
                     "hits": hits, "pages_by_type": pages_by_type, "repair": buckets,
                     "fffd_all": fffd_all, "pua_all": pua_all})
    return rows, per_page


def totals(rows: list[dict], lang: str) -> dict:
    rs = [r for r in rows if r["lang"] == lang]
    s = lambda k: sum(r[k] for r in rs)
    tp, b, bn = s("text_pages"), s("broken"), s("broken_narrow")
    out = {"reports": len(rs), "pages": s("pages"), "text_pages": tp,
           "broken": b, "share": round(b / tp, 4) if tp else None,
           "broken_narrow": bn, "share_narrow": round(bn / tp, 4) if tp else None,
           "pages_by_type": {k: sum(r["pages_by_type"][k] for r in rs) for k in TYPES},
           "hits": {k: sum(r["hits"][k] for r in rs) for k in TYPES},
           "fffd_all": s("fffd_all"), "pua_all": s("pua_all")}
    if lang == "th":
        rep = {k: sum(r["repair"][k] for r in rs) for k in rs[0]["repair"]}
        out["repair_estimate"] = {**rep, **{f"{k}_share_of_broken": round(v / b, 4) if b else None
                                           for k, v in rep.items()}}
    return out


def headline(rows: list[dict], lang: str, narrow: bool) -> dict:
    key = "share_narrow" if narrow else "share"
    rs = [r for r in rows if r["lang"] == lang and r["text_pages"]]
    return {"reports": len(rs),
            "at_least": {f"{int(c * 100)}%": sum(1 for r in rs if r[key] >= c) for c in CUTS},
            "under_10%": sorted(r["ticker"] for r in rs if r[key] < 0.10)}


def sensitivity(rows: list[dict], per_page: dict) -> dict:
    """ถ้าเปลี่ยนเกณฑ์ต่อหน้า (กี่ครั้งถึงพัง) จำนวนเล่มไทยที่พัง >= 10% ขยับไหม"""
    out = {}
    for narrow in (False, True):
        for mh in (1, 3, 10):
            n = 0
            for r in rows:
                fl = per_page[r["id"]]
                if r["lang"] == "th" and fl and sum(_broken(f, narrow, mh) for f in fl) / len(fl) >= 0.10:
                    n += 1
            out[f"{'narrow' if narrow else 'full'}_min_hits_{mh}"] = n
    return out


def calibration() -> dict:
    """ตัวตรวจร้องผิดบ่อยแค่ไหนบนข้อความที่รู้ว่าสะอาด (นับได้แค่ร้องผิด ไม่ได้บอกว่าพลาดของพัง)"""
    from pythainlp.corpus import thai_words  # ใช้ตรงนี้ที่เดียว ไม่ให้ import tool นี้ช้า
    words = thai_words()
    out = {"lost_am_strings_inside_pythainlp_dictionary_words":
           {b: sum(1 for w in words if b in w) for b in LOST_AM}}
    re_good = re.compile("|".join(AM_WORDS))
    for name, (folder, pat, how) in CLEAN_SETS.items():
        files = sorted((ROOT / folder).glob(pat))
        if not files:
            out[name] = {"skipped": f"ไม่มี {folder}/{pat} — สร้างด้วย {how}"}
            continue
        n = fa = fan = 0
        hits = dict.fromkeys(TYPES, 0)
        good = bad = 0
        for fp in files:
            t = plain(fp.read_text(encoding="utf-8"))
            f = page_flags(t)
            good += len(re_good.findall(t))
            bad += f["lost_am"]
            if f["thai_letters"] < MIN_LETTERS:
                continue
            n += 1
            fa += _broken(f)
            fan += _broken(f, narrow=True)
            for k in TYPES:
                hits[k] += f[k]
        out[name] = {"files": len(files), "thai_pages": n, "false_alarms": fa, "false_alarms_narrow": fan,
                     "false_alarm_rate": round(fa / n, 4) if n else None,
                     "upper_bound_95_if_zero": round(3 / n, 4) if n and fa == 0 else None,
                     "hits": hits, "am_words_spelled_right": good, "am_words_lost_nikhahit": bad}
    return out


def visible(s: str) -> str:
    """แสดงตัวที่มองไม่เห็นเป็น <U+XXXX> ให้โพสต์ยกไปได้"""
    return "".join(f"<U+{ord(c):04X}>" if c == "\ufffd" or "\ue000" <= c <= "\uf8ff" else c for c in s)


def examples(have_v2: bool) -> list[dict]:
    out = []
    for corpus, doc, page, broken, kind, should in EXAMPLES:
        if corpus == "corpus-v2" and not have_v2:
            continue
        fp = ROOT / corpus / "pages" / doc / f"p{page:04d}.txt"
        t = fp.read_text(encoding="utf-8")
        if broken not in t:
            sys.exit(f"ตัวอย่าง {visible(broken)} ไม่อยู่ใน {fp} — แก้ EXAMPLES")
        if page_flags(broken)[kind] == 0:
            sys.exit(f"ตัวอย่าง {visible(broken)} ไม่โดนนับเป็น {kind} — แก้ EXAMPLES")
        out.append({"corpus": corpus, "doc": doc, "page": page, "broken": broken,
                    "broken_visible": visible(broken), "type": kind, "should_read": should})
    return out


def main() -> None:
    t0 = time.time()
    out = {"generated": date.today().isoformat(),
           "definitions": {
               "thai_letter": "พยัญชนะ U+0E01-0E2E + สระที่กินที่ (U+0E2F-0E30, 0E32-0E33, 0E40-0E46)",
               "mark": "สระบน/ล่าง วรรณยุกต์ ฯลฯ 16 ตัว: U+0E31, U+0E34-0E3A, U+0E47-0E4E",
               "box": "U+FFFD ที่ห่างอักษรไทย (U+0E01-0E5B) ไม่เกิน 2 ตัว: ฟอนต์ไม่มีตารางบอกว่ารูปนี้คือตัวอะไร",
               "hidden": "private-use U+F700-F71A, U+F000-F0FF, U+F880-F89F ติดท้ายอักษรไทย (ทั้งแถว) ไม่นับ bullet U+F0B7 U+F0A7 U+F0FC",
               "doubled": "mark ตัวเดียวกันซ้ำติดกัน (นับเป็นคู่) หรือนิคหิตเกินหน้า ำ (ํำ หรือ ํ+วรรณยุกต์+ำ)",
               "lost_am": "คำที่ ำ หายนิคหิตกลายเป็น า จากรายการตายตัว: " + " ".join(LOST_AM),
               "torn": "mark ที่ตามหลังช่องว่าง หรือวรรณยุกต์ที่มาก่อนสระบน (ั ิ ี ึ ื)",
               "text_page": "ไทย: อักษรไทย >= 50 / อังกฤษ: ตัวอักษรไม่นับช่องว่าง >= 50",
               "broken_page": f"หน้าที่มีอักษรไทย >= {MIN_LETTERS} และอาการใดอาการหนึ่ง >= {MIN_HITS} ครั้ง",
               "narrow": "นับแค่ box, hidden, doubled (นิยามรอบแรก)",
               "report_share": "หน้าที่พัง / หน้าที่มีข้อความ ของเล่มนั้น",
               "fffd_all, pua_all": "นับ U+FFFD / private-use ทุกตัวในเล่ม ไม่สนว่าติดไทยไหม",
           },
           "thresholds": {"min_thai_letters": MIN_LETTERS, "min_hits_per_type": MIN_HITS,
                          "report_cuts": [f"{int(c * 100)}%" for c in CUTS]}}

    v1_rows, _ = scan_corpus(ROOT / "corpus")
    by = {r["id"]: r for r in v1_rows}
    out["corpus"] = {"totals": {"th": totals(v1_rows, "th"), "en": totals(v1_rows, "en")}, "reports": v1_rows}
    out["first_corpus_quotes"] = {"ptt-th_fffd_all": by["ptt-th"]["fffd_all"], "ptt-th_box": by["ptt-th"]["hits"]["box"],
                                  "bdms-th_pua_all": by["bdms-th"]["pua_all"], "bdms-th_hidden": by["bdms-th"]["hits"]["hidden"]}

    have_v2 = (V2 / "pages").is_dir() and any((V2 / "pages").iterdir())
    if have_v2:
        v2_rows, per_page = scan_corpus(V2)
        out["corpus-v2"] = {"totals": {"th": totals(v2_rows, "th"), "en": totals(v2_rows, "en")}, "reports": v2_rows}
        out["headline"] = {"full": headline(v2_rows, "th", False), "narrow": headline(v2_rows, "th", True),
                           "english_control": headline(v2_rows, "en", False),
                           "sensitivity_reports_at_10%": sensitivity(v2_rows, per_page)}
    else:
        msg = "ข้าม corpus-v2: ไม่มี corpus-v2/pages — สร้างด้วย python3 tools/fetch.py corpus-v2"
        out["corpus-v2"] = {"skipped": msg}
        print(msg, file=sys.stderr)
    out["calibration"] = calibration()
    out["repair_estimate_note"] = (
        "ประมาณการ ไม่ใช่ผลซ่อมจริง: กฎสี่ข้อ (map private-use, ลบกล่องหลัง ำ หรือหลังวรรณยุกต์/การันต์ที่อยู่บนสระ, ยุบ ำ ซ้ำ, "
        "ยุบเครื่องหมายซ้ำ) แล้วตรวจหน้าเดิมซ้ำ lost = ยังมี lost_am หรือกล่อง >= 3, needs_font_table = "
        "private-use ที่ไม่มีในตาราง, still_broken = ยังพังด้วยอาการอื่น (ส่วนใหญ่ torn), repaired = ไม่พังแล้ว "
        "กฎลบกล่องตรวจกับ OCR แค่เล่ม ปตท. และ lost_am จับได้แค่ 13 คำ ของที่หายจริงจึงน่าจะมากกว่านี้")
    out["examples"] = examples(have_v2)
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

    # ตารางสรุป
    print(f"{'corpus':10s} {'lang':4s} {'reports':>7s} {'text pp':>8s} {'broken':>7s} {'share':>6s} {'narrow':>6s}")
    for c in ("corpus", "corpus-v2"):
        for lang in ("th", "en"):
            tt = out[c].get("totals", {}).get(lang)
            if tt:
                print(f"{c:10s} {lang:4s} {tt['reports']:7d} {tt['text_pages']:8d} {tt['broken']:7d} "
                      f"{100 * tt['share']:5.1f}% {100 * tt['share_narrow']:5.1f}%")
    if have_v2:
        h = out["headline"]
        print("Thai reports with >= 5/10/25/50% broken pages, full:", list(h["full"]["at_least"].values()),
              " narrow:", list(h["narrow"]["at_least"].values()), f"(of {h['full']['reports']})")
        print("English reports, same cuts:", list(h["english_control"]["at_least"].values()),
              f"(of {h['english_control']['reports']})")
        print("repair estimate (corpus-v2 th):", out["corpus-v2"]["totals"]["th"]["repair_estimate"])
    for name, c in out["calibration"].items():
        if name.startswith("lost_am"):
            continue
        print("calibration", name, c if "skipped" in c else
              f"false alarms {c['false_alarms']}/{c['thai_pages']} (narrow {c['false_alarms_narrow']})")
    print(f"-> {OUT}  ({time.time() - t0:.0f}s)")


if __name__ == "__main__":
    main()
