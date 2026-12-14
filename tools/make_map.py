"""แผนที่ระบบแชทบอท ที่เติมทีละตอน: posts/covers/epNN-map.png (1080x1350)

    .venv/bin/python tools/make_map.py 0 1
ทุกตอนแนบรูปเดียวกัน แต่สีต่างกัน: ทำแล้ว = ทึบ, ตอนนี้ = ทอง, ยังไม่ถึง = จางเส้นประ
เลข #N ในกล่อง = unit ใน LEARNING.md (ที่เดียวที่นิยาม unit)
"""
from __future__ import annotations

import html
import subprocess
import sys
import tempfile
from pathlib import Path

CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
ROOT = Path(__file__).resolve().parent.parent

# ตอนไหนสร้าง unit ไหน: เพิ่มบรรทัดเมื่อเขียนโพสต์ใหม่ (EP 00 = opener ยังไม่สร้างอะไร)
EPISODES = {0: [], 1: [0, 1], 2: [2, 3, 4]}

# id: (ข้อความ, unit, x, y, w, h) · unit None = ของที่มีอยู่แล้ว ไม่ต้องสร้าง
NODES = {
    "pdf": ("รายงาน 56-1 (PDF)", None, 60, 290, 210, 90),
    "tok": ("นับโทเคน", 1, 60, 400, 210, 56),
    "ext": ("ดึงข้อความ ไทย/อังกฤษ", 2, 320, 290, 210, 90),
    "chk": ("แบ่ง chunk", 6, 580, 290, 210, 90),
    "ctx": ("contextual chunk", 9, 580, 400, 210, 56),
    "emb": ("embedding", 4, 840, 270, 180, 62),
    "kw": ("keyword ไทย", 7, 840, 346, 180, 62),
    "q": ("คำถาม ไทย/อังกฤษ", None, 60, 600, 210, 90),
    "rt": ("router", 12, 320, 600, 210, 90),
    "ret": ("ค้นหาหน้า (hybrid)", 7, 580, 540, 210, 80),
    "rr": ("rerank", 8, 840, 540, 180, 80),
    "sem": ("semantic layer ตัวเลข", 11, 580, 680, 210, 80),
    "met": ("metric tool", 12, 840, 680, 180, 80),
    "ans": ("Claude ตอบ + เลขหน้า หรือปฏิเสธ", 10, 320, 820, 700, 84),
    "raw": ("ถาม LLM ตรงๆ (ไม่ให้เอกสาร)", 0, 60, 820, 210, 84),
}
EDGES = [("pdf", "ext", "h"), ("ext", "chk", "h"), ("chk", "emb", "h"), ("chk", "kw", "h"),
         ("chk", "ctx", "v"), ("pdf", "tok", "v"), ("kw", "ret", "idx"), ("q", "rt", "h"),
         ("rt", "ret", "h"), ("rt", "sem", "h"), ("ret", "rr", "h"), ("sem", "met", "h"),
         ("rr", "ans", "side"), ("met", "ans", "v"), ("q", "raw", "v")]
AROUND = [("eval + ชุดคำถาม", 3), ("gold หลายหน้า", 5), ("LLM judge", 13),
          ("ต้นทุน + cache", 14), ("latency + trace", 15), ("สิทธิ์เห็นเอกสาร", 16),
          ("MCP", 17), ("หน้าแชทใช้งานจริง", 18), ("โมเดลรันในเครื่อง", "local")]

COL = {"done": ("#A9C66B", "#14110D", "solid"), "now": ("#E2B25C", "#14110D", "solid"),
       "later": ("transparent", "rgba(242,236,223,.45)", "dashed"), "given": ("#2A241C", "#F2ECDF", "solid")}


def state(unit, ep):
    if unit is None:
        return "given"
    built = {u for e, us in EPISODES.items() if e < ep for u in us}
    return "now" if unit in EPISODES.get(ep, []) else "done" if unit in built else "later"


def box(label, unit, x, y, w, h, st, cls="n"):
    bg, fg, bd = COL[st]
    border = f"2px {bd} {'rgba(242,236,223,.35)' if st == 'later' else bg}"
    tag = f'<span class="u">#{unit}</span>' if isinstance(unit, int) else ""
    return (f'<div class="{cls} {st}" style="left:{x}px;top:{y}px;width:{w}px;height:{h}px;'
            f'background:{bg};color:{fg};border:{border}">{tag}{html.escape(label)}</div>')


def edge(a, b, kind, ep):
    _, _, ax, ay, aw, ah = NODES[a]
    lu, bu, bx, by, bw, bh = NODES[b]
    st = state(bu, ep)
    c = {"done": "#A9C66B", "now": "#E2B25C", "later": "rgba(242,236,223,.3)", "given": "#B8B09E"}[st]
    dash = ' stroke-dasharray="7 7"' if st == "later" else ""
    if kind == "h":
        x1, y1, x2, y2 = ax + aw, ay + ah / 2, bx, by + bh / 2
        mx = (x1 + x2) / 2
        d = f"M{x1},{y1} C{mx},{y1} {mx},{y2} {x2},{y2}"
    elif kind == "v":
        x1, y1 = ax + aw / 2, ay + ah
        x2, y2 = (x1 if bx <= x1 <= bx + bw else bx + bw / 2), by
        d = f"M{x1},{y1} L{x2},{y2}"
    elif kind == "idx":  # ดัชนี -> ค้นหา
        x1, y1, x2, y2 = ax + aw / 2, ay + ah, bx + bw / 2, by
        d = f"M{x1},{y1} C{x1},{y1 + 70} {x2},{y2 - 70} {x2},{y2}"
    else:  # side: rerank ลงไปคำตอบทางขวา
        x1, y1, x2, y2 = ax + aw, ay + ah / 2, bx + bw, by + bh / 2
        d = f"M{x1},{y1} L1045,{y1} L1045,{y2} L{x2},{y2}"
    return f'<path d="{d}" fill="none" stroke="{c}" stroke-width="3"{dash} marker-end="url(#a)"/>'


def page(ep):
    nodes = "".join(box(t, u, x, y, w, h, state(u, ep)) for t, u, x, y, w, h in NODES.values())
    edges = "".join(edge(a, b, k, ep) for a, b, k in EDGES)
    chips = "".join(box(t, u, 60 + (i % 3) * 330, 1010 + (i // 3) * 74, 300, 60, state(u, ep), "n chip")
                    for i, (t, u) in enumerate(AROUND))
    now = EPISODES.get(ep, [])
    sub = ("ภาพรวมทั้งระบบที่จะสร้าง · ยังไม่มีอะไรเลย" if not now
           else "ตอนนี้: " + " · ".join(f"#{u}" for u in now))
    return f"""<!DOCTYPE html><html lang="th"><head><meta charset="UTF-8">
<link href="https://fonts.googleapis.com/css2?family=Chakra+Petch:wght@600;700&family=IBM+Plex+Sans+Thai+Looped:wght@500;600&family=JetBrains+Mono:wght@400;500&display=swap" rel="stylesheet">
<style>
html,body{{margin:0;width:1080px;height:1350px;overflow:hidden}}
body{{background:#14110D;color:#F2ECDF;font-family:"IBM Plex Sans Thai Looped",sans-serif;position:relative;
 background-image:repeating-linear-gradient(90deg,rgba(242,236,223,.035) 0 2px,transparent 2px 72px)}}
.hd{{position:absolute;left:60px;top:56px;right:60px}}
.ep{{font-size:24px;color:#E2B25C}}.ep b{{font-family:"JetBrains Mono",monospace;font-weight:400;letter-spacing:.2em;margin-left:8px}}
h1{{font-family:"Chakra Petch",sans-serif;font-size:50px;margin:6px 0 4px;line-height:1.3}}.sub{{font-size:24px;opacity:.75}}
.lane{{position:absolute;left:60px;font-size:20px;opacity:.6;letter-spacing:0}}
.n{{position:absolute;box-sizing:border-box;border-radius:10px;padding:8px 40px 8px 14px;font-size:22px;font-weight:500;
 line-height:1.3;display:flex;align-items:center}}
.n .u{{font-family:"JetBrains Mono",monospace;font-size:15px;position:absolute;top:5px;right:9px;opacity:.75}}
.chip{{font-size:20px}}.later{{opacity:.85}}
.leg{{position:absolute;left:60px;right:60px;top:1262px;display:flex;gap:26px;font-size:19px;align-items:center}}
.leg i{{display:inline-block;width:22px;height:14px;border-radius:3px;margin-right:8px;vertical-align:middle}}
.repo{{margin-left:auto;font-family:"JetBrains Mono",monospace;font-size:16px;opacity:.55}}
svg{{position:absolute;inset:0}}
</style></head><body>
<div class="hd"><div class="ep">ใครอยากจะเป็น FDE ·<b>EP {ep:02d}</b></div><h1>แผนที่แชทบอท</h1><div class="sub">{sub}</div></div>
<div class="lane" style="top:248px">เตรียมเอกสาร (ทำครั้งเดียว)</div>
<div class="lane" style="top:500px">ตอบคำถาม</div>
<div class="lane" style="top:970px">รอบๆ ระบบ</div>
<svg width="1080" height="1350"><defs><marker id="a" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7"
 markerHeight="7" orient="auto"><path d="M0,0 L10,5 L0,10 z" fill="#F2ECDF" opacity=".8"/></marker></defs>{edges}</svg>
{nodes}{chips}
<div class="leg"><span><i style="background:#A9C66B"></i>ทำแล้ว</span><span><i style="background:#E2B25C"></i>ตอนนี้</span>
<span><i style="border:2px dashed rgba(242,236,223,.5)"></i>ยังไม่ถึง</span><span class="repo">github.com/agent-dev-thai/fde-101</span></div>
</body></html>"""


def main(ep: int) -> None:
    out = ROOT / "posts/covers" / f"ep{ep:02d}-map.png"
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile("w", suffix=".html", delete=False, encoding="utf-8") as f:
        f.write(page(ep))
    subprocess.run([CHROME, "--headless=new", "--hide-scrollbars", "--window-size=1080,1350",
                    "--virtual-time-budget=6000", f"--screenshot={out}", f.name],
                   check=True, capture_output=True)
    Path(f.name).unlink()
    print(out)


if __name__ == "__main__":
    for a in sys.argv[1:] or sys.exit("usage: make_map.py <ep> [<ep> ...]"):
        main(int(a))
