#!/usr/bin/env python3
"""ดูข้อมูลดิบทีละข้อ แล้วจดว่าพังแบบไหน — ไม่ใช่ dashboard

field guide ข้อ 2 เรียกของชิ้นนี้ว่าการลงทุนที่สำคัญที่สุด Nurture Boss ทำ date handling
จาก 33% เป็น 95% ด้วยการนั่งอ่าน log แล้วจดข้างๆ ไม่ใช่ด้วยการเพิ่ม metric
อ่าน JSON ไม่นับว่าได้ดูข้อมูล

    python tools/view.py runs/v1_random.json > view.html

จดโน้ตในหน้าเว็บ กด "คัดลอกโน้ตเป็น TSV" แล้ววางกลับลง notes/<run_id>.tsv
"""
import html
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from lib.corpus import Corpus
from lib.evalset import load

run = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
corpus = Corpus(Path(sys.argv[2] if len(sys.argv) > 2 else "corpus"))
rows = {r.id: r for r in load(Path(sys.argv[3] if len(sys.argv) > 3
                                  else "sessions/01-test-set/questions.tsv"))}

PAGE_CHARS = 1200
cards = []
for q in run["per_question"]:
    r = rows.get(q["id"])
    if r is None:
        continue
    gold = corpus.page_text(r.doc, r.page)[:PAGE_CHARS] if r.page else ""
    got = "".join(
        f'<div class=pg><b>{html.escape(d)} น.{p}</b>'
        f'<pre>{html.escape(corpus.page_text(d, p)[:PAGE_CHARS])}</pre></div>'
        for d, p in q["got"])
    cards.append(f"""<section class="{'hit' if q['hit'] else 'miss'}">
<header><span class=id>{html.escape(q['id'])}</span>
<span class=sc>{html.escape(q.get('scenario',''))}</span>
<span class=lg>ถาม {q['q_lang']} / เอกสาร {q['doc_lang']}</span>
<span class=vd>{'HIT' if q['hit'] else 'MISS'}</span></header>
<p class=q>{html.escape(r.question)}</p>
<div class=cols>
<div class=col><h4>หน้าที่ควรเจอ — {html.escape(r.doc)} น.{r.page}</h4>
<p class=exp>คำตอบ: {html.escape(r.expected)}</p><pre>{html.escape(gold)}</pre></div>
<div class=col><h4>หน้าที่ระบบคืนมา {len(q['got'])} หน้า</h4>{got}</div>
</div>
<textarea data-id="{html.escape(q['id'])}" placeholder="พังแบบไหน จดเป็นภาษาคนที่นี่">{html.escape(q.get('note',''))}</textarea>
</section>""")

print(f"""<!doctype html><meta charset=utf-8><title>{run['run_id']}</title>
<style>
body{{font:15px/1.6 system-ui,sans-serif;max-width:1100px;margin:2rem auto;padding:0 1rem}}
section{{border:1px solid #ddd;border-left:5px solid #999;margin:1.2rem 0;padding:.8rem}}
.hit{{border-left-color:#2a2}}.miss{{border-left-color:#c33}}
header{{display:flex;gap:.8rem;align-items:center;font-size:13px;color:#555}}
.id{{font-weight:700;color:#000}}.sc{{background:#eef;padding:1px 6px;border-radius:3px}}
.vd{{margin-left:auto;font-weight:700}}.hit .vd{{color:#2a2}}.miss .vd{{color:#c33}}
.q{{font-size:17px;font-weight:600;margin:.5rem 0}}
.cols{{display:grid;grid-template-columns:1fr 1fr;gap:1rem}}
h4{{margin:.3rem 0;font-size:13px;color:#444}}
.exp{{margin:.2rem 0;font-size:13px;color:#063}}
pre{{white-space:pre-wrap;font-size:11px;background:#fafafa;padding:.5rem;max-height:200px;overflow:auto;margin:.2rem 0}}
textarea{{width:100%;min-height:3rem;margin-top:.6rem;font:14px system-ui}}
button{{position:fixed;top:1rem;right:1rem;padding:.6rem 1rem;font-size:14px}}
</style>
<button onclick="cp()">คัดลอกโน้ตเป็น TSV</button>
<h1>{run['run_id']} · {run['retriever']}</h1>
<p>recall@5 = <b>{run['metrics'].get('recall@5')}</b> · n={run['metrics'].get('n')}
 · ชุดคำถาม <code>{run.get('evalset_sha256')}</code> · {run['date']}</p>
<p><b>วิธีใช้:</b> อ่านทุกข้อที่ MISS ก่อน จดว่าพังแบบไหนด้วยคำของตัวเอง
ยังไม่ต้องจัดกลุ่ม จัดทีหลังตอนอ่านจบ แล้วค่อยนับ</p>
{''.join(cards)}
<script>
function cp(){{
 const out=[...document.querySelectorAll('textarea')]
   .filter(t=>t.value.trim()).map(t=>t.dataset.id+'\\t'+t.value.replace(/\\s+/g,' ').trim());
 navigator.clipboard.writeText('id\\tnote\\n'+out.join('\\n'));
 alert(out.length+' โน้ตคัดลอกแล้ว');
}}
</script>""")
