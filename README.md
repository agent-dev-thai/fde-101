# FDE 101 — RAG ที่วัดผลได้

**โปรเจกต์ที่รันต่อเนื่อง ไม่ใช่คอร์สที่จบแล้วปิด** ระบบ retrieval ภาษาไทยและอังกฤษ
สร้างจากศูนย์ ไม่ใช้ framework เพิ่มทีละอย่าง วัดทุกครั้ง

ซีซันหนึ่งคือ FDE 101 สี่สัปดาห์ โพสต์ลงเพจ Agent Dev Thailand ทุกวันจันทร์ พุธ ศุกร์
จบซีซันหนึ่งแล้วตารางไม่ปิด `CHANGELOG.md` ต่อแถวเดิม

## รันทั้งลูปด้วยคำสั่งเดียว

```
python tools/run.py bot.v2_vector
```

ตรวจชุดคำถาม → ให้คะแนน → เขียน `runs/*.json` → สร้าง `TABLE.md` ใหม่
เพิ่มเทคนิคใหม่ = ไฟล์ใหม่ใน `bot/` หนึ่งไฟล์ `lib/score.py` ไม่แก้

- `CHANGELOG.md` — เปลี่ยนอะไร เมื่อไหร่ คะแนนขยับเท่าไหร่
- `TABLE.md` — ผลทุกเวอร์ชัน สร้างจาก `runs/` ห้ามแก้มือ
- `READING.md` — ของฟรีที่อ่านตามได้ แยกตามตอน
- `SETUP.md` — รันบนเครื่องตัวเอง เริ่มที่ `python3 tools/doctor.py`

## สองทางให้ตามได้

- **starter** — อ่านโพสต์ ทำโจทย์ง่ายๆ สัปดาห์ละข้อ ไม่ต้องเขียนโค้ด
- **builder** — clone repo นี้ รันตามทีละ session

## ลำดับ

| # | หัวข้อ | สิ่งที่วัด |
|---|---|---|
| 01 | ชุดคำถาม 30 ข้อ ไทยและอังกฤษ | เขียนก่อนมีโค้ด retrieval สักบรรทัด |
| 02 | embeddings และความใกล้เคียง | สองประโยคที่ใกล้กันแต่ความหมายตรงข้าม |
| 03 | chunking | ยาวเท่ากันเป็นตัวอักษร ไม่เท่ากันเป็นโทเคน |
| 04 | baseline | vector อย่างเดียว pgvector คะแนนแรก |
| 05 | hybrid + ตัดคำไทย | คะแนนขยับเท่าไหร่ |
| 06 | reranker | คะแนนขยับเท่าไหร่ |
| 07 | contextual retrieval | คะแนนขยับ และ failure type สามอันดับแรก |
| 08 | ตารางผลรวม | แยกตามภาษา อะไรได้ผลจริง |
| 09 | 40 runs ของ agent ตัวเอง | ติดป้าย pass/fail จัดกลุ่ม |
| 10 | judge | จูนจนตรงกับที่เราติดป้าย 18 จาก 20 |
| 11 | ค่าใช้จ่าย | ระบบเดิม ครึ่งราคา คะแนนเท่าเดิม |

## อ่านเพิ่ม

- Anthropic, [Introducing Contextual Retrieval](https://www.anthropic.com/engineering/contextual-retrieval) และ [cookbook](https://platform.claude.com/cookbook/capabilities-contextual-embeddings-guide)
- Shankar และ Husain, [Evals for AI Engineers](https://www.oreilly.com/library/view/evals-for-ai/9798341660717/) (O'Reilly, ต.ค. 2026) — บทที่ 3 error analysis, บทที่ 7 ประเมิน RAG
- Anthropic, [Demystifying evals for AI agents](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents)
- Matt Pocock, [Evalite](https://github.com/mattpocock/evalite) — eval runner บน Vitest, TypeScript

## skill ที่ใช้

`.claude/skills/socratic-tutor/` เป็นของ Jane Street ใช้ภายใต้ MIT licence
ต้นทาง github.com/janestreet/agent_skills
