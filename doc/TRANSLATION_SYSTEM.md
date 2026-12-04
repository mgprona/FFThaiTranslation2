# TRANSLATION_SYSTEM — FFThaiTranslation2

**สถานะ:** APPROVED (2026-09-19)
**หลักการ:** glossary-first → แปลใหม่แบบ blind → multi-agent review → QA gate ทุก batch → diff กับ mod #1 เป็นสัญญาณตรวจหลังล็อก (ห้ามใช้เป็น input)

---

## 1. Data model (source of truth)

```text
translations/
├── _glossary.json        # คำศัพท์มาตรฐาน + style rules + proper nouns + fix rules (มีเวอร์ชัน)
├── _non_i2.json          # EN text → TH สำหรับข้อความ non-I2 (schema ใหม่ กัน duplicate — G-05)
├── ACH.json              # entry: { "<Key>": { "en": "...", "th": "..." } }
├── Buildings.json
└── ...                   # หมวดตาม key prefix; ชื่อไฟล์/การจัดหมวดมาจาก tools/term_categories.json
```

- ทุก entry เก็บ `en` คู่ `th` เสมอ; `th` ว่าง = ยังไม่แปล (gate ห้าม commit ตอนปลายทาง)
- **ไม่มี** `th_outdated` ในไฟล์ — สถานะงานอยู่ที่ manifest ที่ generate (`_progress.md`) ไม่ให้คนแก้มือ
- `_non_i2.json`: `{ "EN exact text": "TH" }` — บังคับ key ห้ามซ้ำ/ห้ามชน glossary (ตัว checker เป็น blocker)
- Generated: `translations_by_key.json` (build artifact — ห้ามแก้มือ)

## 2. Glossary (ล็อกก่อนเริ่มแปล)

`_glossary.json` v2 schema:

```json
{
  "version": 1,
  "vocabulary": [{"en": "Town Center", "th": "ที่ทำการเมือง", "note": "..."}],
  "proper_nouns": [{"en": "Farthest Frontier", "th": "Farthest Frontier", "note": "คงชื่อเกม"}],
  "style": [
    {"id": "S-01", "rule": "ไม่ใช้คำลงท้าย/ห้ามสแลง", "enforce": "reviewer"},
    {"id": "S-02", "rule": "รักษา whitespace หัว-ท้ายตาม EN เป๊ะ", "enforce": "checker"}
  ],
  "fixes": [{"bad": "...", "good": "...", "auto": true, "note": "..."}]
}
```

- สร้างจากศูนย์: รวบรวมศัพท์ genre city-builder จาก EN → ร่างคำไทย → **คุณ review/อนุมัติคำหลัก** (โดยเฉพาะชื่อระบบเกม: เมือง/ที่ทำการเมือง/สถานีการค้า ฯลฯ)
- ล็อกเวอร์ชันก่อนแปล batch แรก; แก้ glossary ภายหลังได้ แต่ต้องมี `version` bump + re-check ทุก batch ที่ได้รับผล
- `fixes` ที่ `auto:true` เท่านั้นที่รันอัตโนมัติ; กฎที่มี substring อันตราย (เช่นคำที่ไปโดนคำประสม) ต้อง `auto:false` + flag ให้ reviewer (บทเรียน mod #1: `ถิ่นฐาน→เมือง` ทำ `ผู้ตั้งถิ่นฐาน` พัง)
- Proper nouns: คง EN / ทับศัพท์ / แปล — ตัดสินเป็นรายคำใน glossary ห้ามตัดสินหน้างาน

## 3. Term extraction & categorization

- `tools/extract_terms.py` (เขียนใหม่): แงะ EN จาก `resources.assets` (anchor `ACH001_DESC`, ช่วง offset ที่ยืนยันได้) → `dump/i2_terms.json` = `{key: {en, type}}`
- `tools/term_categories.json`: กฎ map key → หมวด ( regex → filename ) เป็น **data ไม่ใช่โค้ด** — แก้หมวดไม่ต้องแก้โปรแกรม (บทเรียน mod #1: regex ladder ในโค้ด + ชื่อไฟล์เพี้ยน `UIWIdget`, `WIndow` จาก case-insensitive merge)
- `tools/plan_batches.py`: แบ่ง batch ~200 คำ โดยคงบริบท (คำในหมวด/หน้าจอเดียวกันอยู่ด้วยกัน) → `dump/translate/batch_XX.json` + manifest
- Runtime-only keys (ไม่มีใน binary): ingest จาก missing-terms dump ของ v2 → เข้า batch ปกติ (**นิยาม coverage เดียว** — G-04)

## 4. Multi-agent translation protocol

```
ต่อ batch:
1) Translator agent (AI) — เห็น: EN, glossary, style, บริบทเพื่อนบ้านในหมวด — "ห้ามเห็น TH ของ mod #1"
2) Reviewer agent (AI, คนละ session) — ตรวจ: ความหมาย, glossary adherence, placeholder {0}, tag <b>, whitespace mirror, ความยาว
   → รายงาน findings เป็นระดับ: blocker / major / minor / note
3) Adjudicator (AI) — แก้ตาม findings + glossary + ออก changelog ของ batch
4) คุณ (มนุษย์) — review รายงานสรุป + spot-check ตัวอย่างที่สุ่ม; อนุมัติ batch
5) Commit batch + อัปเดต manifest
```

- รอบแก้สูงสุด 2 รอบ/agent; ถ้ายังมี blocker → escalate ให้คุณตัดสิน
- Reviewer ต้องเป็นคนละ session/บริบทจาก translator (independence)
- ทุก batch มี acceptance: `check_translations.py` blockers = 0 + glossary flags triage แล้ว
- **Post-hoc diff (หลังอนุมัติ batch):** `tools/diff_vs_mod1.py` เทียบ TH ใหม่กับ TH ของ mod #1 → รายงานเฉพาะจุดที่ "ต่างอย่างมีความหมาย" (ความหมายผิด, คำหลุด, คำศัพท์ไม่ตรง glossary) ให้คุณดูเป็นรอบ — เป็น signal ไม่ใช่คำตอบ และห้ามนำไปใช้ก่อนล็อก batch

## 5. Style & formatting rules (บังคับใช้โดย checker/reviewer)

1. Whitespace หัว-ท้าย mirror EN เป๊ะ (blocker)
2. Placeholder `{0}` ต้องเป็น subset ของ EN (blocker; ยกเว้นที่บันทึกไว้ใน glossary เท่านั้น)
3. Rich text tag ต้อง balance (`<b>..</b>`) (blocker)
4. ห้าม `th` ว่าง (blocker) / ห้าม `th == en` โดยไม่มีเหตุผล (info → triage)
5. ห้ามข้อความสั้นผิดปกติเมื่อ EN ยาว (info → triage)
6. ห้ามสลับลำดับคำจนความหมายเพี้ยน / ห้ามใช้คำที่ glossary ห้าม
7. ข้อมูลคำแปลห้ามมี PUA (shaping เป็นหน้าที่ runtime shaper)
8. ตัวเลข/หน่วย/ชื่อในเกมคงเดิมตาม style guide

## 6. Toolchain ของระบบแปล (เขียนใหม่ทั้งหมด)

| Tool | หน้าที่ | Gate |
|---|---|---|
| `extract_terms.py` | แงะ EN จาก binary | feed pipeline |
| `plan_batches.py` | แบ่ง batch + คงบริบท | — |
| `check_translations.py` | blockers/infos ตาม §5 | blockers = 0 |
| `glossary_check.py` | ตรวจ adherence + flag `fixes` (read-only) | flags triage แล้ว |
| `ingest_non_i2.py` | ตรวจ/merge `_non_i2.json` | `--check` ผ่าน |
| `diff_vs_mod1.py` | เทียบกับ mod #1 หลังล็อก | รายงานเท่านั้น |
| `build_translations.py` | รวม by-key → `translations_by_key.json` | build (ฝังใน csproj target) |
| `import_batch.py` / `plan_batches.py` | JSON ↔ ไฟล์งาน agent (`--delta` สำหรับแพตช์) | — |

## 7. Milestones (T-M1..T-M5 COMPLETED — อ้างอิงประวัติ)

1. **T-M1 Glossary v1 ล็อก** (อนุมัติแล้ว; ปัจจุบัน v10)
2. **T-M2 Batch pilot** (เสร็จแล้ว)
3. **T-M3 Coverage 25% → 50% → 75%** (เสร็จแล้ว)
4. **T-M4 Coverage 100%** + diff-vs-mod1 รอบแรก → triage (เสร็จแล้ว)
5. **T-M5 Final QA** (gates ทั้งหมด + non-I2 dict) → freeze คำแปล (จำนวนปัจจุบัน: ดู `README.md`)

## 8. Decisions (ล็อกแล้ว 2026-09-19)

1. **น้ำเสียง/สรรพนาม: เป็นกลาง** — ไม่ใช้สรรพนามบุรุษ เน้นความชัดเจนแบบคู่มือเกม
2. **Proper nouns: คง EN** (ชื่อเกม/บริษัท) + คำเฉพาะในเกมตัดสินรายคำใน glossary ห้ามตัดสินหน้างาน
3. **ตัวเลข/หน่วย: คงรูป EN** (เช่น `10%`, `1.5x`, `+5`)
4. **Batch ~200 คำ; คุณ spot-check 10% ต่อ batch** — reviewer AI ต้องตรวจ 100% ทุก batch
5. **เนื้อหาใหม่ (DLC/แพตช์) ใช้ protocol เดิม** (batch + review + gate) โดยไม่ต้องขออนุมัติขั้นตอนใหม่
