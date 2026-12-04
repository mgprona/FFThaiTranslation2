# Phase 4 — Translation Pipeline Implementation Plan

> **For agentic workers:** รันตามลำดับ milestone T-M1 → T-M5; ทุก batch commit หลัง gate เขียว
> **อ้างอิง:** `doc/TRANSLATION_SYSTEM.md` (APPROVED), `doc/QA_GATES.md` (G3), `doc/BEHAVIOR_SPEC.md` B-84..B-104

**Goal:** คำแปลไทยครบ 100% ของ I2 universe (จาก binary) + non-I2 dict ผ่าน protocol แปล/รีวิว + diff-vs-mod1 หลังล็อก

**Architecture:** `extract_terms.py` (binary → `dump/i2_terms.json`) → `term_categories.json` (data map) → `plan_batches.py` (batch ~200 คงบริบท) → translator/reviewer/adjudicator agents → `check_translations.py` + `glossary_check.py` (blockers=0) → `build_translations.py` → embed; `progress.py` นิยาม coverage เดียว

**Tech Stack:** Python 3.14 (`python -X utf8`), ไม่มี dependency ใหม่; C# runtime เดิม

**Spec:** `doc/TRANSLATION_SYSTEM.md`

## Global Constraints

- **Blind translation:** ห้ามเห็น TH ของ mod #1 เป็น input — ใช้ได้เฉพาะ `diff_vs_mod1.py` *หลัง* batch อนุมัติแล้ว และเป็น signal ไม่ใช่คำตอบ
- Glossary เป็น truth: ทุกคำหลักต้องอยู่ใน `_glossary.json`; แก้ภายหลังต้อง bump `version` + re-check batch ที่กระทบ
- ทุก entry `{en, th}` คู่กัน; `th` ว่าง = ยังไม่แปล; ห้าม `th == en` ยกเว้น proper noun ที่ล็อกใน glossary
- Checker บังคับ: whitespace mirror, placeholder `{0}` subset, tag balance, ห้าม PUA ใน `th`, ห้ามคำใน `fixes.bad` (auto:true เท่านั้นที่รันอัตโนมัติ)
- Batch ~200 คำ; reviewer 100%, human spot-check 10%; รอบแก้ไม่เกิน 2 ต่อ agent → blocker ค้าง = escalate
- `translations_by_key.json` เป็น build artifact — ห้ามแก้มือ; ตัวเลข coverage ในเอกสารมาจาก `progress.py` เท่านั้น
- Commit conventional; gate แดง = หยุด

---

### T-M1: Glossary v1 (gate มนุษย์)

**Files:**
- Create: `tools/extract_terms.py`
- Create: `tools/term_categories.json`
- Create: `translations/_glossary.json` (draft → lock หลังผู้ใช้อนุมัติ)

- [x] `extract_terms.py`: parse `resources.assets` (anchor `ACH001_DESC`, TermData sequential) → `dump/i2_terms.json` `{key: {en, type}}`; validate: จำนวนเทียบ runtime log (5988), anchor sanity, sample non-ASCII check; skip prefixes `VillagerNames|SettlementNames|MilitaryCompanyNames`
- [x] `term_categories.json`: regex → filename ตาม key ชุดจริง (ACH, Buildings, Jobs, Items, UI*, Tutorial*, …)
- [x] วิเคราะห์ corpus: คำเดี่ยวเกิดซ้ำสูง (Town Center, Shelter, Villager, …) + proper nouns → ร่าง glossary vocabulary 60-80 คำ + style S-01..S-08 + fixes (ถ้ามี)
- [x] **หยุด: ผู้ใช้อนุมัติ glossary** → commit `translations/_glossary.json` (version 1)
- [x] Commit: `feat: phase-4 term extractor + categories + glossary v1 (locked)`

### T-M2: Batch pilot (2-3 batches)

- [x] `tools/plan_batches.py`: batch ~200, จัดกลุ่มตามหมวด (คำหน้าจอเดียวกันอยู่ด้วยกัน) → `dump/translate/batch_XX_{en,th}.json` + manifest
- [x] Translator → Reviewer → Adjudicator (คนละ session) ต่อ batch
- [x] `glossary_check.py`: adherence + `fixes` (auto เท่านั้นที่แก้; อื่น flag) → flags triage ครบ
- [x] `check_translations.py` ตรวจ schema หมวดจริง + PUA/mechanical (ใช้ตัวเดิมได้ — ครอบคลุมแล้ว)
- [ ] มนุษย์ spot-check 10% + อนุมัติ → commit batch (+ `_changelog.md` generated)
- [x] วัดคุณภาพ protocol → ปรับก่อนลุย (บันทึกใน plan/result)

**ผล T-M2 (2026-09-19):** pilot 3 batch — 22 StartScreen (166), 20 Resources (200), 01 ACH (200) = 566 entries
- Reviewer (คนละ session, blind): **0 blockers**, 2 MAJOR + 15 MINOR — adjudicator แก้ครบ + import; G3 blockers=0 (573 entries รวม fixture 7)
- Glossary v2/v3 (additions only): +43 คำ จาก NOTE ของ reviewer (Forager, Relic, Temple, Vengeful, wildlife scale ฯลฯ)
- Coverage: 566/5,346 = **10.6%** (universe = binary 5,346; name-list 642 ข้ามตาม B-80)
- บทเรียน protocol: subagent translator รอบแรกอาจไม่เขียนไฟล์ (เจอ 2/3) → ต้อง verify ไฟล์ output ทุกครั้งก่อนไป reviewer

### T-M3: Coverage 25% → 50% → 75%

- [x] ลุย batch ต่อเนื่องเป็นชุด; ทุกขั้น coverage: `python -X utf8 tools/progress.py` → blockers=0 + review ครบ + commit
- [x] `progress.py`: coverage ต่อหมวด/รวม (นิยามเดียว = จำนวน key ที่ `th` ไม่ว่าง / key ทั้งหมดใน universe)

**ผล T-M3 (2026-09-19):** ครบ **100%** ของ I2 universe — 5,345/5,346 keys (1 key EN ว่าง = ข้ามโดยเจตนา)
- Waves: pilot 3 batch → W1 (ACH/Blurbs) → W2 (Buildings) → W3 (Controls/Credits/Items/Misc) → W4 (Misc/Resources/TechTree/Tutorials) → W5 (Other) → W6A/6B (UI 1,222) → W7 (Villagers 475)
- 34/34 batches imported; `translations_by_key.json` = 5,345 keys
- Gates: G1 ✅ 0 warnings; G2 ✅ 100% parity on 5,361 strings; G3 ✅ blockers=0
- Glossary v1→v8 (326 vocab + 11 proper); fixture dev ถูกลบแล้ว
- ทุก batch: translator (blind) → reviewer (คนละ session) → adjudicator → mechanical checks; 0 blocker ตลอด — MAJOR รวม ~14 จุด แก้ก่อน lock ทุกครั้ง

### T-M4: Coverage 100% + diff-vs-mod1

- [x] `diff_vs_mod1.py`: เทียบ key ต่อ key กับ translations.json ของ mod #1 (อ่านได้อย่างเดียว) → report เฉพาะจุดต่างมีความหมาย
- [x] triage report กับผู้ใช้ (ไม่แก้ตาม report โดยไม่ตรวจ)

**ผล T-M4 (2026-09-20):** `tools/diff_vs_mod1.py` + `doc/history/2026-09-20-diff-vs-mod1.md` — triage แล้ว; พบ violation การใช้ mod#1 เป็น input ในงาน non-I2 → แก้ด้วย blind re-translation (commit `693fbc7`)

### T-M5: Final QA + freeze

- [x] non-I2 dict ครบ (`_non_i2.json` จาก `[EN?]` dump + ตรวจ key ซ้ำ/ชน glossary)
- [x] G1/G2/G3 + G5 เต็มรูปแบบ (รวม non-I2 ในเกม) → freeze v1 + tag ภายใน (ยังไม่ release — Phase 6)

**ผล T-M5 (2026-09-20):** non-I2 = 704 canonical (blind re-translation 193 คำ, ไม่พึ่ง mod#1); G1 ✅ 0 warnings; G2 ✅ 100% parity 6,065 strings; G3 ✅ blockers=0 (5,345)
- G5: crash incident (TMP setter recursion จาก self-mapped key) → fix commit `589f121`; smoke ซ้ำผ่าน — เมนู/Settings→ภาษา/ในเกม (ผู้ใช้ทดสอบเอง) — หลักฐาน `dump/gates/20260920-131633-phase4-g5-fixed/` + `doc/history/2026-09-20-phase4-g5-smoke.md`
- DLL ที่ freeze: `39BCE473E5813331553D27F490F38423C03833074DE1239EEAED0C22E15F854A`

## Acceptance (จบ Phase 4)

- I2 universe: blockers=0, coverage 100% (นิยามจาก `progress.py`)
- non-I2 dict ผ่าน checker (ห้ามซ้ำ/ชน glossary)
- diff-vs-mod1 รายงานแล้ว triage ครบ
- G5 ผ่านในเกม (เมนู, ตั้งค่า, หน้าจอสุ่ม) — ไม่มีอังกฤษหลุดในจุดที่แปลแล้ว
