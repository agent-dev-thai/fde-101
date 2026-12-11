"""ปกโพสต์ซีรีส์ "ใครอยากจะเป็น FDE": ส่วนบนคงที่ ส่วนล่างเปลี่ยนตามตอน

    .venv/bin/python tools/make_cover.py posts/ep00-opener.md
อ่านชื่อตอนจากบรรทัด "# EP NN — ชื่อ" ในไฟล์โพสต์ แล้วเขียน posts/covers/epNN.png (1080x1080)
ถ้าโพสต์มีตาราง markdown จะเขียน posts/covers/epNN-table.png ด้วย (Facebook แสดงตารางไม่ได้ จึงแนบเป็นรูป)
ต้องมี Google Chrome (ใช้ headless screenshot) และเน็ต (โหลดฟอนต์ตาม CI ของเพจ: Chakra Petch, IBM Plex Sans Thai Looped, JetBrains Mono)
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
<link href="https://fonts.googleapis.com/css2?family=Chakra+Petch:wght@600;700&family=IBM+Plex+Sans+Thai+Looped:wght@500;600&family=JetBrains+Mono:wght@400;500&display=swap" rel="stylesheet">
<style>
html,body{{margin:0;width:1080px;height:1080px;overflow:hidden}}
body{{background:#14110D;color:#F2ECDF;font-family:"IBM Plex Sans Thai Looped",sans-serif;display:flex;flex-direction:column;
 justify-content:space-between;padding:96px 92px;box-sizing:border-box;
 background-image:repeating-linear-gradient(90deg,rgba(242,236,223,.035) 0 2px,transparent 2px 72px)}}
.top{{border-bottom:2px solid rgba(242,236,223,.3);padding-bottom:28px}}
.series{{font-family:"Chakra Petch",sans-serif;font-size:64px;font-weight:700;line-height:1.3}}
.sub{{font-family:"JetBrains Mono",monospace;font-size:24px;letter-spacing:.14em;color:#E2B25C;margin-top:6px}}
.ep{{font-family:"JetBrains Mono",monospace;font-size:34px;letter-spacing:.2em;color:#E2B25C;margin-bottom:18px}}
.title{{font-family:"Chakra Petch",sans-serif;font-size:{size}px;font-weight:700;line-height:1.45;max-width:880px}}
.foot{{font-family:"JetBrains Mono",monospace;font-size:22px;opacity:.6;margin-top:36px}}
</style></head><body>
<div class="top"><div class="series">ใครอยากจะเป็น FDE</div><div class="sub">FORWARD DEPLOYED ENGINEER</div></div>
<div><div class="ep">EP {num}</div><div class="title">{title}</div><div class="foot">Agent Dev Thailand · github.com/agent-dev-thai/fde-101</div></div>
</body></html>"""


TABLE = """<!DOCTYPE html><html lang="th"><head><meta charset="UTF-8">
<link href="https://fonts.googleapis.com/css2?family=Chakra+Petch:wght@600;700&family=IBM+Plex+Sans+Thai+Looped:wght@500;600&family=JetBrains+Mono:wght@400;500&display=swap" rel="stylesheet">
<style>
html,body{{margin:0;width:1080px;height:1080px;overflow:hidden}}
body{{background:#14110D;color:#F2ECDF;font-family:"IBM Plex Sans Thai Looped",sans-serif;padding:84px 72px;box-sizing:border-box;
 display:flex;flex-direction:column;justify-content:center;
 background-image:repeating-linear-gradient(90deg,rgba(242,236,223,.035) 0 2px,transparent 2px 72px)}}
.ep{{font-family:"JetBrains Mono",monospace;font-size:26px;letter-spacing:.2em;color:#E2B25C}}
h1{{font-family:"Chakra Petch",sans-serif;font-size:46px;line-height:1.4;margin:10px 0 40px}}
table{{width:100%;border-collapse:collapse;font-size:27px}}td+td{{white-space:nowrap}}
th{{text-align:left;font-family:"IBM Plex Sans Thai Looped",sans-serif;font-size:22px;font-weight:500;letter-spacing:0;
 color:rgba(242,236,223,.6);border-bottom:2px solid rgba(242,236,223,.3);padding:0 14px 16px}}
td{{padding:22px 14px;border-bottom:1px solid rgba(242,236,223,.15);vertical-align:top}}
td.v{{color:#A9C66B}}td.x{{color:#E0763A;font-weight:700}}
.foot{{font-family:"JetBrains Mono",monospace;font-size:20px;opacity:.55;margin-top:36px}}
</style></head><body><div class="ep">EP {num}</div><h1>{head}</h1>
<table><thead><tr>{th}</tr></thead><tbody>{rows}</tbody></table>
<div class="foot"><span style="font-family:'IBM Plex Sans Thai Looped',sans-serif">ใครอยากจะเป็น FDE</span> · github.com/agent-dev-thai/fde-101</div></body></html>"""


def shoot(page: str, out: Path) -> None:
    with tempfile.NamedTemporaryFile("w", suffix=".html", delete=False, encoding="utf-8") as f:
        f.write(page)
    subprocess.run([CHROME, "--headless=new", "--hide-scrollbars", "--window-size=1080,1080",
                    "--virtual-time-budget=6000", f"--screenshot={out}", f.name],
                   check=True, capture_output=True)
    Path(f.name).unlink()
    print(out)


def plain(s: str) -> str:
    return html.escape(re.sub(r"[*`]", "", s).strip().rstrip(":"))


def table_png(lines: list[str], num: str, out: Path) -> None:
    i = next(k for k, l in enumerate(lines) if l.startswith("|"))
    head = next((l for l in reversed(lines[:i]) if l.strip()), "")
    rows = []
    for l in lines[i:]:
        if not l.startswith("|"):
            break
        if not re.match(r"^\|[-| :]+\|$", l):
            rows.append([c.strip() for c in l.strip("|").split("|")])
    th = "".join(f"<th>{plain(c)}</th>" for c in rows[0])
    body = "".join("<tr>" + "".join(
        f'<td class="{"x" if "✗" in c else "v" if "✓" in c else ""}">{plain(c)}</td>' for c in r) + "</tr>"
        for r in rows[1:])
    shoot(TABLE.format(num=num, head=plain(head), th=th, rows=body), out)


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
    shoot(TEMPLATE.format(num=num, title=html.escape(title), size=size), out)
    lines = p.read_text(encoding="utf-8").splitlines()
    if any(l.startswith("|") for l in lines):
        table_png(lines, num, out.with_name(f"ep{num}-table.png"))


if __name__ == "__main__":
    for a in sys.argv[1:] or sys.exit("usage: make_cover.py posts/epNN-*.md"):
        main(a)
