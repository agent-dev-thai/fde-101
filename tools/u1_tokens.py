"""Unit 1: ภาษาไทยกินโทเคนเท่าไหร่ เทียบหน้าเดียวกันฉบับไทย/อังกฤษ (ptt, bdms: หน้าตรงกัน 1:1)

    .venv/bin/python tools/u1_tokens.py
ใช้ messages.count_tokens (ฟรี ไม่คิดเงิน) ผลไปที่ runs/u1_tokens.json

เลขโทเคนขึ้นกับข้อความที่ pdftotext ดึงออกมา ถ้าข้อความเพี้ยน เลขก็เพี้ยน สคริปต์เลยนับ
"junk" (ตัว U+FFFD กับ private-use) ไว้ด้วย และถ้ามี corpus-v2/ ในเครื่อง จะนับรายงาน ปตท.
เล่มเดียวกันจาก PDF อีกไฟล์ (ฉบับที่ส่ง ตลท.) มาเทียบ
"""
from __future__ import annotations

import json
import sys
import unicodedata
from pathlib import Path

import anthropic

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from lib.corpus import Corpus

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "runs/u1_tokens.json"
MODELS = ["claude-opus-5-5", "claude-haiku-5-5"]
# ราคา input $/ล้านโทเคน ณ 2026-12 (Opus 5.5 $4, Haiku 5.5 $0.10) ใช้แค่ประมาณค่า
PRICE_IN = {"claude-opus-5-5": 4.00, "claude-haiku-5-5": 0.10}
SAMPLE_PAGES = range(10, 30)  # 20 หน้าคู่ ใช้ดูอัตราส่วนต่อหน้า
# รายงานเล่มเดียวกัน แต่เป็น PDF ที่บริษัทส่ง ตลท. (weblink.set.or.th) ไม่ใช่ไฟล์จากเว็บ IR
ALT_ROOT = ROOT / "corpus-v2"
ALT_DOCS = {"ptt-th": "ptt-2025-th", "ptt-en": "ptt-2025-en"}


def clean(text: str) -> str:
    return unicodedata.normalize("NFC", text.replace("ํา", "ำ"))


def junk(text: str) -> int:
    return sum(1 for ch in text if ch == "\ufffd" or "\ue000" <= ch <= "\uf8ff")


def measure(client, model: str, empty: int, text: str, pages: int) -> dict:
    text = clean(text)
    chars = sum(1 for ch in text if not ch.isspace())
    tok = count(client, model, text) - empty
    return {"pages": pages, "chars": chars, "junk_chars": junk(text), "tokens": tok,
            "chars_per_token": round(chars / tok, 2),
            "usd_to_send_once": round(tok * PRICE_IN[model] / 1e6, 4)}


def count(client, model: str, text: str) -> int:
    r = client.messages.count_tokens(model=model, messages=[{"role": "user", "content": text}])
    return r.input_tokens


def main() -> None:
    client = anthropic.Anthropic()
    c = Corpus(ROOT / "corpus")
    out = {}
    for m in MODELS:
        empty = count(client, m, ".")  # overhead ของ message เปล่า ลบออก
        for d in c.docs.values():
            text = "\n".join(c.page_text(d.id, n) for n in range(1, d.pages + 1))
            out.setdefault(m, {})[d.id] = measure(client, m, empty, text, d.pages)
            print(m, d.id, out[m][d.id], flush=True)
        for ours, theirs in ALT_DOCS.items():
            files = sorted((ALT_ROOT / "pages" / theirs).glob("p*.txt"))
            if not files:
                continue
            text = "\n".join(f.read_text(encoding="utf-8") for f in files)
            r = measure(client, m, empty, text, len(files))
            out[m].setdefault("same_report_other_pdf", {})[ours] = {"doc": theirs, **r}
            print(m, ours, "other pdf:", r, flush=True)
        pairs = []
        for t in ("ptt", "bdms"):
            for n in SAMPLE_PAGES:
                th, en = c.page_text(f"{t}-th", n), c.page_text(f"{t}-en", n)
                if len(th.strip()) > 300 and len(en.strip()) > 300:
                    pairs.append(round((count(client, m, th) - empty) / (count(client, m, en) - empty), 2))
        out[m]["page_ratio_th_over_en"] = sorted(pairs)
        print(m, "th/en per page:", sorted(pairs))
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
