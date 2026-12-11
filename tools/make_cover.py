"""ปกโพสต์ซีรีส์ "ใครอยากจะเป็น FDE": ส่วนบนคงที่ ส่วนล่างเปลี่ยนตามตอน

    .venv/bin/python tools/make_cover.py posts/ep00-opener.md
อ่านชื่อตอนจากบรรทัด "# EP NN — ชื่อ" ในไฟล์โพสต์ แล้วเขียน posts/covers/epNN.png (1080x1080)
ต้องมี Google Chrome (ใช้ headless screenshot) และเน็ต (โหลดฟอนต์ Anuphan จาก Google Fonts)
"""
from __future__ import annotations

import html
import re
import subprocess
import sys
import tempfile
from pathlib import Path

CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
ROOT = Path(__file__).resolve().parent.parent

TEMPLATE = """<!DOCTYPE html><html lang="th"><head><meta charset="UTF-8">
<link href="https://fonts.googleapis.com/css2?family=Anuphan:wght@500;700&family=Fragment+Mono&display=swap" rel="stylesheet">
<style>
html,body{{margin:0;width:1080px;height:1080px;overflow:hidden}}
body{{background:#1e3a5f;color:#f4f1ea;font-family:"Anuphan",sans-serif;display:flex;flex-direction:column;
 justify-content:space-between;padding:96px 92px;box-sizing:border-box;
 background-image:repeating-linear-gradient(90deg,rgba(255,255,255,.045) 0 2px,transparent 2px 72px)}}
.top{{border-bottom:2px solid rgba(244,241,234,.3);padding-bottom:28px}}
.series{{font-size:64px;font-weight:700;line-height:1.3}}
.sub{{font-family:"Fragment Mono",monospace;font-size:24px;letter-spacing:.14em;color:#e0b354;margin-top:6px}}
.ep{{font-family:"Fragment Mono",monospace;font-size:34px;letter-spacing:.2em;color:#e0b354;margin-bottom:18px}}
.title{{font-size:{size}px;font-weight:700;line-height:1.45;max-width:880px}}
.foot{{font-family:"Fragment Mono",monospace;font-size:22px;opacity:.6;margin-top:36px}}
</style></head><body>
<div class="top"><div class="series">ใครอยากจะเป็น FDE</div><div class="sub">FORWARD DEPLOYED ENGINEER</div></div>
<div><div class="ep">EP {num}</div><div class="title">{title}</div><div class="foot">Agent Dev Thailand · github.com/agent-dev-thai/fde-101</div></div>
</body></html>"""


def main(post: str) -> None:
    p = Path(post)
    first = p.read_text(encoding="utf-8").splitlines()[0]
    m = re.match(r"# EP (\d+)\s*[—-]\s*(.+)", first)
    if not m:
        sys.exit(f"{p}: บรรทัดแรกต้องเป็น '# EP NN — ชื่อตอน'")
    num, title = m.group(1), m.group(2).strip()
    size = 76 if len(title) < 40 else 64
    out = ROOT / "posts/covers" / f"ep{num}.png"
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile("w", suffix=".html", delete=False, encoding="utf-8") as f:
        f.write(TEMPLATE.format(num=num, title=html.escape(title), size=size))
    subprocess.run([CHROME, "--headless=new", "--hide-scrollbars", "--window-size=1080,1080",
                    "--virtual-time-budget=6000", f"--screenshot={out}", f.name],
                   check=True, capture_output=True)
    Path(f.name).unlink()
    print(out)


if __name__ == "__main__":
    for a in sys.argv[1:] or sys.exit("usage: make_cover.py posts/epNN-*.md"):
        main(a)
