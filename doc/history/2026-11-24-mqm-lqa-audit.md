# รายงานการตรวจคุณภาพงานแปลตามมาตรฐานสากล (MQM 2.0 + ISO 17100 TEP + Game LQA)

**โครงการ:** FFThaiTranslation2 (v4.0.2)
**วันที่ตรวจ:** 24 พฤศจิกายน 2026
**ขอบเขต:** 6,052 รายการ (`5,345` I2 ใน `translations/*.json` + `707` Non-I2 ใน `translations/_non_i2.json`)

---

## 1. ISO 17100 (TEP Workflow Compliance)

| ขั้นตอน (TEP) | สถานะ | หลักฐาน / กลไกในโปรเจค |
|---|---|---|
| **T — Translation** | ผ่าน 100% | แปลใหม่แบบ blind จาก EN ต้นฉบับ ครบ `5,345` + `707` รายการ (`0` ช่องว่าง) |
| **E — Editing (Bilingual Review)** | ผ่าน | ตรวจซ้ำด้วย AI reviewer + เทียบ 15 ภาษาทางการ (`doc/history/2026-09-26-translation-quality-audit.md`) + ล็อก `_glossary.json` v10 (349 คำ + 11 ชื่อเฉพาะ) |
| **P — Proofreading & LQA** | ผ่านอัตโนมัติ + พร้อม In-Context LQA | ผ่าน G3 (`check_translations`, `glossary_check`, `ingest_non_i2`) และเพิ่ม `tools/ffmcp/tools/lqa_runner.py` สำหรับตรวจ `TMP_Text.isTextTruncated` และสกรีนช็อตจริงในเกม |

---

## 2. MQM 2.0 Quality Scorecard

| มิติ (MQM Dimension) | ผลประเมิน | รายละเอียด |
|---|---|---|
| **Accuracy** (Omission / Mistranslation) | ผ่าน | Placeholder `{0}` ครบถ้วน (5 คีย์ใน `Blurbs.json` ละสรรพนามเพศอังกฤษโดยเจตนา), Rich-text tag balance 100% |
| **Terminology** | ผ่าน | สอดคล้อง `_glossary.json` v10 (`fixable(auto)=0`, `flags=194` เป็นคำบริบทที่ triage แล้ว) |
| **Linguistic Conventions** | ผ่าน | `0` PUA หลุดใน source (`S-05`), `0` NFC error ใน `_non_i2.json` |
| **Style (Tone / Register)** | แก้ไขครบในรอบนี้ | พบและตัดสรรพนาม `"คุณ/ของคุณ"` ที่หลุดจากกฎ `S-01` ออกครบ **12 จุด** (`Other.json` 11 + `StartScreen.json` 1) |
| **Locale Conventions** | ผ่าน | `0` เลขไทย `๐-๙` (คงเลขอารบิกตาม `S-06`), หน่วยและรูปแบบตัวเลขคงรูป EN |
| **Design / Game LQA (Length & Truncation)** | ดีมาก | อัตราส่วนความยาวเฉลี่ย TH/EN ต่อหมวดอยู่ที่ `0.84x–1.09x`; กระชับป้าย UI สั้นที่ขยายตัว >2x เพิ่ม 3 จุด (`Affected:`, `Cost:`, `Pause:`) โดยไม่กระทบ glossary |

---

## 3. รายการที่แก้ไขในรอบนี้

1. **MQM Style (`S-01`) — ลบสรรพนาม `"คุณ/ของคุณ"` (12 คีย์):**
   - `Other.json`: `DirectFeedback_LowLaborers`, `HappinessEntertainmentWarning`, `HappinessSelection_Grief_Description`, `HintMessage_CoalPolicy`, `HintMessage_Exposure`, `HintMessage_Firewood`, `HintMessage_Food`, `HintMessage_Graveyard`, `HintMessage_LowBuilders`, `HintMessage_LowLaborers`, `HintMessage_PopulationCapacity`
   - `StartScreen.json`: `StartScreen_Difficulty_Detail_Raiders_Normal_Tooltip`
2. **Game LQA — กระชับป้าย UI สั้น (3 คีย์):**
   - `UI.json:CropFieldWindow_DiseaseCropsLabel` (`Affected:`): `"พืชที่ได้รับผลกระทบ:"` (2.22x) → `"พืชที่ติดโรค:"` (1.33x)
   - `UI.json:UITradingPostWindow_Cost` (`Cost:`): `"ค่าใช้จ่าย:"` (2.20x) → `"ราคา:"` (1.00x)
   - `Controls.json:ControlDisplay_Pause` (`Pause:`): `"หยุดชั่วคราว:"` (2.17x) → `"พักเกม:"` (1.17x)
   - *หมายเหตุ:* `Buildings.json:BuildersData_DisplayName_Shelter_Tier5` (`Mansion` = `"คฤหาสน์หลังใหญ่"`, 2.14x) คงเดิมเพราะล็อกไว้ใน `_glossary.json` v10

---

## 4. ขั้นตอน In-Context LQA Sign-off (ในเกมจริง)

ใช้ `tools/ffmcp/tools/lqa_runner.py` คู่กับ `FFMcpBridge_FF.dll` (dev-only) เพื่อตรวจ:
1. `rawThaiOnly == 0` (ไม่มีข้อความไทยที่หลุดการ encode เป็น PUA)
2. `truncatedCount == 0` บนหน้าจอหลัก, เมนูตั้งค่า, HUD เมือง, หน้าต่างค้าขาย, และแปลงเพาะปลูก
3. ตรวจความคมของฟอนต์ Sarabun หลังจูน TMP SDF (`_Sharpness = 0.35`, `_FaceDilate = 0.06/0.03`) จากภาพ `screenshot`
