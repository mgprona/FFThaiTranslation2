# translations/ — source of truth

รูปแบบ: `{ "<I2 Key>": { "en": "...", "th": "..." } }` ต่อไฟล์หมวด (ดู `doc/TRANSLATION_SYSTEM.md`)

- `_glossary.json` — คำศัพท์มาตรฐาน + style rules + fixes (v10, locked)
- `_non_i2.json` — EN→TH สำหรับข้อความ non-I2 (704 entries)
- ไฟล์หมวดหมู่ 15 ไฟล์ (`ACH.json`..`Villagers.json`) ตามกฎใน `tools/term_categories.json`
- ไฟล์ generated: `/translations_by_key.json` (ราก repo, gitignored) ผลิตโดย `tools/build_translations.py`
