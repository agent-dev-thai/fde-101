# รันบนเครื่องตัวเอง

## เช็กเครื่องก่อน

```
git clone git@github.com:agent-dev-thai/fde-101.git && cd fde-101
python3 tools/doctor.py
```

บอกว่าขาดอะไร พร้อมคำสั่งติดตั้งแยกตาม OS ต้องผ่านก่อนทำข้อต่อไป

จำเป็นวันนี้: python 3.10+, `pdftotext` และ `pdfinfo` (poppler), numpy
ยังไม่จำเป็น: key สำหรับ embedding (EP 04) และ `ANTHROPIC_API_KEY` (ชั้นตอบคำถาม)
**Anthropic ไม่มี embedding API** — ตัว embedding ต้องใช้ Gemini, OpenAI, Voyage หรือ Cohere

## หนึ่ง — คอร์ปัส

```
python3 tools/ingest.py          # ครั้งแรกจะสร้าง corpus/sources.tsv เปล่าให้
```

เติม `corpus/sources.tsv` สี่ช่อง `id` `ticker` `lang` `source_url`
แล้ววางไฟล์ไว้ที่ `corpus/raw/<id>.pdf`

```
id          ticker  lang  source_url
aot-th      AOT     th    https://...
aot-en      AOT     en    https://...
```

3 บริษัท × 2 ภาษา = 6 แถว 6 ไฟล์ จับคู่ `ticker` ให้ตรงกัน ไม่ตรงคู่แล้วแยกตัวแปรภาษาไม่ออก

```
python3 tools/ingest.py          # เขียน corpus/pages/ + manifest.json
```

พิมพ์ตารางออกมา: จำนวนหน้า ตัวอักษรต่อหน้า หน้าที่สกัดไม่ออก และอัตราไทยเทียบอังกฤษของบริษัทเดียวกัน

## สอง — ชุดคำถาม

เติม `sessions/01-test-set/questions.tsv` 30 แถว ตามสเปกใน `questions.schema.md`
25 ข้อตอบได้ 5 ข้อคอร์ปัสไม่มีคำตอบ ต้องมีอย่างน้อยหนึ่งข้อที่ถามไทยแต่เอกสารอังกฤษ

```
python3 tools/validate.py        # โครงถูกไหม
python3 tools/verify_gold.py     # คำตอบโผล่ในหน้าที่อ้างจริงไหม
```

`verify_gold.py` คือตัวที่จับผิดเลขหน้า เลขบนกระดาษกับเลขที่ pdftotext นับไม่ใช่ตัวเดียวกัน

## สาม — รัน

```
python3 tools/run.py bot.v1_random
```

ตรวจ → ให้คะแนน → เขียน `runs/v1_random.json` → สร้าง `TABLE.md` ใหม่
ชุดคำถามไม่ผ่าน มันจะหยุดและไม่ให้คะแนน ตั้งใจให้เป็นแบบนั้น

## สี่ — นั่งอ่านของที่พัง

```
python3 tools/view.py runs/v1_random.json > view.html && open view.html
```

ทีละข้อ หน้าที่ควรเจอข้างซ้าย หน้าที่ระบบคืนมาข้างขวา มีช่องให้จด
อ่านข้อที่ MISS ให้หมดก่อน จดด้วยคำของตัวเอง ยังไม่ต้องจัดกลุ่ม จัดทีหลังตอนอ่านจบแล้วค่อยนับ

ขั้นนี้สำคัญกว่าตัวเลข ตัวเลขบอกว่าแย่แค่ไหน ของที่พังบอกว่าจะแก้อะไรต่อ

## ห้า — push

```
git add corpus/pages corpus/manifest.json corpus/sources.tsv \
        sessions/01-test-set/questions.tsv runs TABLE.md
git commit -m "EP 01: corpus + test set + baseline run"
git push
```

`corpus/raw/` ไม่เข้า repo (gitignore) — ตัว PDF ไม่ต้องแจก ใครโหลดไฟล์เดิมจาก `source_url`
มาแล้วได้ข้อความต่อหน้าเหมือนกันทุกตัวอักษร เทียบ sha256 ใน `manifest.json` ได้

**push แล้วตัวเลขอ่านได้จากข้างนอก** ทุก run artifact อยู่ใน `runs/` เป็น JSON
ตารางสร้างจากมันโดยตรง ไม่ต้องก๊อปเลขไปวางที่ไหน
