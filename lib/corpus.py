"""คอร์ปัส: โหลดข้อความต่อหน้า และยืนยันว่าไฟล์ไม่เปลี่ยน

สัญญาข้อเดียวของไฟล์นี้: ถ้า sha256 ไม่ตรง manifest ตัวเลขทุกตัวที่วัดไว้ก่อนหน้าเป็นโมฆะ
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Doc:
    id: str
    ticker: str
    lang: str
    pages: int
    sha256: str
    source_url: str
    retrieved_at: str


class Corpus:
    def __init__(self, root: Path):
        self.root = Path(root)
        raw = json.loads((self.root / "manifest.json").read_text(encoding="utf-8"))
        self.docs = {d["id"]: Doc(**d) for d in raw["docs"]}

    def page_text(self, doc_id: str, page: int) -> str:
        p = self.root / "pages" / doc_id / f"p{page:04d}.txt"
        return p.read_text(encoding="utf-8") if p.exists() else ""

    def all_pages(self) -> list[tuple[str, int]]:
        return [(d.id, n) for d in self.docs.values() for n in range(1, d.pages + 1)]

    def verify_pdfs(self) -> list[str]:
        """เช็ก sha256 ของ PDF ถ้ามีในเครื่อง ถ้าไม่มีไฟล์ถือว่าข้าม ไม่ใช่ผ่าน"""
        errs = []
        for d in self.docs.values():
            f = self.root / "raw" / f"{d.id}.pdf"
            if not f.exists():
                errs.append(f"SKIP {d.id}: ไม่มี raw/{d.id}.pdf ในเครื่อง")
                continue
            got = hashlib.sha256(f.read_bytes()).hexdigest()
            if got != d.sha256:
                errs.append(f"FAIL {d.id}: sha256 ไม่ตรง manifest ({got[:12]} != {d.sha256[:12]})")
        return errs

    def verify_pages(self) -> list[str]:
        errs = []
        for d in self.docs.values():
            missing = [n for n in range(1, d.pages + 1)
                       if not (self.root / "pages" / d.id / f"p{n:04d}.txt").exists()]
            if missing:
                errs.append(f"FAIL {d.id}: ไม่มีไฟล์หน้า {len(missing)} หน้า เช่น {missing[:5]}")
        return errs
