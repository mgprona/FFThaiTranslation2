# translations/ — source of truth

รูปแบบ: `{ "<I2 Key>": { "en": "...", "th": "..." } }` ต่อไฟล์หมวด (ดู `doc/TRANSLATION_SYSTEM.md`)

- `_glossary.json` — คำศัพท์/กฎ (จะสร้างใน T-M1)
- `_non_i2.json` — EN→TH สำหรับข้อความ non-I2 (schema ใหม่)
- `00_fixture_ui.json` — **dev fixture ชั่วคราว** สำหรับทดสอบ runtime ใน Phase 2 เท่านั้น; จะถูกแทนที่ทั้งหมดโดยกระบวนการแปลจริง (T-M1..T-M5) — ห้ามใช้เป็นฐานคำแปลจริง
- ไฟล์ generated: `/translations_by_key.json` (ราก repo, gitignored) ผลิตโดย `tools/build_translations.py`
