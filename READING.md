# อ่านตามได้ — FDE 101

ของฟรีทั้งหมดในหน้านี้ เปิดอ่านได้เลย ไม่ต้องสมัคร ไม่ต้องจ่าย
(ยกเว้นคอร์สของ Anthropic Academy ที่ให้ sign in ถ้าจะเก็บความคืบหน้า)

คอร์สต้นทางอ้างหนังสือ *Evals for AI Engineers* ซึ่งเป็นของจ่ายเงิน หน้านี้คือเส้นทางฟรีที่
เดินขนานกันได้ ทุกลิงก์เช็กแล้วว่าเปิดได้จริงตอนเขียน ไม่ได้ใส่จากความจำ

รายการจะเพิ่มตามสัปดาห์ที่รันจริง ช่องที่ยังว่างคือยังไม่ถึงเซสชันนั้น ไม่ใช่ลืม

---

## EP 01 — โทเคนภาษาไทย

- [minbpe](https://github.com/karpathy/minbpe) — Andrej Karpathy, MIT
  BPE tokenizer แบบอ่านจบได้ โค้ดไม่เยอะ เอาไว้เขียนของตัวเองแล้วเทียบ
- [Let's build the GPT Tokenizer](https://www.youtube.com/watch?v=zduSFxRajkE) — Andrej Karpathy
  เลกเชอร์คู่กับ minbpe
- [Tiktokenizer](https://tiktokenizer.vercel.app/) — วางข้อความไทยลงไป เห็นจำนวนโทเคนทันที
  เอาประโยคเดียวกันฉบับไทยกับอังกฤษไปวาง แล้วดูตัวเลขสองตัวนั้น

---

## EP 02 — ข้อความไทยจาก PDF, ไม้บรรทัด และบอทตัวแรก

เรื่องดึงข้อความ ไม่มีคอร์สรองรับ อ่านสองเรื่อง PDF เก็บข้อความยังไง กับ ให้โมเดลอ่านหน้าเป็นรูปยังไง

- [Unicode in PDF Documents](https://unicodefyi.com/guide/unicode-in-pdf/) — UnicodeFYI
  ทำไมก๊อปข้อความจาก PDF แล้วได้ขยะ PDF เก็บเลขรูปตัวอักษร ส่วนตาราง ToUnicode ที่แปลงกลับเป็นตัวอักษร ไฟล์จะมีหรือไม่มีก็ได้
- [PDF support](https://platform.claude.com/docs/en/build-with-claude/pdf-support) — Anthropic docs
  หัวข้อ How PDF support works: Claude ได้ทุกหน้าเป็นรูป พร้อมข้อความที่ดึงออกมาได้
- [Vision](https://platform.claude.com/docs/en/build-with-claude/vision) — Anthropic docs
  ส่งรูปหน้าเอกสารให้ Claude อ่าน ขนาดรูป และโทเคนที่ใช้ต่อรูป
- [Typhoon OCR](https://arxiv.org/abs/2601.14722) — SCB 10X
  เปเปอร์ของโมเดล OCR ไทยแบบเปิด ตัวที่รันในตอนนี้คือ [typhoon-ocr1.5-3b บน Ollama](https://ollama.com/scb10x/typhoon-ocr1.5-3b) และลองรุ่นใหม่ [typhoon-ocr2-2b บน Ollama](https://ollama.com/SuraponOCR/typhoon-ocr2-2b) ผ่านแพ็กเกจ [typhoon-ocr2](https://pypi.org/project/typhoon-ocr2/) (ผลอยู่ใน TABLE.md ยังไม่ได้เช็คทีละจุด)
- [Tesseract: Improving the quality of the output](https://tesseract-ocr.github.io/tessdoc/ImproveQuality.html)
  ความละเอียดรูป การเตรียมรูป การแบ่งหน้า ของที่ควรลองก่อนสรุปว่า OCR อ่านไม่ออก
- [Paxa OCR](https://paxalabs.com/docs/api/ocr) — Paxa Labs
  เอกสาร API ของตัว OCR ที่เทียบในตอนนี้ คิดเป็นเครดิตต่อหน้า
- [Akson OCR](https://aksonocr.com/docs)
  เอกสาร API ของบริการ OCR ไทยแบบจ่ายต่อหน้าอีกเจ้า (AksonOCR 2.0) ขนาดไฟล์ที่รับ ราคาต่อหน้า และเพดานคำขอต่อนาที
- [pythainlp.util](https://pythainlp.org/docs/5.0/api/util.html) — PyThaiNLP
  `normalize` ยุบสระกับวรรณยุกต์ที่ซ้ำ และเรียงลำดับสระกับวรรณยุกต์ใหม่ แก้ตัวที่หายไปแล้วไม่ได้

เรื่องไม้บรรทัด (eval) ทั้งหมดคือข้อโต้แย้งเดียวกัน วัดก่อนสร้าง

- [Introduction to evals](https://academy.claude.com/courses/introduction-to-evals) — Anthropic Academy
  คอร์สสั้น มีบท Build a minimum viable eval ให้สร้าง eval ที่เล็กที่สุดที่ใช้ได้ก่อน
- [Demystifying evals for AI agents](https://www.anthropic.com/research/demystifying-evals-for-ai-agents) — Anthropic
  eval คือเทสต์ของระบบ AI และเริ่มได้จากงานง่ายๆ 20-50 ข้อที่มาจากความพังที่เจอจริง
- [Your AI Product Needs Evals](https://hamel.dev/blog/posts/evals/) — Hamel Husain
  ทำไมไม้บรรทัดต้องมาก่อนของที่จะวัด คนเขียนคือผู้ร่วมแต่งหนังสือที่คอร์สอ้าง เวอร์ชันฟรี
- [A Field Guide to Rapidly Improving AI Products](https://hamel.dev/blog/posts/field-guide/) — Hamel Husain, Shreya Shankar
  error analysis อ่าน output ที่พัง จดว่าพังแบบไหน จัดกลุ่ม แล้วนับ กลุ่มที่ได้คือสิ่งที่ควรวัด
- [Evaluation Measures in Information Retrieval](https://www.pinecone.io/learn/offline-evaluation) — Pinecone
  หัวข้อ Recall@K คะแนนที่ใช้ในตอนนี้ พร้อมตัวอย่างนับมือ

เรื่องบอทตัวแรก (chunk กับ embedding)

- [Building with the Claude API](https://academy.claude.com/courses/building-with-the-claude-api) — Anthropic Academy
  หัวข้อ RAG and Agentic Search: Text chunking strategies กับ Text embeddings
- [Embeddings](https://platform.claude.com/docs/en/build-with-claude/embeddings) — Anthropic docs
  Anthropic ไม่มีโมเดล embedding ของตัวเอง ต้องเลือกจากเจ้าอื่นหรือรันเอง
- โมเดลสองตัวที่รันในตอนนี้ [paraphrase-multilingual-MiniLM-L12-v2](https://huggingface.co/sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2) (อ่านได้ 128 โทเคน)
  กับ [BAAI/bge-m3](https://huggingface.co/BAAI/bge-m3) (อ่านได้ถึง 8,192 โทเคน) ตัวเลขนี้อยู่ในหน้าโมเดล ควรเปิดดูก่อนตัด chunk

**แบบฝึกหัดที่ทำตามได้เลย วันนี้** เลือก PDF หนึ่งเล่มที่คุณต้องอ่านอยู่แล้ว เขียนคำถาม 10 ข้อ
จดเลขหน้าที่ตอบได้ของแต่ละข้อ แล้วเอาไปถาม AI ตัวที่ใช้อยู่ นับว่าตอบถูกกี่ข้อ
นั่นคือเบสไลน์ของคุณ ยังไม่ต้องเขียนโค้ดสักบรรทัด

---

## ตอนถัดไป — retrieval ที่วัดได้

- [Introducing Contextual Retrieval](https://www.anthropic.com/engineering/contextual-retrieval) — Anthropic
  พร้อม [cookbook](https://platform.claude.com/cookbook/capabilities-contextual-embeddings-guide) ที่รันได้
- [PyThaiNLP](https://github.com/PyThaiNLP/pythainlp) — ตัดคำไทย ใช้ตอนผสม keyword search
- [iapp_wiki_qa_squad](https://huggingface.co/datasets/iapp/iapp_wiki_qa_squad) — ชุด QA ไทยพร้อมช่วงคำตอบ
  ถ้ายังไม่มีคอร์ปัสของตัวเอง ใช้ตัวนี้ฝึกรูปแบบ คำถาม + ที่มาของคำตอบ ได้เลย

---

## ตอนถัดไป — label งานตัวเอง แล้วทำ judge

- [Using LLM-as-a-Judge For Evaluation](https://hamel.dev/blog/posts/llm-judge/) — Hamel Husain
- [Evaluating the Effectiveness of LLM-Evaluators](https://eugeneyan.com/writing/llm-evaluators/) — Eugene Yan
  judge ที่ไม่เทียบกับ label ของคนก่อน คือตัวเลขที่เชื่อไม่ได้
- [Evalite](https://github.com/mattpocock/evalite) — eval runner บน Vitest, MIT, ยัง beta

---

## ตอนถัดไป — ค่าใช้จ่าย

- [Prompt caching](https://docs.claude.com/en/docs/build-with-claude/prompt-caching) — Anthropic docs

---

## ของจ่ายเงิน ไม่จำเป็นต้องมี

- [Evals for AI Engineers](https://www.oreilly.com/library/view/evals-for-ai/9798341660717/) — Shreya Shankar, Hamel Husain (O'Reilly, ตุลาคม 2026)
  คอร์สอ้างบทที่ 3 error analysis, บทที่ 5 automated evaluators, บทที่ 7 RAG
  สามหัวข้อนี้มีเวอร์ชันฟรีจากคนเขียนคนเดียวกันอยู่ด้านบนแล้ว

---

## คอร์ปัสที่ใช้ในซีรีส์นี้

คอร์ปัสแรก (ตัวที่บอทอ่าน): 56-1 One Report ปี 2568 ของ BDMS กับ ปตท. ฉบับไทยและอังกฤษ จับคู่กัน 4 ไฟล์ 862 หน้า

ไฟล์พวกนี้เปิดสาธารณะ ใครก็โหลดได้ `corpus/manifest.json` เก็บแหล่งที่มาและ sha256 ของทุกไฟล์
โหลดไฟล์เดียวกันมาแล้วจะได้ข้อความต่อหน้าเหมือนกันทุกตัวอักษร ตัวเลขที่ออกมาเทียบกันได้

ตัว PDF ไม่ได้อยู่ใน repo นี้ อยู่แค่ข้อความที่สกัดแล้วใน `corpus/pages/`

คอร์ปัสที่สอง (ใช้วัดใน EP 02): รายงานปี 2568 ของบริษัทใน SET50 จากเว็บตลาดหลักทรัพย์ ฉบับไทย 49 เล่ม อังกฤษ 47 เล่ม
`corpus-v2/manifest.json` เก็บแหล่งที่มาและ sha256 ตัว PDF กับข้อความทั้งเล่มไม่ได้อยู่ใน repo (มีแค่ข้อความที่ตัวอ่านเขียนของ 91 หน้าใน `corpus-v2/ocr-bench2/` กับ 48 หน้าของรอบแรกใน `corpus-v2/ocr-bench/`)
โหลดและสกัดใหม่ได้ด้วย `python3 tools/fetch.py corpus-v2`
