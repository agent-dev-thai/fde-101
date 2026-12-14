#!/usr/bin/env python3
"""Unit 2 — บัญชีของทุกจุดที่ bench รอบสองนับว่าตัวอ่านผิด พร้อมรูปตัดของจุดนั้น ไว้เปิดรูปตรวจทีละจุด

    .venv/bin/python tools/ocr_bench2_ledger.py             # -> corpus-v2/ocr-bench2/ledger.json + รูปใน corpus-v2/raw/bench2/ledger/
    .venv/bin/python tools/ocr_bench2_ledger.py --no-crops  # นับอย่างเดียว ไม่ตัดรูป
    .venv/bin/python tools/ocr_bench2_ledger.py --apply     # อ่านคำตัดสินจาก ledger_verdicts.tsv แล้วนับใหม่ -> ledger_summary.json
    .venv/bin/python tools/ocr_bench2_ledger.py --html=paxa # หน้าเดียวจบ (รูปฝังในไฟล์) ของจุดที่ตัวอ่านนี้โดนนับ ไว้ให้คนเปิดดู
                                                            # -> corpus-v2/raw/bench2/ledger/review-paxa.html (--html=all = ทุกตัว)

tools/ocr_bench2_keycheck.py ตรวจเฉพาะท่อนที่ไม่มีตัวอ่านตัวไหนเขียนตรงเลย ไฟล์นี้กว้างกว่า: เก็บทุกจุดที่ตัวอ่านเต็มหน้า
(Opus, Haiku, Paxa, Akson และ typhoon 1.5 ที่ได้รูป ทุกรอบที่อ่าน) โดนนับว่าผิด ไม่ว่าตัวอื่นจะเขียนถูกหรือไม่ จุดหนึ่งคือ (หน้า, ชนิด, ท่อนของเฉลย)
แต่ละจุดเก็บว่าตัวอ่านไหนเขียนอะไรแทน (wrote = ท่อนที่ใกล้ที่สุดในผลของตัวอ่านนั้น ว่าง = ไม่มีท่อนที่ใกล้พอ)
ตัวอ่านที่เขียนเหมือนกันรวมเป็นแบบเดียว (variant) คนตรวจเปิดรูปแล้วตัดสินทีละแบบ:
  misread       สิ่งที่ตัวอ่านเขียนไม่ตรงกับที่พิมพ์บนหน้า (ผิดจริง)
  omitted       บนหน้ามีท่อนนี้ แต่ตัวอ่านไม่ได้เขียน (ผิดจริง)
  typo_fixed    ต่างจากหน้าเพราะตัวอ่านแก้คำที่หน้าพิมพ์ผิดให้ถูก (หน้าพิมพ์ผิดจริง)
  matches_page  ตัวอ่านเขียนตรงกับที่พิมพ์บนหน้า เฉลยหรือตัวนับผิดเอง (ไม่ใช่ความผิดของตัวอ่าน)
  not_on_page   ท่อนของเฉลยไม่มีบนหน้า (ไม่ใช่ความผิดของตัวอ่าน)
  unclear       ตัดสินจากรูปไม่ได้
ชนิดของจุด: unit (ท่อนของหน้าร้อยแก้ว ชั้น ok/fix), unit_sk (ท่อนของหน้าร้อยแก้วชั้น lost เทียบแค่พยัญชนะ),
name (ชื่อบริษัท ชั้น ok/fix), name_sk (ชื่อบริษัทชั้น lost เทียบแค่พยัญชนะ), cell (ช่องข้อความไทย), num (ตัวเลขที่หาย),
num_extra (ตัวเลขที่ตัวอ่านเขียนเองคนเดียว), row (แถวตารางที่ไม่ครบ), chart (ชื่อในผังองค์กร)
tesseract กับ typhoon 2 ไม่อยู่ในบัญชี (tesseract ผิดหลายพันจุด, typhoon 2 รันทีหลังและยังไม่ได้ตรวจ) จุดของมันที่ตรงกับจุดของตัวอื่นได้ตรวจไปด้วย ที่เหลือไม่ได้ตรวจ
ตัวอ่านที่ได้ไฟล์ PDF (paxa-pdf, claude-pdf) ก็ไม่อยู่: ดูผลรวมของมันใน TABLE.md
รูปตัดอยู่ใต้ corpus-v2/raw/ ไม่ commit สร้างใหม่ได้จาก PDF
"""
from __future__ import annotations

import difflib
import hashlib
import json
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
os.chdir(ROOT)
ARGS = set(sys.argv[1:])
sys.argv = ["ocr_bench2.py", "--readers", "none"]
sys.path.insert(0, str(Path(__file__).parent))
import ocr_bench2 as B2  # noqa: E402

B = B2.B
OUT = B2.IMG / "ledger"
READERS = ("claude_claude-opus-5-5", "claude_claude-haiku-5-5", "paxa", "akson", "typhoon")
LABEL = {"claude_claude-opus-5-5": "opus", "claude_claude-haiku-5-5": "haiku", "paxa": "paxa", "akson": "akson",
         "typhoon": "typhoon"}  # typhoon = Typhoon OCR 1.5  ส่วน typhoon2 (Typhoon OCR 2) ไม่อยู่ในบัญชี: จุดที่มันโดนนับยังไม่ได้ตรวจ
REAL = {"misread", "omitted", "typo_fixed"}          # คำตัดสินที่ยังนับว่าตัวอ่านเขียนไม่ตรงกับหน้า
NOT_READER = {"matches_page", "not_on_page"}         # คำตัดสินที่เอาออกจากตัวนับ
MAX_PX = 2000                                         # ด้านกว้างสูงสุดของรูปตัด (คนตรวจเปิดได้โดยไม่โดนย่อ)


def texts_of(rk: str, did: str, p: int) -> dict[int, tuple[str, int]]:
    """{รอบ: (ข้อความทั้งหน้า, จำนวนท่อนของรูป)} ของตัวอ่านนี้ในหน้านี้"""
    k, n_t, out, take = B2.pkey(did, p), len(B2.tiles(did, p, "")), {}, 1
    while all((B2.OUT / rk / f"{k}.t{i}.{take}.txt").exists() for i in range(n_t)):
        out[take] = ("\n\n".join((B2.OUT / rk / f"{k}.t{i}.{take}.txt").read_text(encoding="utf-8") for i in range(n_t)), n_t)
        take += 1
    return out


def mark(key: str, wrote: str) -> tuple[str, str]:
    """ครอบส่วนที่ต่างกันด้วย ⟦ ⟧ ทั้งสองฝั่ง ให้คนตรวจรู้ว่าต้องดูตรงไหนของรูป"""
    a, b = [], []
    for op, i0, i1, j0, j1 in difflib.SequenceMatcher(None, key, wrote, autojunk=False).get_opcodes():
        if op == "equal":
            a.append(key[i0:i1])
            b.append(wrote[j0:j1])
        else:
            a.append("⟦" + key[i0:i1] + "⟧")
            b.append("⟦" + wrote[j0:j1] + "⟧")
    return "".join(a), "".join(b)


def page_size(did: str, p: int) -> tuple[float, float]:
    r = subprocess.run(["pdfinfo", "-f", str(p), "-l", str(p), str(B.pdf_for(did))], capture_output=True, text=True, check=True)
    m = re.search(r"Page\s+%d size:\s+([\d.]+) x ([\d.]+) pts" % p, r.stdout)
    return float(m.group(1)), float(m.group(2))


def crop(did: str, p: int, box, f: Path, pad_x: float | None) -> dict:
    """ตัดรูปของกล่อง (pt) เผื่อขอบ ความละเอียดสูงสุด 600 dpi แต่กว้างไม่เกิน MAX_PX
    pad_x = เผื่อซ้ายขวากี่ pt, None = เอาทั้งความกว้างของหน้า (แถวตาราง)"""
    w_pt, h_pt = page_size(did, p)
    x0, y0, x1, y1 = box
    x0, x1 = (0.0, w_pt) if pad_x is None else (max(0.0, x0 - pad_x), min(w_pt, x1 + pad_x))
    y0, y1 = max(0.0, y0 - 9), min(h_pt, y1 + 9)
    dpi = int(max(150, min(600, MAX_PX * 72 / max(1.0, x1 - x0))))
    s = dpi / 72
    if not f.exists():
        subprocess.run(["pdftoppm", "-f", str(p), "-l", str(p), "-png", "-singlefile", "-r", str(dpi),
                        "-x", str(round(x0 * s)), "-y", str(round(y0 * s)),
                        "-W", str(round((x1 - x0) * s)), "-H", str(round((y1 - y0) * s)),
                        str(B.pdf_for(did)), str(f.with_suffix(""))], check=True)
    return {"crop": str(f.relative_to(ROOT)), "dpi": dpi}


def tiles_of(did: str, p: int) -> list[str]:
    """ทั้งหน้าเป็นท่อนเหลื่อมกัน กว้างไม่เกิน MAX_PX ที่ 300 dpi ขึ้นไป สำหรับจุดที่หาตำแหน่งในชั้นข้อความไม่ได้ (คนตรวจต้องหาเอง)"""
    w_pt, h_pt = page_size(did, p)
    dpi = 350 if max(w_pt, h_pt) > 900 else 300
    s = dpi / 72
    nx = max(1, -(-int(w_pt * s) // 1700))
    ny = max(1, -(-int(h_pt * s) // 1900))
    tw, th = w_pt / nx, h_pt / ny
    out = []
    for iy in range(ny):
        for ix in range(nx):
            f = OUT / f"{B2.pkey(did, p)}.tile-r{iy}c{ix}.png"
            x0, y0 = max(0.0, ix * tw - 0.06 * tw), max(0.0, iy * th - 0.06 * th)
            x1, y1 = min(w_pt, (ix + 1) * tw + 0.06 * tw), min(h_pt, (iy + 1) * th + 0.06 * th)
            if not f.exists():
                subprocess.run(["pdftoppm", "-f", str(p), "-l", str(p), "-png", "-singlefile", "-r", str(dpi),
                                "-x", str(round(x0 * s)), "-y", str(round(y0 * s)),
                                "-W", str(round((x1 - x0) * s)), "-H", str(round((y1 - y0) * s)),
                                str(B.pdf_for(did)), str(f.with_suffix(""))], check=True)
            out.append(str(f.relative_to(ROOT)))
    return out


def build() -> list[dict]:
    rows = B2.select()
    drop = B2.notes()
    items: dict[tuple[str, str, str], dict] = {}
    exact: dict[str, dict] = {}  # หน้า -> {ตัวอ่าน.รอบ: (ผลแบบ squash, ผลแบบ bare+same_form)}

    def add(k, grp, kind, key, rk, take, wrote, dist):
        it = items.setdefault((k, kind, key), {"page": k, "group": grp, "layer": B2.LAYER[k], "kind": kind, "key": key, "hits": []})
        it["hits"].append({"reader": LABEL[rk], "take": take, "wrote": wrote, "dist": dist})

    for did, p, grp in rows:
        k = B2.pkey(did, p)
        key = B2.key_of(did, p, grp, drop)
        undead = (lambda x: re.sub("[" + key["dead"] + "]", "", x)) if key.get("dead") else (lambda x: x)
        per = {(rk, t): tx for rk in READERS for t, tx in texts_of(rk, did, p).items()}
        tess = texts_of("tesseract", did, p).get(1)
        whole = {LABEL[rk] + "." + str(t): (B2.squash(B2.clean_out(tx, k)), B2.same_form(B.bare(B2.clean_out(tx, k))))
                 for (rk, t), (tx, _) in per.items()}
        if tess:
            whole["tesseract.1"] = (B2.squash(B2.clean_out(tess[0], k)), B2.same_form(B.bare(B2.clean_out(tess[0], k))))
        exact[k] = whole
        ms = {rt: B2.measure(tx, key, single=n_t == 1) for rt, (tx, n_t) in per.items()}
        extra = {rt: set(m.get("num_extra", ())) for rt, m in ms.items()}
        for (rk, t), m in ms.items():
            tx, n_t = per[(rk, t)]
            sq = B2.squash(B2.clean_out(tx, k))
            if grp == "chart":
                for c in m.get("names_missed", ()):
                    d, w = B2.nearest(c, sq)
                    add(k, grp, "chart", c, rk, t, w, d)
                continue
            for c in m.get("names_missed", ()):
                add(k, grp, "name", c, rk, t, m["names_wrote"][c], B2.nearest(c, sq)[0])
            if "names" not in key:  # ชั้น lost: มีแต่ชื่อแบบพยัญชนะ
                sks = undead(B2.SKELETON.sub("", sq))
                for c in m.get("names_sk_missed", ()):
                    d, w = B2.nearest(c, sks)
                    add(k, grp, "name_sk", c, rk, t, w, d)
            missed_names = set(m.get("names_missed", ()))
            for c in m.get("cells_missed", ()):
                if any(c in n or n in c for n in missed_names):
                    continue  # ช่องที่เป็นส่วนของชื่อบริษัทที่อยู่ในบัญชีแล้ว
                d, w = B2.nearest(c, sq)
                add(k, grp, "cell", c, rk, t, w, d)
            if grp in ("table", "names"):
                for c in m.get("num_missed", ()):
                    add(k, grp, "num", c, rk, t, "", len(c))
                others = set().union(*[v for (r2, _), v in extra.items() if B2.family(r2) != B2.family(rk)] or [set()])
                for c in sorted(extra[(rk, t)] - others) if grp == "table" else ():
                    add(k, grp, "num_extra", c, rk, t, c, 0)
            if "rows_missed" in m:  # แถวละจุด (ป้าย + เลขของแถว): ป้ายเดียวกันมีได้หลายแถว เช่นบริษัทเดียวกันในสองผลิตภัณฑ์
                rows_out = [(undead(rs), rn) for rs, rn in B2.out_rows(B2.clean_out(tx, k))]
                gone = [(lab, ns) for lab, ns in key["rows"] if not any(lab in rs and set(ns) <= rn for rs, rn in rows_out)]
                if [lab for lab, _ in gone] != list(m["rows_missed"]):
                    sys.exit(f"แถวที่นับได้ไม่ตรงกับ measure() ในหน้า {k} ({rk} รอบ {t})")
                for lab, ns in gone:
                    add(k, grp, "row", lab + " | " + " ".join(ns), rk, t, "", len(lab))
            if grp == "text" and n_t == 1:
                o = B2.same_form(B.bare(B2.clean_out(tx, k)))
                if key["full"]:
                    for u, d in zip(key["units"], B2.infix_all(key["units"], o)):
                        if d:
                            add(k, grp, "unit", u, rk, t, "" if 2 * d >= len(u) else B2.nearest(u, o)[1], d)
                else:
                    so = undead(B2.sk_form(o))
                    sk = [B2.sk_form(u) for u in key["units"] if B2.sk_form(u)]
                    for u, d in zip(sk, B2.infix_all(sk, so)):
                        if d:
                            add(k, grp, "unit_sk", u, rk, t, "" if 2 * d >= len(u) else B2.nearest(u, so)[1], d)
    B2.save_infix()
    out = []
    for (k, kind, key), it in sorted(items.items()):
        it["id"] = "L" + hashlib.sha1(f"{k}\0{kind}\0{key}".encode()).hexdigest()[:7]
        variants: dict[str, dict] = {}
        for h in it.pop("hits"):
            v = variants.setdefault(h["wrote"], {"wrote": h["wrote"], "dist": h["dist"], "by": [], "dists": {}})
            v["by"].append(f"{h['reader']}.{h['take']}")
            v["dists"][f"{h['reader']}.{h['take']}"] = h["dist"]
            v["dist"] = min(v["dist"], h["dist"])
        it["variants"] = []
        # ตัวอ่านที่เขียนท่อนของเฉลยตรงทุกตัวอักษร (หลักฐานว่าเฉลยตรงกับหน้า: ชั้นข้อความกับตัวอ่านจากรูปได้ข้อความเดียวกัน)
        if kind in ("name", "cell", "chart", "unit"):
            it["also_exact"] = sorted(r for r, (sq_, o_) in exact[k].items() if key in (o_ if kind == "unit" else sq_))
        it["out_files"] = {LABEL[rk]: [str(f.relative_to(ROOT)) for f in sorted((B2.OUT / rk).glob(f"{k}.t*.txt"))] for rk in READERS}
        for i, v in enumerate(sorted(variants.values(), key=lambda v: (v["wrote"] == "", v["wrote"]))):
            km, wm = mark(key, v["wrote"]) if v["wrote"] and kind != "num_extra" else (key, "")
            it["variants"].append({"v": i, "wrote": v["wrote"], "key_marked": km, "wrote_marked": wm, "dist": v["dist"], "dists": v["dists"], "by": sorted(v["by"])})
        out.append(it)
    return out


def locate_all(items: list[dict], crops: bool) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for it in items:
        did, p = it["page"].rsplit("-p", 1)
        p = int(p)
        it["page_image"] = next((str(f.relative_to(ROOT)) for f in sorted(B2.IMG.glob(f"{it['page']}.t*-300.png"))), "")
        box = None
        if it["kind"] not in ("num_extra", "chart"):  # สองชนิดนี้ไม่มีตำแหน่งในชั้นข้อความ (ผังองค์กรคือรูป ไม่มีคำในชั้นข้อความ)
            ws = B2.words(did, p)
            q = it["key"].replace(",", "")
            if it["kind"] == "row":
                nums = sorted(q.partition(" | ")[2].split(), key=len, reverse=True)
                box = next((b for b in (B2.locate(ws, n) for n in nums if len(n) >= 3) if b), None)
            else:
                box = B2.locate(ws, B2.squash(q)) or B2.locate(ws, q) or B2.locate(ws, q, loose=True)
        if box is None:
            if crops:
                it["page_tiles"] = tiles_of(did, p)  # คนตรวจต้องหาเองในท่อนของหน้า
            continue
        it["box_pt"] = [round(x, 1) for x in box]
        if crops:
            pad = {"row": None, "num": 150.0}.get(it["kind"], 16.0)
            it.update(crop(did, p, box, OUT / f"{it['id']}.png", pad))


def apply(items: list[dict]) -> dict:
    """นับใหม่ตามคำตัดสิน: ต่อตัวอ่าน ต่อชนิด ต่อรอบ กี่จุดที่ยังนับว่าผิดจริง กี่จุดที่ไม่ใช่ความผิดของตัวอ่าน กี่จุดที่ยังไม่ได้ตัดสิน"""
    f = B2.BENCH / "ledger_verdicts.tsv"
    ver = {}
    for line in f.read_text(encoding="utf-8").splitlines()[1:]:
        c = line.split("\t")
        if len(c) >= 4:
            ver[(c[0], int(c[1]))] = c[2]
    out: dict = {}
    for it in items:
        for v in it["variants"]:
            verdict = ver.get((it["id"], v["v"]), "unchecked")
            for by in v["by"]:
                rd, take = by.rsplit(".", 1)
                e = out.setdefault(rd, {}).setdefault(it["kind"], {}).setdefault(take, {})
                e[verdict] = e.get(verdict, 0) + 1
                if it["kind"] in ("unit", "unit_sk"):
                    c = out[rd].setdefault(it["kind"] + "_chars", {}).setdefault(take, {})
                    c[verdict] = c.get(verdict, 0) + v.get("dists", {}).get(by, v["dist"])
    return out


VERDICT_TH = {"misread": "อ่านผิด", "omitted": "ไม่ได้เขียน", "typo_fixed": "แก้คำที่หน้าพิมพ์ผิด", "matches_page": "ตรงกับหน้า เฉลยผิด",
              "not_on_page": "ไม่มีบนหน้า", "scoring_artifact": "ตัวนับผิดเอง", "unclear": "ตัดสินไม่ได้", "unchecked": "ยังไม่ได้ตรวจ"}
KIND_TH = {"unit": "บรรทัดข้อความ", "unit_sk": "บรรทัดข้อความ (เทียบพยัญชนะ)", "name": "ชื่อบริษัท", "name_sk": "ชื่อบริษัท (เทียบพยัญชนะ)",
           "cell": "ช่องข้อความ", "num": "ตัวเลข", "num_extra": "ตัวเลขที่เขียนเอง", "row": "แถวตาราง", "chart": "ชื่อในผังองค์กร"}
PAGE = """<!DOCTYPE html><html lang="th"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>%(title)s</title>
<link href="https://fonts.googleapis.com/css2?family=IBM+Plex+Sans+Thai+Looped:wght@400;600&family=IBM+Plex+Mono:wght@400;500&display=swap" rel="stylesheet">
<style>
:root{--bg:#f6f4ee;--card:#fffdf8;--ink:#1d2430;--dim:#5d6675;--line:rgba(29,36,48,.14);--bad:#b4381f;--ok:#2f6b3a;--warn:#8a6100;--mark:#ffe08a}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font-family:"IBM Plex Sans Thai Looped",system-ui,sans-serif;line-height:1.7}
main{max-width:1180px;margin:0 auto;padding:36px 20px 80px}h1{font-size:28px;margin:0 0 6px}p.lead{color:var(--dim);margin:0 0 18px;max-width:880px}
table.sum{border-collapse:collapse;margin:14px 0 24px;font-size:15px}table.sum td,table.sum th{padding:6px 14px;border-bottom:1px solid var(--line);text-align:right}
table.sum th:first-child,table.sum td:first-child{text-align:left}
.bar{position:sticky;top:0;background:var(--bg);padding:10px 0;border-bottom:1px solid var(--line);z-index:2;display:flex;gap:8px;flex-wrap:wrap}
.bar button{font:inherit;font-size:14px;border:1px solid var(--line);background:var(--card);border-radius:6px;padding:4px 12px;cursor:pointer}
.bar button.on{background:var(--ink);color:#fff}
.it{background:var(--card);border:1px solid var(--line);border-radius:8px;margin:16px 0;padding:14px 16px;min-width:0}
.meta{font-family:"IBM Plex Mono",monospace;font-size:12.5px;color:var(--dim)}
.it img{max-width:100%%;border:1px solid var(--line);margin:8px 0;display:block;background:#fff}
.row{display:grid;grid-template-columns:150px 1fr;gap:4px 14px;font-size:15.5px;padding:6px 0;border-top:1px dashed var(--line);min-width:0}
.row div{min-width:0;overflow-wrap:anywhere}.k{color:var(--dim);font-size:13.5px}
mark{background:var(--mark);padding:0 2px;border-radius:2px}
.v{display:inline-block;font-size:13px;font-weight:600;border-radius:4px;padding:0 8px;border:1px solid currentColor}
.v.misread,.v.omitted{color:var(--bad)}.v.typo_fixed,.v.unclear,.v.unchecked{color:var(--warn)}.v.matches_page,.v.not_on_page,.v.scoring_artifact{color:var(--ok)}
</style></head><body><main>
<h1>%(title)s</h1><p class="lead">%(lead)s</p>%(summary)s
<div class="bar" id="bar"></div>%(cards)s
<script>
const vs=[...new Set([...document.querySelectorAll('.it')].flatMap(e=>e.dataset.v.split(' ')))];const bar=document.getElementById('bar');
function show(v){document.querySelectorAll('.it').forEach(e=>{e.style.display=(!v||e.dataset.v.split(' ').includes(v))?'':'none'});
 bar.querySelectorAll('button').forEach(b=>b.classList.toggle('on',b.dataset.v===v))}
[['','ทั้งหมด'],...vs.map(v=>[v,document.querySelector('.v.'+v).textContent])].forEach(([v,t])=>{const b=document.createElement('button');
 b.textContent=t+' ('+(v?document.querySelectorAll('.it[data-v~="'+v+'"]').length:document.querySelectorAll('.it').length)+')';b.dataset.v=v;b.onclick=()=>show(v);bar.appendChild(b)});show('');
</script></main></body></html>"""


def review_html(items: list[dict], who: str) -> Path:
    """หน้าเดียวจบสำหรับคนเปิดดู: รูปตัดของหน้า ท่อนของเฉลย สิ่งที่ตัวอ่านเขียน และคำตัดสิน  who = ชื่อตัวอ่าน หรือ all"""
    import base64
    import html as H
    f = B2.BENCH / "ledger_verdicts.tsv"
    ver = {}
    if f.exists():
        for line in f.read_text(encoding="utf-8").splitlines()[1:]:
            c = line.split("\t")
            if len(c) >= 7:
                ver[(c[0], int(c[1]))] = c
    mk = lambda s_: H.escape(s_).replace("⟦", "<mark>").replace("⟧", "</mark>").replace("<mark></mark>", "<mark>&nbsp;</mark>")  # noqa: E731
    cards, tally = [], {}
    for it in items:
        vs = [v for v in it["variants"] if who == "all" or any(b.startswith(who + ".") for b in v["by"])]
        if not vs:
            continue
        img = ""
        if "crop" in it and (ROOT / it["crop"]).exists():
            img = '<img alt="รูปตัดของหน้า" src="data:image/png;base64,%s">' % base64.b64encode((ROOT / it["crop"]).read_bytes()).decode()
        rows, seen = [], []
        for v in vs:
            c = ver.get((it["id"], v["v"]))
            verdict = c[2] if c else "unchecked"
            seen.append(verdict)
            for b in v["by"]:
                if who == "all" or b.startswith(who + "."):
                    e = tally.setdefault(KIND_TH[it["kind"]], {})
                    e[verdict] = e.get(verdict, 0) + (1 if b.endswith(".1") else 0)
            rows.append('<div class="row"><div class="k">เฉลย</div><div>%s</div><div class="k">%s เขียน</div><div>%s</div>'
                        '<div class="k">คำตัดสิน</div><div><span class="v %s">%s</span> %s</div><div class="k">บนหน้าพิมพ์ว่า</div><div>%s</div>%s</div>'
                        % (mk(v["key_marked"]), H.escape(", ".join(v["by"])), mk(v["wrote_marked"]) if v["wrote"] else "<i>(ไม่มีท่อนที่ใกล้พอ)</i>",
                           verdict, VERDICT_TH.get(verdict, verdict), H.escape(c[6]) if c else "", H.escape(c[4]) if c else "",
                           '<div class="k">ตรวจซ้ำ (AI อีกค่าย)</div><div><span class="v %s">%s</span> %s</div>'
                           % (c[8], VERDICT_TH.get(c[8], c[8]), H.escape(c[9])) if c and len(c) > 9 and c[8] else ""))
        cards.append('<div class="it" data-v="%s"><div class="meta">%s · %s หน้า %s · กอง %s · %s</div>%s%s</div>'
                     % (" ".join(sorted(set(seen))), it["id"], it["page"].rsplit("-p", 1)[0], int(it["page"].rsplit("-p", 1)[1]),
                        it["layer"], KIND_TH[it["kind"]], img or '<div class="meta">(จุดนี้หาตำแหน่งในไฟล์ไม่ได้ ไม่มีรูปตัด)</div>', "".join(rows)))
    cols = [v for v in VERDICT_TH if any(v in e for e in tally.values())]
    summary = ('<table class="sum"><tr><th>ชนิด (อ่านรอบแรก)</th>' + "".join(f"<th>{VERDICT_TH[v]}</th>" for v in cols) + "</tr>"
               + "".join("<tr><td>%s</td>%s</tr>" % (k, "".join(f"<td>{e.get(v, 0)}</td>" for v in cols)) for k, e in sorted(tally.items())) + "</table>")
    name = {"paxa": "Paxa OCR", "opus": "Claude Opus 5.5", "haiku": "Claude Haiku 5.5", "akson": "AksonOCR 2.0", "typhoon": "Typhoon OCR 1.5", "all": "ทุกตัวอ่าน"}[who]
    out = OUT / f"review-{who}.html"
    out.write_text(PAGE % {"title": f"ทุกจุดที่นับว่า {name} เขียนไม่ตรงกับหน้า",
                           "lead": "แต่ละกล่องคือจุดหนึ่งบนหน้ารายงาน รูปคือหน้ากระดาษตรงจุดนั้น ส่วนที่ระบายสีคือส่วนที่เฉลยกับตัวอ่านต่างกัน "
                                   "เฉลยมาจากข้อความที่ฝังในไฟล์ PDF คำตัดสินมาจาก AI สองค่ายที่เปิดรูปดูทีละจุดแยกกัน (รอบตรวจซ้ำไม่เห็นคำตัดสินรอบแรก) ยังไม่มีคนตรวจ "
                                   "ข้อความในช่องตัวอ่านเขียนคือท่อนที่ใกล้ที่สุดในผลของตัวอ่าน ถ้าตัวอ่านไม่ได้เขียนจุดนั้นเลย ท่อนที่เห็นอาจเป็นข้อความของจุดอื่น "
                                   "ถ้าเห็นจุดไหนตัดสินผิด บอกรหัสของจุดนั้นได้เลย",
                           "summary": summary, "cards": "".join(cards)}, encoding="utf-8")
    return out


def main() -> None:
    items = build()
    locate_all(items, crops="--no-crops" not in ARGS)
    (B2.BENCH / "ledger.json").write_text(json.dumps(items, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    kinds: dict = {}
    for it in items:
        e = kinds.setdefault(it["kind"], [0, 0, 0])
        e[0] += 1
        e[1] += len(it["variants"])
        e[2] += "crop" in it or "--no-crops" in ARGS and "box_pt" in it
    print(f"{len(items)} จุด {sum(len(it['variants']) for it in items)} แบบ ใน {len({it['page'] for it in items})} หน้า")
    for kd, (n, nv, nc) in sorted(kinds.items()):
        print(f"  {kd:10s} {n:4d} จุด {nv:4d} แบบ หาตำแหน่งเจอ {nc}")
    for a_ in ARGS:
        if a_.startswith("--html="):
            print(review_html(items, a_.split("=", 1)[1]))
    if "--apply" in ARGS:
        s = apply(items)
        (B2.BENCH / "ledger_summary.json").write_text(json.dumps(s, ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8")
        print(json.dumps(s, ensure_ascii=False, indent=1, sort_keys=True))


if __name__ == "__main__":
    main()
