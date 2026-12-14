"""Unit 2 — หน้าแผนผังบริษัท: ตัวอ่านแต่ละตัวเขียนชื่อบริษัทถูกกี่ชื่อ

    .venv/bin/python tools/u2_names.py        # -> runs/u2_names.json

หน้า scc-2025-th-p0198 (ในกลุ่ม bad ของ tools/ocr_bench.py) เป็นแผนผังที่มีชื่อบริษัท 89 ชื่อ
(ไทย 39 อังกฤษ 50) เฉลยคือ corpus-v2/ocr-bench/names/scc-2025-th-p0198.tsv อ่านด้วยตาจากหน้า PDF ที่ขยายใหญ่
ทีละชื่อ ไม่ได้มาจากตัวอ่านตัวไหน (ตรวจซ้ำอีกรอบ 22 ชื่อไทยจากภาพ 300 dpi ตรงทั้งหมด)

กติกาเดียวกันทุกตัวอ่าน: ชื่อหนึ่งนับว่าถูกเมื่อเจอชื่อนั้นตรงทุกตัวอักษรที่ไหนก็ได้ในผลของตัวอ่าน
หลัง NFC, รวม ํ+า เป็น ำ, ตัดแท็ก HTML เชิงอรรถ (1) * | และช่องว่างทั้งหมด ไม่สนตัวพิมพ์เล็กใหญ่
ผิดตัวเดียวก็นับว่าผิดทั้งชื่อ ตัวเลขนี้จึงบอกว่า "ชื่อไหนเอาไปใช้ต่อได้เลย" ไม่ได้บอกว่าผิดมากน้อยแค่ไหน
หน้าเดียว บริษัทเดียว อย่าเอาไปสรุปเกินหน้านี้
"""
from __future__ import annotations

import html
import json
import re
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PAGE = "scc-2025-th-p0198"
GOLD = ROOT / "corpus-v2/ocr-bench/names" / f"{PAGE}.tsv"
OUT = ROOT / "corpus-v2/ocr-bench/out"
RUN = ROOT / "runs/u2_names.json"
RULE = ("ชื่อนับว่าถูกเมื่อเจอตรงทุกตัวอักษรที่ไหนก็ได้ในผลของตัวอ่าน หลัง NFC, รวม ํ+า เป็น ำ, "
        "ตัดแท็ก HTML เชิงอรรถ (1) * | และช่องว่างทั้งหมด ไม่สนตัวพิมพ์เล็กใหญ่ ผิดตัวเดียวนับว่าผิดทั้งชื่อ")
THAI = re.compile("[฀-๿]")


def flat(s: str) -> str:
    s = unicodedata.normalize("NFC", html.unescape(s).replace("ํา", "ำ"))
    s = re.sub(r"<br\s*/?>", " ", s)
    s = re.sub(r"<sup>.*?</sup>", "", s)
    s = re.sub(r"<[^>]+>", "", s)
    s = re.sub(r"\(\d\)|[\*¹²³⁰-₟|]", "", s)
    return re.sub(r"\s+", "", s).casefold()


def main() -> None:
    gold = [l.split("\t") for l in GOLD.read_text(encoding="utf-8").splitlines() if l.strip()]
    th = [(a, g) for a, g in gold if THAI.search(g)]
    en = [(a, g) for a, g in gold if not THAI.search(g)]
    res = {"page": PAGE, "names": {"thai": len(th), "latin": len(en)}, "rule": RULE,
           "readers": {}}
    print(f"{PAGE}: ชื่อไทย {len(th)} ชื่ออังกฤษ {len(en)}")
    for d in sorted(p for p in OUT.iterdir() if (p / f"{PAGE}.txt").exists()):
        text = flat((d / f"{PAGE}.txt").read_text(encoding="utf-8"))
        wt = [a for a, g in th if flat(g) not in text]
        we = [a for a, g in en if flat(g) not in text]
        res["readers"][d.name] = {"thai_wrong": len(wt), "latin_wrong": len(we),
                                  "thai_wrong_ids": wt, "latin_wrong_ids": we}
        print(f"  {d.name:26s} ชื่อไทยผิด {len(wt):2d}/{len(th)}  ชื่ออังกฤษผิด {len(we):2d}/{len(en)}")
    RUN.write_text(json.dumps(res, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"-> {RUN.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
