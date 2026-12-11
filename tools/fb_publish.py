"""แปลงร่างโพสต์ (markdown) เป็นไฟล์พร้อมวาง Facebook: posts/epNN-*.publish.md

    .venv/bin/python tools/fb_publish.py posts/ep01-ask-without-docs.md
ถ้อยคำเดิมทุกคำ แค่ลบ markdown (Facebook ไม่แสดง): หัวข้อเป็นบรรทัดธรรมดา, ตัวหนา/เอียง/โค้ดหาย,
bullet เป็น •, ตารางเป็นบรรทัดคั่นด้วย · (ตารางตัวจริงไปเป็นรูปด้วย tools/make_cover.py)
ถ้ามีไฟล์ .publish.md อยู่แล้ว ส่วน caption / first comment ที่เขียนไว้จะถูกเก็บไว้ ไม่เขียนทับ
"""
from __future__ import annotations

import re
import sys
from pathlib import Path


def to_plain(md: str) -> str:
    out = []
    for l in md.splitlines()[1:]:  # บรรทัดแรก = ชื่อตอน อยู่บนปกแล้ว
        if l.startswith("> ") or l.strip() == "---" or re.match(r"^\|[-| :]+\|$", l):
            continue
        if l.startswith("|"):
            l = " · ".join(c.strip() for c in l.strip("|").split("|"))
        l = re.sub(r"^#{1,6} ", "", l)
        l = re.sub(r"^- ", "• ", l)
        l = l.replace("**", "").replace("`", "")
        l = re.sub(r"(?<![\w*])\*([^*]+)\*(?!\w)", r'"\1"', l)  # ตัวเอียง -> "คำพูด"
        out.append(l)
    return re.sub(r"\n{3,}", "\n\n", "\n".join(out)).strip()


def keep(old: str, head: str, nxt: str, default: str) -> str:
    if f"## {head}" in old:
        return old.split(f"## {head}", 1)[1].split(f"## {nxt}", 1)[0].strip()
    return default


def main(src: str) -> None:
    p = Path(src)
    pub = p.with_name(p.stem + ".publish.md")
    old = pub.read_text(encoding="utf-8") if pub.exists() else ""
    num = re.match(r"ep(\d+)", p.name).group(1)
    cand = [f"posts/covers/ep{num}.png", f"posts/covers/ep{num}-table.png", f"posts/covers/ep{num}-map.png"]
    pics = [c for c in cand if Path(c).exists()]  # ปก, ตาราง (ถ้ามี), แผนที่ระบบ (tools/make_map.py)
    cap = keep(old, "GROUP SHARING CAPTION", "FIRST COMMENT", "<<< OPERATOR: caption ≤45 คำ ย่อหน้าเดียว >>>")
    fc = keep(old, "FIRST COMMENT", "OPEN", "<<< OPERATOR: ลิงก์และที่มา >>>")
    opn = keep(old, "OPEN", "\0", "- push repo ก่อนโพสต์")
    pub.write_text(f"""# EP {num} · paste-ready (Facebook)

สร้างจาก {p.as_posix()} ด้วย tools/fb_publish.py (ถ้อยคำเดิมทุกคำ แค่ลบ markdown)
รูปที่แนบ ตามลำดับ: {" , ".join(pics)}

## Post Body

{to_plain(p.read_text(encoding="utf-8"))}

## GROUP SHARING CAPTION

{cap}

## FIRST COMMENT

{fc}

## OPEN

{opn}
""", encoding="utf-8")
    print(pub)


if __name__ == "__main__":
    for a in sys.argv[1:] or sys.exit("usage: fb_publish.py posts/epNN-*.md"):
        main(a)
