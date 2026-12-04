# Phase 4 — Progress Audit (Waves 1–3)

**วันที่:** 2026-09-19 · **ขอบเขต:** T-M1 (glossary) + T-M2 (pilot) + T-M3 waves 1–3 (batches 01–13)
**สถานะ:** หยุดรอตรวจ (ตามคำสั่งผู้ใช้) — ยังไม่ลุย batch 14+

## 1. ความคืบหน้า

| ตัวชี้วัด | ค่า |
|---|---|
| Coverage (universe = 5,346 binary terms) | **2,157 = 40.3%** |
| Batch ทั้งหมด / นำเข้าแล้ว | 34 / **15** (01–13 + pilot รวม) |
| หมวดที่แปลแล้ว | ACH, Blurbs, BuildingDescriptions, Buildings, Controls, Credits, Items, Misc, Resources (บางส่วน), StartScreen |
| ไฟล์ source of truth | `translations/*.json` 11 ไฟล์ (+ `_glossary.json`, `_non_i2.json`) |
| Generated | `translations_by_key.json` (2,157 keys) |
| Fixture เดิม | เหลือ 7 keys (ที่เหลือถูกแทนด้วยคำแปลจริง + key ทับซ้อนถูกถอดอัตโนมัติ) |

**Batch ที่เหลือ (19):** Other ×5 (1,000 คำ — catch-all), UI ×7 (1,222), Villagers ×3 (475), Resources ×1 (128), TechTree (180), Tutorials (120), Misc ×1 (72)

## 2. คุณภาพ (ทุก batch ผ่าน protocol เหมือนกัน)

Translator (blind, คนละ session จาก reviewer) → Reviewer (คนละ session, ตรวจ 100%) → Adjudicator (แก้ตาม findings + หลักฐาน) → mechanical checks (`import_batch.py`) → `check_translations.py` → import + commit

| Wave | batch | BLOCKER | MAJOR (แก้แล้ว) | MINOR (แก้แล้ว) | ตัวอย่าง finding สำคัญ |
|---|---|---|---|---|---|
| Pilot | 22, 20, 01 | 0 | 2 | ~15 | payee direction (Raiders tooltip), "มอด"→"ม็อด" |
| Human spot-check | 10% ของ pilot | — | — | 2 must-fix + 3 polish | restart sentence, wildlife quantifier |
| W1 | 02–05 | 0 | 2 | ~18 | pronoun slots ใน placeholders, `ของ{3}` ซ้ำ |
| W2 | 06–09 | 0 | 2 | ~17 | Barn=โรงวัว (ปิด defer), Fieldstone Fence ซ้ำสองคำ |
| W3 | 10–13 | 0 | 0 | ~14 | Hay=หญ้าแห้ง, template ป่วย/หาย, ตรึง→ยึดตำแหน่ง |

**ทุก wave: G3 blockers = 0** (ล่าสุด 2,157 entries) · fixable(auto) = 0

## 3. Glossary

- v1: 111 vocab + 9 proper (ล็อกจากรีวิว 3 รายงาน + 7 จุดเสี่ยง + 决议 ผู้ใช้: Raider=โจร, Villager=ชาวบ้าน, Pacifist=สันติภาพ)
- v2/v3: +43 คำ (จาก NOTE ของ reviewer: Forager, Relic, Temple, Vengeful, wildlife scale ฯลฯ)
- v4: +95 คำ (จาก wave 1–2: Barn, Work Camp, กำแพง/ประตู/รั้ว família, โรงงานต่าง ๆ, Militia/Martyr/Warrior, City/Metropolis ฯลฯ)
- รวมปัจจุบัน: **247 vocab + 11 proper + style S-01..S-10 + fixes 1 + forbidden_fixes 1**
- **ค้าง:** NOTE จาก wave 3 (อาหาร/สัตว์/ของคราฟต์ ~50 คำ เช่น Charcoal, Clover, Berries, Beer, Bread, Cheese, Cow, Horse, Candle, Soap, Pottery, Bow, Shield ฯลฯ) → ควรล็อกเป็น **v5 ก่อนลุย wave 4** เพราะ UI/Villagers/TechTree จะใช้ซ้ำ

## 4. Gate/สถานะที่ต้อง triage (info ไม่ block)

| รายการ | จำนวน | หมายเหตุ |
|---|---|---|
| `th == en` | 11 | เป็น placeholder ล้วน (`{1}`, `{2}`) ตาม EN — ยอมรับได้ (S-10 exemplt) |
| `glossary_check` flags | 62 | ส่วนใหญ่เป็นรูปแปรผันในบริบทบรรยาย (Exposure→ความหนาว ฯลฯ), Kennel แมว→คอกแมว, Crop→พืช ใน โรคพืช — triage แล้วบางส่วน; ที่เหลือดูตอนทำ v5 |
| `progress.py` | ยังไม่มี | coverage คำนวณด้วย script ชั่วคราว — T-M3 ต้องสร้าง tool นี้ก่อนจบ phase |

## 5. ความเสี่ยง/สิ่งที่ต้องตัดสินใจก่อนไปต่อ

1. **Other.json 1,000 คำ** — catch-all จาก key ที่ไม่เข้า regex หมวด; ควรดูตัวอย่างก่อนแปล ว่าควรแยกหมวดเพิ่มหรือแปลรวม (ถ้าแยกแก้ `term_categories.json` + regenerate batches)
2. **UI.json 1,222 คำ** — ไฟล์ใหญ่สุด (7 batch) มีทั้ง widget/window/building info — เสี่ยง context ปนกัน; plan_batches ใช้ลำดับ binary ซึ่งค่อนข้างจับกลุ่มอยู่แล้ว
3. **Glossary v5 additions** — ควรล็อกก่อน wave 4 เพื่อลด drift ใน batch ต่อ ๆ ไป
4. **Diff-vs-mod1 (T-M4)** — ยังไม่ทำตาม protocol (ห้ามทำก่อน batch นั้น ๆ ล็อก); ต้องเขียน `tools/diff_vs_mod1.py` เมื่อเข้า T-M4
5. **non-I2** — ยัง untouched (`_non_i2.json` มี 1 คำจาก fixture); ต้อง ingest จาก `[EN?]` dump (5,337 terms) ตอน T-M5

## 6. หลักฐาน/คอมมิต (branch `feat/phase4-translations`)

```text
9b46f28 feat(phase4): T-M3 wave 3 - Controls/Credits/Items/Misc (592 entries, 2157 total ~40%)
7f2f6d0 feat(phase4): T-M3 wave 2 - Buildings descriptions+names (443 entries; glossary v4 +95)
ba5fe3a feat(phase4): T-M3 wave 1 - ACH remainder + Blurbs x3 (549 entries, 1122 total ~21%)
4bb282b fix: pilot spot-check findings (must-fix 2 + polish 3)
63d1e4a checkpoint(phase4): T-M2 pilot (566 entries, glossary v3) - human spot-check pending
ee4112f feat: phase-4 batch planner + batch importer
b7ea8e1 feat: lock glossary v1 (T-M1)
bac4c06 feat: phase-4 term extractor (5346 terms) + category map
```

**คำสั่งตรวจซ้ำ:**
```text
python -X utf8 tools/check_translations.py     # G3 blockers=0
python -X utf8 tools/glossary_check.py         # flags + fixable
python -X utf8 tools/build_translations.py     # 2,157 keys
```
