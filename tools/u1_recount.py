"""Unit 1 (ต่อ): นับโทเคนรายงาน ปตท. ฉบับไทยใหม่ จากข้อความที่ OCR ทั้งเล่ม

EP 01 นับได้ 1.63 ล้าน (PDF จากเว็บ IR) กับ 1.23 ล้าน (PDF ที่ส่ง ตลท.) จากข้อความที่
pdftotext ดึงออกมา ซึ่งเพี้ยนทั้งคู่ สคริปต์นี้ไม่เชื่อชั้นข้อความใน PDF เลย:
แปลงทุกหน้าเป็นรูป ให้ Claude Haiku 5.5 อ่านรูป แล้วนับโทเคนจากข้อความที่ได้

    .venv/bin/python tools/u1_recount.py                 # โหลด PDF + OCR 464 หน้า (ราว $1) + นับ
    .venv/bin/python tools/u1_recount.py --count-only    # มี OCR ครบแล้ว นับใหม่อย่างเดียว (ฟรี)

OCR เก็บทีละหน้าใน <work>/ocr-full/<doc>/ รันซ้ำไม่จ่ายซ้ำ ผลสรุปไปที่ runs/u1_recount.json
prompt กับขนาดรูปเหมือน tools/ocr_bench.py ทุกอย่าง (36 หน้าที่เทียบกับ Opus ไว้แล้ว)
"""
from __future__ import annotations

import argparse
import base64
import collections
import hashlib
import html
import json
import re
import shutil
import subprocess
import sys
import threading
import time
import unicodedata
import urllib.request
import zipfile
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import date
from pathlib import Path

import anthropic

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "runs/u1_recount.json"
UA = "fde-101-corpus-fetch (research; one request per second)"

# รายงานเดียวกับที่ EP 01 เทียบไว้ (แถว same_report_other_pdf ใน runs/u1_tokens.json)
# sha256 เป็นของไฟล์ zip ที่อยู่ตรง source_url ถ้าไม่ตรงแปลว่า ตลท. เปลี่ยนไฟล์ หยุดก่อน
DOC = {
    "id": "ptt-2025-th",
    "pages": 464,
    "source_url": "https://weblink.set.or.th/dat/f56/0646ONE120320262211000257T.zip",
    "sha256": "d187160863381a6aa27e424388f64d5715c6728a3055a87405e2e53ce45c5191",
}
EN_DOC = "ptt-2025-en"  # ฉบับอังกฤษของเล่มเดียวกัน pdftotext อ่านได้สะอาด ใช้เทียบไทย/อังกฤษ

OCR_MODEL = "claude-haiku-5-5"
COUNT_MODEL = "claude-haiku-5-5"  # Opus 5.5 กับ Haiku 5.5 นับได้เท่ากัน (ดู runs/u1_tokens.json)
PRICE = {"in": 0.10, "out": 0.50}  # $/ล้านโทเคน Haiku 5.5 ณ 2026-12
OCR_PROMPT = ("Extract all text from this page image exactly as written, in reading order. "
              "Return clean Markdown only, no explanation. Render tables as HTML <table>. "
              "Do not translate, summarize or fix the text.")


def clean(text: str) -> str:
    """เหมือน tools/u1_tokens.py: ํ + า -> ำ แล้ว NFC"""
    return unicodedata.normalize("NFC", text.replace("ํา", "ำ"))


def plain(text: str) -> str:
    """เหมือน plain() ใน tools/ocr_bench.py: ลอก tag HTML ออก เหลือข้อความ"""
    return clean(html.unescape(re.sub(r"<[^>]+>", " ", text)))


def squeeze(text: str) -> str:
    """ยุบช่องว่างติดกันเหลือช่องเดียว ทิ้งบรรทัดว่าง

    pdftotext -layout เติมช่องว่างยาวๆ ให้คอลัมน์ตรงกัน ช่องว่างพวกนี้กินโทเคนทั้งที่ไม่ใช่เนื้อหา
    """
    lines = (re.sub(r"[ \t\u00a0]+", " ", ln).strip() for ln in text.splitlines())
    return "\n".join(ln for ln in lines if ln)


def junk(text: str) -> int:
    return sum(1 for ch in text if ch == "�" or "" <= ch <= "")


def nonspace(text: str) -> int:
    return sum(1 for ch in text if not ch.isspace())


def get_pdf(work: Path) -> Path:
    pdf = work / "raw" / f"{DOC['id']}.pdf"
    if pdf.exists():
        return pdf
    pdf.parent.mkdir(parents=True, exist_ok=True)
    zf = pdf.with_suffix(".zip")
    req = urllib.request.Request(DOC["source_url"], headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=600) as r, open(zf, "wb") as out:
        shutil.copyfileobj(r, out)
    got = hashlib.sha256(zf.read_bytes()).hexdigest()
    if got != DOC["sha256"]:
        sys.exit(f"{DOC['id']}: sha256 ไม่ตรง ({got[:12]}…) ไฟล์ต้นทางเปลี่ยน หยุดก่อน")
    with zipfile.ZipFile(zf) as z:
        big = max((m for m in z.infolist() if m.filename.lower().endswith(".pdf")),
                  key=lambda m: m.file_size)
        with z.open(big) as s, open(pdf, "wb") as out:
            shutil.copyfileobj(s, out)
    zf.unlink()
    return pdf


def image_for(pdf: Path, work: Path, p: int) -> Path:
    png = work / "ocr-full" / DOC["id"] / "img" / f"p{p:04d}.png"
    if not png.exists():
        png.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(["pdftoppm", "-f", str(p), "-l", str(p), "-png", "-singlefile",
                        "-scale-to", "1800", str(pdf), str(png.with_suffix(""))], check=True)
    return png


def text_checks() -> dict:
    """สองอย่างที่โพสต์ EP 01 อ้างถึงข้อความ pdftotext ของ ptt-th (ไฟล์จากเว็บบริษัท 233 หน้าคู่)"""
    files = sorted((ROOT / "corpus" / "pages" / "ptt-th").glob("p*.txt"))
    pages = [clean(f.read_text(encoding="utf-8")) for f in files]
    # 1. คำว่า จำกัด: จ + สระ/วรรณยุกต์กี่ตัวก็ได้ + ก + ... + ด + ... แล้วดูว่าสะกดตรงกี่ที่
    marks = "\u0e31\u0e33\u0e32\u0e34-\u0e3a\u0e47-\u0e4e\ufffd"
    pat = re.compile(f"จ[{marks}]*ก[{marks}]*ด[{marks}]*")
    forms = collections.Counter(m for t in pages for m in pat.findall(t))
    # 2. เมนูที่พิมพ์ซ้ำ: ข้อความเพี้ยนเลยเทียบแค่พยัญชนะ
    def skel(s: str) -> str:
        return "".join(ch for ch in s if "\u0e01" <= ch <= "\u0e2e")
    item = "วิสัยทัศน์ พันธกิจ ค่านิยม"
    return {"jamkat": {"total": sum(forms.values()), "exact": forms["จำกัด"],
                       "top_forms": forms.most_common(6)},
            "menu": {"item": item, "spreads": len(pages),
                     "spreads_with_item": sum(skel(item) in skel(t) for t in pages)}}


class Budget:
    """หยุดส่งหน้าใหม่เมื่อค่าใช้จ่ายสะสมเกินเพดาน"""

    def __init__(self, max_usd: float):
        self.max_usd, self.usd, self.lock = max_usd, 0.0, threading.Lock()

    def add(self, usage: dict) -> None:
        with self.lock:
            self.usd += (usage["in"] * PRICE["in"] + usage["out"] * PRICE["out"]) / 1e6

    def over(self) -> bool:
        with self.lock:
            return self.usd >= self.max_usd


def ocr_page(client, pdf: Path, work: Path, p: int, budget: Budget) -> str:
    """คืน 'cached' | 'ok' | 'skipped: …' | 'failed: …' — หน้าที่ไม่ ok จะไม่มีไฟล์ .md"""
    d = work / "ocr-full" / DOC["id"]
    md, meta = d / f"p{p:04d}.md", d / f"p{p:04d}.json"
    if md.exists() and meta.exists():
        return "cached"
    if budget.over():
        return "skipped: เกินเพดานค่าใช้จ่าย"
    img = image_for(pdf, work, p)
    t0 = time.time()
    try:
        msg = client.messages.create(
            model=OCR_MODEL, max_tokens=16000,
            messages=[{"role": "user", "content": [
                {"type": "image", "source": {"type": "base64", "media_type": "image/png",
                 "data": base64.b64encode(img.read_bytes()).decode()}},
                {"type": "text", "text": OCR_PROMPT}]}])
    except anthropic.APIError as e:
        return f"failed: {type(e).__name__}: {str(e)[:200]}"
    usage = {"in": msg.usage.input_tokens, "out": msg.usage.output_tokens}
    budget.add(usage)
    if msg.stop_reason != "end_turn":
        # refusal / max_tokens: จ่ายแล้วแต่ข้อความใช้ไม่ได้ ไม่เก็บ ให้เห็นเป็นหน้าที่ขาด
        return f"failed: stop_reason={msg.stop_reason} (out {usage['out']} tokens)"
    text = "".join(b.text for b in msg.content if b.type == "text")
    md.write_text(text, encoding="utf-8")
    meta.write_text(json.dumps({**usage, "secs": round(time.time() - t0, 1),
                                "stop_reason": msg.stop_reason, "model": OCR_MODEL}))
    return "ok"


def count(client, text: str) -> int:
    # หน้าว่าง (ปก/หน้าคั่น) ไม่มีข้อความ API ไม่รับข้อความว่าง นับเป็น "." ซึ่งเท่ากับ overhead ที่ลบออกอยู่แล้ว
    r = client.messages.count_tokens(model=COUNT_MODEL,
                                     messages=[{"role": "user", "content": text if text.strip() else "."}])
    return r.input_tokens


def repeats(text: str) -> float:
    """สัดส่วนบรรทัดที่ซ้ำกับบรรทัดก่อนหน้าในหน้าเดียวกัน ใช้จับ OCR ที่วนลูป"""
    lines = [ln.strip() for ln in text.splitlines() if len(ln.strip()) > 20]
    return round(1 - len(set(lines)) / len(lines), 3) if lines else 0.0


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", type=Path, default=ROOT / "corpus-v2",
                    help="ที่เก็บ PDF, รูป และผล OCR (ค่าเริ่มต้น corpus-v2/)")
    ap.add_argument("--pages-dir", type=Path, default=ROOT / "corpus-v2" / "pages",
                    help="ข้อความ pdftotext ต่อหน้า ถ้ามีจะนับเทียบให้")
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--max-usd", type=float, default=3.0)
    ap.add_argument("--limit", type=int, default=0, help="ลองแค่ N หน้าแรก (ไม่เขียนผลสรุป)")
    ap.add_argument("--count-only", action="store_true")
    ap.add_argument("--reread", default="",
                    help="เลขหน้าคั่นด้วยจุลภาค: อ่านซ้ำอีกรอบ เก็บฉบับที่ได้ข้อความมากกว่า "
                         "(ใช้กับหน้าที่ flags บอกว่า OCR ได้ข้อความไม่ถึงครึ่งของ pdftotext)")
    a = ap.parse_args()

    client = anthropic.Anthropic(max_retries=6, timeout=240)  # หน้าหนึ่งปกติ 5-30 วินาที
    pages = list(range(1, (a.limit or DOC["pages"]) + 1))
    d = a.work / "ocr-full" / DOC["id"]
    d.mkdir(parents=True, exist_ok=True)

    # ---- 1. OCR ----
    reread = [int(x) for x in a.reread.split(",") if x.strip()]
    for p in reread:  # พักฉบับแรกไว้ก่อน แล้วให้ขั้น OCR อ่านใหม่เหมือนหน้าที่ยังไม่มี
        for ext in (".md", ".json"):
            f = d / f"p{p:04d}{ext}"
            if f.exists():
                f.rename(f.with_name(f.name + ".first"))
    if not a.count_only:
        pdf = get_pdf(a.work)
        budget, tally, bad = Budget(a.max_usd), {}, {}
        with ThreadPoolExecutor(a.workers) as ex:
            futs = {ex.submit(ocr_page, client, pdf, a.work, p, budget): p for p in pages}
            for i, f in enumerate(as_completed(futs), 1):
                p, res = futs[f], f.result()
                key = res.split(":")[0]
                tally[key] = tally.get(key, 0) + 1
                if key not in ("ok", "cached"):
                    bad[p] = res
                if i % 20 == 0 or i == len(pages):
                    print(f"{i}/{len(pages)} {tally} ${budget.usd:.3f}", flush=True)
        for p, res in sorted(bad.items()):
            print(f"p{p:04d} {res}", flush=True)

    for p in reread:  # เก็บฉบับที่ได้ข้อความมากกว่า ค่าใช้จ่ายนับรวมทั้งสองรอบ
        md, meta = d / f"p{p:04d}.md", d / f"p{p:04d}.json"
        md1, meta1 = md.with_name(md.name + ".first"), meta.with_name(meta.name + ".first")
        if not md1.exists():
            continue
        first = json.loads(meta1.read_text())
        if md.exists():
            new = json.loads(meta.read_text())
            n_first = nonspace(plain(md1.read_text(encoding="utf-8")))
            n_new = nonspace(plain(md.read_text(encoding="utf-8")))
            print(f"p{p:04d} อ่านซ้ำ: รอบแรก {n_first} ตัวอักษร รอบสอง {n_new}", flush=True)
            if n_first >= n_new:
                md.write_text(md1.read_text(encoding="utf-8"), encoding="utf-8")
            new.update({"in": new["in"] + first["in"], "out": new["out"] + first["out"], "reread": True})
            meta.write_text(json.dumps(new))
            md1.unlink()
            meta1.unlink()
        else:  # อ่านซ้ำไม่สำเร็จ คืนฉบับแรก
            md1.rename(md)
            meta1.rename(meta)

    missing = [p for p in pages if not (d / f"p{p:04d}.md").exists()]
    if missing:
        sys.exit(f"ยังขาด {len(missing)} หน้า: {missing[:30]} — ไม่เขียนผลสรุป รันซ้ำเพื่อเก็บหน้าที่ขาด")
    if a.limit:
        print("ลองรันจบ (ใช้ --limit) ไม่เขียนผลสรุป")
        return

    # ---- 2. นับ ----
    empty = count(client, ".")  # overhead ของ message เปล่า ลบออก เหมือน u1_tokens.py
    ocr = {p: (d / f"p{p:04d}.md").read_text(encoding="utf-8") for p in pages}
    meta = {p: json.loads((d / f"p{p:04d}.json").read_text()) for p in pages}
    pt_files = {p: a.pages_dir / DOC["id"] / f"p{p:04d}.txt" for p in pages}
    have_pt = all(f.exists() for f in pt_files.values())
    pt = {p: f.read_text(encoding="utf-8") for p, f in pt_files.items()} if have_pt else {}

    def whole(texts: dict, fn) -> dict:
        text = fn("\n".join(texts[p] for p in pages))
        tok = count(client, text) - empty
        return {"tokens": tok, "chars": nonspace(text), "junk_chars": junk(text),
                "chars_per_token": round(nonspace(text) / tok, 2)}

    totals = {"ocr_raw": whole(ocr, clean),      # Markdown + ตาราง HTML ตามที่โมเดลคืนมา
              "ocr_plain": whole(ocr, plain),    # ลอก tag HTML ออก เหลือข้อความ
              "ocr_plain_squeezed": whole(ocr, lambda t: squeeze(plain(t)))}  # + ยุบช่องว่าง
    if have_pt:
        totals["pdftotext"] = whole(pt, clean)   # ต้องได้ 1,228,477 เท่า u1_tokens.json
        totals["pdftotext_squeezed"] = whole(pt, lambda t: squeeze(clean(t)))
    en_files = sorted((a.pages_dir / EN_DOC).glob("p*.txt"))
    if en_files:
        joined = "\n".join(f.read_text(encoding="utf-8") for f in en_files)
        for key, fn in (("english_pdftotext", clean),            # ต้องได้ 516,942
                        ("english_pdftotext_squeezed", lambda t: squeeze(clean(t)))):
            text = fn(joined)
            tok = count(client, text) - empty
            totals[key] = {"doc": EN_DOC, "pages": len(en_files), "tokens": tok,
                           "chars": nonspace(text), "junk_chars": junk(text),
                           "chars_per_token": round(nonspace(text) / tok, 2)}

    # รายงาน 4 เล่มที่ EP 01 นับไว้ (corpus/pages): นับแบบเดิม กับยุบช่องว่างแล้ว
    # แบบเดิมต้องได้เท่า runs/u1_tokens.json ทุกเล่ม
    ep01 = {}
    for doc in ("ptt-th", "ptt-en", "bdms-th", "bdms-en"):
        files = sorted((ROOT / "corpus" / "pages" / doc).glob("p*.txt"))
        if not files:
            continue
        joined = "\n".join(f.read_text(encoding="utf-8") for f in files)
        ep01[doc] = {"pages": len(files)}
        for key, fn in (("as_extracted", clean), ("squeezed", lambda t: squeeze(clean(t)))):
            text = fn(joined)
            ep01[doc][key] = {"tokens": count(client, text) - empty, "chars": nonspace(text),
                              "junk_chars": junk(text)}

    # ต่อหน้า: ไว้หาหน้าที่ OCR น่าสงสัย (สั้นกว่า pdftotext มาก = ข้าม, ยาวกว่ามาก/ซ้ำ = วนลูป)
    def page_row(p: int) -> dict:
        row = {"page": p, "ocr_tokens": count(client, clean(ocr[p])) - empty,
               "ocr_chars": nonspace(plain(ocr[p])), "repeat": repeats(ocr[p]),
               "out_tokens_billed": meta[p]["out"]}
        if have_pt:
            row["pdftotext_tokens"] = count(client, clean(pt[p])) - empty
            row["pdftotext_chars"] = nonspace(clean(pt[p]))
        return row

    with ThreadPoolExecutor(a.workers) as ex:
        rows = sorted(ex.map(page_row, pages), key=lambda r: r["page"])

    flags = {"repeat_over_0.3": [r["page"] for r in rows if r["repeat"] > 0.3]}
    if have_pt:
        flags["ocr_under_half_of_pdftotext_chars"] = [
            r["page"] for r in rows if r["pdftotext_chars"] > 400 and r["ocr_chars"] < 0.5 * r["pdftotext_chars"]]
        flags["ocr_over_double_pdftotext_chars"] = [
            r["page"] for r in rows if r["pdftotext_chars"] > 400 and r["ocr_chars"] > 2 * r["pdftotext_chars"]]

    usage = {"in": sum(m["in"] for m in meta.values()), "out": sum(m["out"] for m in meta.values())}
    usage["usd"] = round((usage["in"] * PRICE["in"] + usage["out"] * PRICE["out"]) / 1e6, 4)
    secs = sorted(m["secs"] for m in meta.values())
    usage["secs_per_page_median"] = secs[len(secs) // 2]
    out = {"doc": DOC["id"], "pages": len(pages), "date": date.today().isoformat(),
           "ocr_model": OCR_MODEL, "count_model": COUNT_MODEL, "image": "pdftoppm -scale-to 1800",
           "prompt": OCR_PROMPT, "source_url": DOC["source_url"], "zip_sha256": DOC["sha256"],
           "totals": totals, "ep01_docs": ep01, "ep01_text_checks": text_checks(),
           "ocr_usage": usage, "flags": flags,
           "reread_pages": sorted(p for p in pages if meta[p].get("reread")),
           "per_page": rows}
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=1))
    print(json.dumps({"totals": totals, "ep01_docs": ep01, "ocr_usage": usage,
                      "flags": {k: len(v) for k, v in flags.items()}}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
