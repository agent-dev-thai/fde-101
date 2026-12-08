# อ่านตามได้ — FDE 101

ของฟรีทั้งหมดในหน้านี้ เปิดอ่านได้เลย ไม่ต้องสมัคร ไม่ต้องจ่าย

คอร์สต้นทางอ้างหนังสือ *Evals for AI Engineers* ซึ่งเป็นของจ่ายเงิน หน้านี้คือเส้นทางฟรีที่
เดินขนานกันได้ ทุกลิงก์เช็กแล้วว่าเปิดได้จริงตอนเขียน ไม่ได้ใส่จากความจำ

รายการจะเพิ่มตามสัปดาห์ที่รันจริง ช่องที่ยังว่างคือยังไม่ถึงเซสชันนั้น ไม่ใช่ลืม

---

## EP 01 — ชุดคำถามมาก่อนโค้ด

อ่านสามชิ้นนี้ก็พอ ทั้งหมดคือข้อโต้แย้งเดียวกัน วัดก่อนสร้าง

- [Your AI Product Needs Evals](https://hamel.dev/blog/posts/evals/) — Hamel Husain
  ทำไมไม้บรรทัดต้องมาก่อนของที่จะวัด คนเขียนคือผู้ร่วมแต่งหนังสือที่คอร์สอ้าง เวอร์ชันฟรี
- [A Field Guide to Rapidly Improving AI Products](https://hamel.dev/blog/posts/field-guide/) — Hamel Husain, Shreya Shankar
  error analysis อ่าน output ที่พัง จดว่าพังแบบไหน จัดกลุ่ม แล้วนับ กลุ่มที่ได้คือสิ่งที่ควรวัด
- [Demystifying evals for AI agents](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents) — Anthropic

**แบบฝึกหัดที่ทำตามได้เลย วันนี้** เลือก PDF หนึ่งเล่มที่คุณต้องอ่านอยู่แล้ว เขียนคำถาม 10 ข้อ
จดเลขหน้าที่ตอบได้ของแต่ละข้อ แล้วเอาไปถาม AI ตัวที่ใช้อยู่ นับว่าตอบถูกกี่ข้อ
นั่นคือเบสไลน์ของคุณ ยังไม่ต้องเขียนโค้ดสักบรรทัด

---

## EP 03 — chunk กับโทเคนภาษาไทย

- [minbpe](https://github.com/karpathy/minbpe) — Andrej Karpathy, MIT
  BPE tokenizer แบบอ่านจบได้ โค้ดไม่เยอะ เอาไว้เขียนของตัวเองแล้วเทียบ
- [Let's build the GPT Tokenizer](https://www.youtube.com/watch?v=zduSFxRajkE) — Andrej Karpathy
  เลกเชอร์คู่กับ minbpe
- [Tiktokenizer](https://tiktokenizer.vercel.app/) — วางข้อความไทยลงไป เห็นจำนวนโทเคนทันที
  เอาประโยคเดียวกันฉบับไทยกับอังกฤษไปวาง แล้วดูตัวเลขสองตัวนั้น

---

## EP 04–08 — retrieval ที่วัดได้

- [Introducing Contextual Retrieval](https://www.anthropic.com/engineering/contextual-retrieval) — Anthropic
  พร้อม [cookbook](https://platform.claude.com/cookbook/capabilities-contextual-embeddings-guide) ที่รันได้
- [PyThaiNLP](https://github.com/PyThaiNLP/pythainlp) — ตัดคำไทย ใช้ใน EP 05 ตอนผสม keyword search
- [iapp_wiki_qa_squad](https://huggingface.co/datasets/iapp/iapp_wiki_qa_squad) — ชุด QA ไทยพร้อมช่วงคำตอบ
  ถ้ายังไม่มีคอร์ปัสของตัวเอง ใช้ตัวนี้ฝึกรูปแบบ คำถาม + ที่มาของคำตอบ ได้เลย

---

## EP 09–10 — label งานตัวเอง แล้วทำ judge

- [Using LLM-as-a-Judge For Evaluation](https://hamel.dev/blog/posts/llm-judge/) — Hamel Husain
- [Evaluating the Effectiveness of LLM-Evaluators](https://eugeneyan.com/writing/llm-evaluators/) — Eugene Yan
  judge ที่ไม่เทียบกับ label ของคนก่อน คือตัวเลขที่เชื่อไม่ได้
- [Evalite](https://github.com/mattpocock/evalite) — eval runner บน Vitest, MIT, ยัง beta

---

## EP 11 — ค่าใช้จ่าย

- [Prompt caching](https://docs.claude.com/en/docs/build-with-claude/prompt-caching) — Anthropic docs

---

## ของจ่ายเงิน ไม่จำเป็นต้องมี

- [Evals for AI Engineers](https://www.oreilly.com/library/view/evals-for-ai/9798341660717/) — Shreya Shankar, Hamel Husain (O'Reilly, ตุลาคม 2026)
  คอร์สอ้างบทที่ 3 error analysis, บทที่ 5 automated evaluators, บทที่ 7 RAG
  สามหัวข้อนี้มีเวอร์ชันฟรีจากคนเขียนคนเดียวกันอยู่ด้านบนแล้ว

---

## คอร์ปัสที่ใช้ในซีรีส์นี้

56-1 One Report ของบริษัทใน SET สามเจ้า ฉบับไทยและอังกฤษ จับคู่กัน 6 ไฟล์

ไฟล์พวกนี้เปิดสาธารณะ ใครก็โหลดได้ `corpus/manifest.json` เก็บแหล่งที่มาและ sha256 ของทุกไฟล์
โหลดไฟล์เดียวกันมาแล้วจะได้ข้อความต่อหน้าเหมือนกันทุกตัวอักษร ตัวเลขที่ออกมาเทียบกันได้

ตัว PDF ไม่ได้อยู่ใน repo นี้ อยู่แค่ข้อความที่สกัดแล้วใน `corpus/pages/`
