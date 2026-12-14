#!/usr/bin/env python3
"""Unit 3-4 ขั้น Break: เปิดดูข้อที่ v2_vector ตอบพลาด ตั้งชื่อ แล้วนับ

    .venv/bin/python tools/u4_break.py
ผลไปที่ runs/u4_break.json ไม่แตะ runs/v2_vector.json, TABLE.md, CHANGELOG.md

ไม่ embed อะไรใหม่ทั้งนั้น อ่าน vector จาก corpus/emb อย่างเดียว ถ้าไม่มีจะหยุดและบอกคำสั่งสร้าง
ต้องมีในเครื่องก่อน
  corpus/pages/          มากับ repo
  corpus/emb/            git ไม่เก็บ สร้างด้วย (ใส่ --runs/--table ไว้ที่ /tmp จะได้ไม่ทับไฟล์ใน repo)
      .venv/bin/python tools/run.py bot.v2_vector --runs /tmp/u4 --table /tmp/u4/TABLE.md
      EMBED_MODEL=BAAI/bge-m3 .venv/bin/python tools/run.py bot.v2_vector --runs /tmp/u4 --table /tmp/u4/TABLE.md
  โมเดลใน ~/.cache/huggingface  ใช้แค่ tokenizer กับ max_seq_length ส่วนตัดหัว (truncation)
      ถ้าไม่มี ส่วนนั้นจะเขียนว่า "ไม่มีในเครื่อง" แล้วข้าม (คำสั่งข้างบนโหลดให้ตอนรันครั้งแรก)

นิยามที่ใช้ในไฟล์ผล
  recall@k     ในคำถามที่ตอบได้ 25 ข้อ มีกี่ส่วนที่หน้าเฉลยอยู่ในหน้าของ k chunk แรก (แบบ lib/score.py)
               by_lang เก็บเป็น [จำนวนข้อ, recall]
  gold_chunk_rank
               อันดับของ chunk ที่ดีที่สุดของหน้าเฉลย (1 = มาเป็นอันดับแรก) โดนที่ k คือ rank <= k
  lenient      นับว่าโดนถ้าหน้าใดใน 5 อันดับแรก "มีคำตอบ" = ข้อความ expected จาก questions.tsv
               อยู่ในหน้านั้นแบบตรงตัว หลังยุบช่องว่างแบบเดียวกับ lib/chunk.py และไม่ติดตัวเลขหัวท้าย
               ("16,368.3" ไม่นับใน "116,368.35") หรือเป็นหน้าแฝดของหน้าแบบนั้น
  หน้าแฝด      เล่มอีกภาษาของบริษัทเดียวกัน เลขหน้าเดียวกัน (ptt-th p30 <-> ptt-en p30)
               สองฉบับหน้าตรงกัน 1:1 ไฟล์ผลมี twin_check ให้ดูว่าตัวเลขบนหน้าแฝดตรงกันจริงกี่คู่
"""
from __future__ import annotations

import json
import math
import os
import re
import statistics
import sys
from collections import Counter
from datetime import date
from pathlib import Path

os.environ.setdefault("HF_HUB_OFFLINE", "1")  # ห้ามดาวน์โหลดอะไรทั้งนั้น
os.environ.setdefault("TRANSFORMERS_OFFLINE", "1")

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.chdir(ROOT)  # bot/v2_vector.py อ่าน cache จาก Path("corpus/emb") แบบ relative

import lib.embed_local as embed_local
from bot import v2_vector
from lib.chunk import corpus_chunks
from lib.corpus import Corpus
from lib.evalset import load
from lib.score import score

OUT = ROOT / "runs/u4_break.json"
MODELS = ["paraphrase-multilingual-MiniLM-L12-v2", "BAAI/bge-m3"]
KS = (1, 5, 10, 20, 50)

# หกข้อตัวอย่างสำหรับโพสต์ (ของ MiniLM ตัวที่อยู่ใน runs/v2_vector.json)
# เหตุผลเขียนมือหลังเปิดอ่าน chunk อันดับ 1 เทียบหน้าเฉลย สคริปต์เช็กให้ว่ายังพลาดจริง
EXAMPLES = {
    "q13": "ไม่ได้พลาดจริง: อันดับ 1 คืองบกระแสเงินสด (หน้า 110 ใน PDF) ซึ่งพิมพ์ 20,062.5 ตัวเดียวกันไว้"
           " แต่เฉลยรับแค่หน้า 108 เฉลยแคบไป lenient นับข้อนี้",
    "q03": "หน้าสรุปภาพรวมต้นเล่ม มีคำว่า รายได้ กับ BDMS ครบ แต่ตัวเลขเป็นรายได้รวมปัดเศษ"
           " ไม่ใช่รายได้ค่ารักษาพยาบาล",
    "q09": "งบการเงินชุดเดียวกันแต่ผิดตาราง: ได้งบกระแสเงินสด ปีเดียวกัน หัวตาราง 2566 2567 2568"
           " หน้าตาเหมือนงบกำไรขาดทุนที่ถาม",
    "q10": "ถามอังกฤษแต่ได้หน้าไทย 4 ใน 5 (งบกระแสเงินสดฉบับไทย) หน้าตารางตัวเลขสองภาษาคล้ายกัน"
           " จนโมเดลแยกไม่ออก หน้าเฉลยตกไปไกลมาก",
    "q16": "ถามไทย เฉลยอยู่ฉบับอังกฤษ: 5 อันดับแรกเป็นหน้าฉบับไทยของ ปตท. หมด และข้อความพัง (ก๊าร, ที่่�)",
    "q20": "คำถามสั้น คำที่เด่นสุดคือ BDMS: ได้หน้าที่พูดชื่อ BDMS ซ้ำๆ (นวัตกรรม BURT)"
           " ทั้งที่ chunk เฉลยมีคำตอบอยู่ในประโยคแรก",
}


def no_compute():
    m = embed_local.MODEL
    sys.exit(f"\nหยุด: ไม่มี vector ของ {m} ใน corpus/emb (สคริปต์นี้ไม่ embed เอง)\n"
             f"สร้างด้วย: EMBED_MODEL={m} .venv/bin/python tools/run.py bot.v2_vector "
             f"--runs /tmp/u4 --table /tmp/u4/TABLE.md")


def rankings(model: str, corpus, questions: list[str], n_chunks: int) -> dict:
    """เรียง chunk ทั้งหมดต่อคำถาม ด้วยโค้ดของ bot เอง (retrieve(q, ทั้งหมด) = ลำดับเต็ม)"""
    embed_local.MODEL = model  # embed() อ่านตัวแปรนี้ตอนเรียก ชื่อ cache จึงตามโมเดล
    retrieve = v2_vector.build(corpus)
    return {q: retrieve(q, n_chunks) for q in questions}


def norm(s: str) -> str:
    return " ".join(s.split())  # แบบเดียวกับ lib/chunk.py


def has_answer(page: str, expected: str) -> bool:
    return re.search(r"(?<!\d)" + re.escape(norm(expected)) + r"(?!\d)", page) is not None


def twin(corpus, doc: str, page: int):
    d = corpus.docs[doc]
    for o in corpus.docs.values():
        if o.ticker == d.ticker and o.lang != d.lang and page <= o.pages:
            return (o.id, page)
    return None


def truncation(model: str, chunks, corpus) -> dict:
    from sentence_transformers import SentenceTransformer
    try:
        st = SentenceTransformer(model)  # แบบเดียวกับ lib/embed_local.py ไม่ตั้ง max_seq_length
    except OSError as e:
        return {"skipped": f"ไม่มีโมเดลในเครื่อง ({type(e).__name__})"}
    tok, mx = st.tokenizer, st.max_seq_length
    room = mx - tok.num_special_tokens_to_add()  # หัวท้าย [CLS]/[SEP] กินไปสองที่
    out = {"max_seq_length": mx, "content_tokens_read": room,
           "how": "chunk ไทย/อังกฤษ = ตามภาษาของเล่ม; นับโทเคนไม่รวมตัวหัวท้าย;"
                  " อ่านได้ = min(1, content_tokens_read / โทเคนของ chunk ความยาวกลางๆ)"}
    for lang in ("th", "en"):
        texts = [c.text for c in chunks if corpus.docs[c.doc].lang == lang]
        n = [len(ids) for ids in tok(texts, add_special_tokens=False)["input_ids"]]
        med = statistics.median(n)
        out[f"chunks_{lang}"] = {
            "n": len(n), "median_tokens": med, "max_tokens": max(n),
            "share_longer_than_max": round(sum(x > room for x in n) / len(n), 4),
            "share_read_of_median_chunk": round(min(1.0, room / med), 4),
        }
    return out


def main() -> None:
    corpus = Corpus(ROOT / "corpus")
    rows = load(ROOT / "sessions/01-test-set/questions.tsv")
    ans = [r for r in rows if r.answerable]
    chunks = corpus_chunks(corpus)
    pages = {p: norm(corpus.page_text(*p)) for p in corpus.all_pages()}
    embed_local._load = no_compute  # vector ไหนไม่มีใน cache ให้หยุด ไม่ใช่แอบโหลดโมเดลมา embed

    # --- เฉลย: หน้าไหนมีคำตอบบ้าง ---
    key, twin_ok, twin_n = {}, 0, 0
    for r in ans:
        found = sorted(p for p, t in pages.items() if has_answer(t, r.expected))
        twins = sorted({twin(corpus, *p) for p in found} - set(found) - {None})
        for p in found:
            twin_n += 1
            twin_ok += twin(corpus, *p) in found
        key[r.id] = {"text": found, "twin": twins}
    gold = {r.id: (r.doc, r.page) for r in ans}
    ok = {i: set(map(tuple, k["text"])) | set(map(tuple, k["twin"])) for i, k in key.items()}
    golds = Counter(gold.values())
    answer_key = {
        "n_answerable": len(ans),
        "distinct_gold_pages": len(golds),
        "questions_per_gold_page": [[d, p, n] for (d, p), n in golds.most_common()],
        "expected_on_gold_page": sum(gold[r.id] in key[r.id]["text"] for r in ans),
        "expected_text_on_another_page": sum(any(p != gold[r.id] for p in key[r.id]["text"]) for r in ans),
        "another_answer_page_incl_twin": sum(len(ok[r.id] - {gold[r.id]}) > 0 for r in ans),
        "another_answer_page_same_doc": sum(any(p[0] == r.doc for p in ok[r.id] - {gold[r.id]}) for r in ans),
        "extra_answer_pages_total": sum(len(ok[r.id] - {gold[r.id]}) for r in ans),
        "twin_check": {"pages_with_expected_text": twin_n, "twin_also_has_it": twin_ok,
                       "note": "ที่ไม่ตรงคือวันที่/คำที่แปลแล้วเขียนคนละแบบ เช่น October 30, 1969 กับ 30 ตุลาคม 2512"},
        "per_question": [{"id": r.id, "expected": r.expected, "gold": list(gold[r.id]),
                          "extra_pages_text": [list(p) for p in key[r.id]["text"] if p != gold[r.id]],
                          "extra_pages_twin": [list(p) for p in key[r.id]["twin"] if p != gold[r.id]]}
                         for r in ans],
    }

    # --- พื้นสุ่ม: หยิบ 5 หน้าจาก 862 หน้า ---
    n_pages = len(pages)
    p_hit = 1 - math.comb(n_pages - 1, 5) / math.comb(n_pages, 5)  # = 5/862
    v1 = json.loads((ROOT / "runs/v1_random.json").read_text(encoding="utf-8"))
    floor = {
        "pages": n_pages, "picks": 5,
        "formula": "1 - C(N-1,5)/C(N,5) = 5/N",
        "expected_recall@5": round(p_hit, 4),
        "chance_a_random_run_scores_0.00": round((1 - p_hit) ** len(ans), 4),
        "expected_lenient_recall@5": round(sum(
            1 - math.comb(n_pages - len(ok[r.id]), 5) / math.comb(n_pages, 5) for r in ans) / len(ans), 4),
        "runs/v1_random.json_recall@5": v1["metrics"]["recall@5"],
    }

    # --- สองโมเดล ---
    run_v2 = json.loads((ROOT / "runs/v2_vector.json").read_text(encoding="utf-8"))
    models, hits5 = {}, {}
    for model in MODELS:
        order = rankings(model, corpus, [r.question for r in ans], len(chunks))
        retrieve = lambda q, k: order[q][:k]
        rec = {}
        for k in KS:
            m = score(rows, retrieve, k=k)
            rec[f"recall@{k}"] = m[f"recall@{k}"]
            rec[f"by_lang@{k}"] = {g: [v["n"], v[f"recall@{k}"]] for g, v in m["by_lang"].items()}
        per = []
        for r in ans:
            o = order[r.question]
            rank = next(i for i, c in enumerate(o, 1) if (c.doc, c.page) == gold[r.id])
            top5 = [(c.doc, c.page) for c in o[:5]]
            per.append({"id": r.id, "q_lang": r.q_lang, "gold": list(gold[r.id]), "gold_chunk_rank": rank,
                        "top5": [list(p) for p in top5],
                        "lenient_pages": [list(p) for p in top5 if p in ok[r.id]]})
        for k in KS:  # ไม้บรรทัดของ score.py กับ gold_chunk_rank ต้องเห็นตรงกัน
            assert rec[f"recall@{k}"] == round(sum(q["gold_chunk_rank"] <= k for q in per) / len(ans), 4), (model, k)
        hits5[model] = [q["id"] for q in per if q["gold_chunk_rank"] <= 5]
        len5 = [q["id"] for q in per if q["lenient_pages"]]
        info = {
            **rec,
            "median_gold_chunk_rank": statistics.median(q["gold_chunk_rank"] for q in per),
            "hits@5": hits5[model],
            "lenient_recall@5": round(len(len5) / len(ans), 4),
            "lenient_hits@5": len5,
            "lenient_only@5": {q["id"]: q["lenient_pages"] for q in per
                               if q["lenient_pages"] and q["id"] not in hits5[model]},
        }
        if run_v2["config"]["model"] == model:  # เช็กว่าเรียงได้เหมือน run จริงที่อยู่ในตาราง
            got = {g["id"]: g["got"] for g in run_v2["per_question"]}
            info["top5_same_as_runs_v2_vector"] = sum(got[q["id"]] == q["top5"] for q in per)
        info["truncation"] = truncation(model, chunks, corpus)
        info["per_question"] = per
        models[model] = info
        if model == MODELS[0]:
            order0, per0 = order, {q["id"]: q for q in per}

    a, b = (set(hits5[m]) for m in MODELS)
    overlap = {"both": sorted(a & b), "only_" + MODELS[0]: sorted(a - b), "only_" + MODELS[1]: sorted(b - a)}

    examples = []
    for qid, reason in EXAMPLES.items():
        r, q = next(r for r in ans if r.id == qid), per0[qid]
        assert q["gold_chunk_rank"] > 5, f"{qid} ไม่ได้พลาดแล้ว ตัวอย่างต้องเขียนใหม่"
        o = order0[r.question]
        c, g = o[0], o[q["gold_chunk_rank"] - 1]
        examples.append({"id": qid, "question": r.question, "gold": q["gold"],
                         "gold_chunk_rank": q["gold_chunk_rank"], "top5": q["top5"],
                         "first_text": c.text[:200], "gold_chunk_text": g.text[:200], "reason": reason})

    out = {
        "generated": date.today().isoformat(),
        "evalset": "sessions/01-test-set/questions.tsv", "n_chunks": len(chunks),
        "lenient_rule": "หน้ามีข้อความ expected ตรงตัว (ยุบช่องว่าง, ไม่ติดตัวเลขหัวท้าย) หรือเป็นหน้าแฝดอีกภาษาของหน้าแบบนั้น",
        "answer_key": answer_key,
        "random_floor": floor,
        "models": models,
        "hits@5_overlap": overlap,
        "examples_" + MODELS[0]: examples,
    }
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

    print(f"\nเฉลย: {answer_key['distinct_gold_pages']} หน้า สำหรับ {len(ans)} ข้อ; "
          f"คำตอบอยู่หน้าอื่นด้วย {answer_key['expected_text_on_another_page']} ข้อ "
          f"(รวมหน้าแฝด {answer_key['another_answer_page_incl_twin']} ข้อ)")
    print(f"สุ่ม 5 หน้า: คาดว่า recall@5 = {floor['expected_recall@5']} (runs/v1_random.json = {floor['runs/v1_random.json_recall@5']})")
    for m, i in models.items():
        print(f"{m}: " + " ".join(f"@{k}={i[f'recall@{k}']}" for k in KS)
              + f" | lenient@5={i['lenient_recall@5']} | hits@5 {i['hits@5']}")
        t = i["truncation"]
        if "skipped" not in t:
            print(f"  อ่านได้ {t['content_tokens_read']} โทเคน: chunk ไทยกลางๆ อ่านได้ {t['chunks_th']['share_read_of_median_chunk']:.0%}"
                  f" อังกฤษ {t['chunks_en']['share_read_of_median_chunk']:.0%}")
    print(f"โดนทั้งสองโมเดล: {overlap['both']}\n-> {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
