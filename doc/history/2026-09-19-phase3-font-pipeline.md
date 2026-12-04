# Phase 3 — Font Pipeline — Result

**สถานะ:** COMPLETE (2026-09-19)
**แผนอ้างอิง:** `doc/history/2026-09-19-phase3-font-pipeline-plan.md`, `doc/FONT_PIPELINE.md` (APPROVED)

## สิ่งที่ส่งมอบ

| ส่วน | ไฟล์ | หมายเหตุ |
|---|---|---|
| Base font + license | `assets/Sarabun-Regular.ttf` (90,220 B, sha256 `226D4F36…B2F1`), `assets/Sarabun-OFL.txt` | ดาวน์โหลดสดจาก google/fonts main; วัด size/hash จริงตอนโหลด |
| Profile | `tools/font/profile_sarabun.json` | 27 mappings + shifts + derivation comment ของทุกค่า |
| Builder | `tools/build_pua_font.py` | strip GSUB/GPOS/GDEF/DSIG; PUA สำเนา **ก่อน**ยก default tones; `--auto` derive จาก max(ี/ื) + gap − ่; deterministic (head=1970) |
| Collision gate | `tools/check_font_collisions.py` + `tools/font/render_lib.py` | corpus 2,699 clusters; PIL ล้วน (ไม่มี numpy); `PAD=200`, `SIZE=48`, tol=4 |
| Render sheets | `tools/render_sheets.py` → `dump/font_test/` | ผู้ใช้ตรวจผ่าน (checkpoint) |
| Font ที่ฝัง | `assets/thai_font.ttf` (68,044 B, sha256 `5FE14D14…8AB0`) | build ซ้ำ 2 รอบ sha256 ตรงกัน |
| Embed + G-03 | `FFThaiTranslation2.csproj` (LogicalName `FFThaiTranslation2.thai_font.ttf`), `check_embedded.py` ตรวจ sfnt magic | version 0.3.0 (csproj/MelonInfo/log) |

## ผลตรวจ (Gates)

| Gate | คำสั่ง | ผล |
|---|---|---|
| G1 | `dotnet build -c Release` | ✅ 0 warnings / 0 errors; `[G-03] build completeness OK (3 resource(s))`; DLL 100,864 B มี resource `FFThaiTranslation2.thai_font.ttf` |
| G2 | `python -X utf8 tools/check_shaper_parity.py` | ✅ 100% parity 25 strings |
| G4 | `python -X utf8 tools/check_font_collisions.py` | ✅ 0 collisions / 2,699 clusters |
| G4 negative test | รันกับ `Sarabun-Regular.ttf` (ยังไม่ PUA) | ✅ FAIL 1,404/2,699 — gate ไม่ vacuous |
| G5 (font portion) | Steam Play → Mono build | ✅ ดูด้านล่าง |

### หลักฐานการ tune (pixel evidence)

| ค่า | ค่าเดิม (hypothesis) | ค่าใหม่ | หลักฐาน |
|---|---|---|---|
| F703 (ึ บนฐานมีหาง) | left_x = -110 | **-140** | probe: -110 ชน 18/18 (สูงสุด 8px) → -140 เคลียร์ 0 (ไม่เลือก -170/-200 เพราะไม่จำเป็น) |
| F706 (้ บนฐานมีหาง) | left_x = -110 | **-140** | probe: -110 ชน 9/9 (5px) → -140 เคลียร์ 0 |
| F71A (ฺ หลัง ฎ/ฏ) | low_y = 0 | **desc_y = -316** | probe: 0 ชน 22px, -200 ยังชน 10px → -316 เคลียร์ 0 |
| F713-7 (วรรณยุกต์ยกหลังสระบน) | default_shift_up = 303 | คงเดิม | probe 303/330/360 ให้ overlap เท่ากัน — ต้นเหตุคือ F703 ชนฐาน ไม่ใช่ tone ชนสระบน |

Corpus exclusions (มีเหตุผลด้านอักขรวิธี — ไม่ใช่ซ่อนปัญหา): ็/ํ + วรรณยุกต์ (ไม่เกิดจริง), ฤ/ฦ + mark (สระในตัว), ข้อความที่มี PUA แล้ว (edge case ของ G2)

## หลักฐานในเกม (2026-09-19 22:45–22:50)

เปิดผ่าน **Steam client ปุ่ม Play** → Mono build (`v1.1.2a (Mono)`) + MelonLoader โหลด mod:

```text
[22:45:07.181] [FONT] Extracted embedded Thai font to ...Mods\_FFThai2Cache\thai_font.ttf
[22:45:07.209] [PREF] Last language: Thai
[22:45:12.189] [FONT] Thai fallback added to 36 TMP fonts
[22:45:13.028] [I2] TOTAL by-key 9 | fallback 5978 | expanded 0 | errors 0
[22:45:13.050] [PREF] Applied saved language: Thai
[22:45:18.186] [LANG] Thai toggle added
```

- เมนูหลักเป็นไทย: เล่นต่อ / ตั้งถิ่นฐานใหม่ / โหลดเกม / ตั้งค่า / ออกเกม — สระ-วรรณยุกต์ stack ถูกต้อง ไม่ tofu
- Settings → ภาษา → Language Settings: รายการภาษาแสดง และ **ไทยติ๊กถูก** (persist จาก Phase 2)
- forbidden log (case-sensitive): **0** (`Exception`/`[ERROR]`/`LOCALIZATION TAG NOT FOUND`/`not ready after 30s`/`Required types not found`/`No source available`/`No Thai font available`)
- หลักฐานดิบ: `dump/gates/20260919-225045-phase3-font-smoke/` (session.log + screenshot 2 ภาพ) — gitignored

## หมายเหตุ/บทเรียน

- **การเปิดเกมทดสอบ:** ต้องกด **Play ใน Steam client** เท่านั้น — การรัน `Farthest Frontier (Mono)\Farthest Frontier.exe` ตรงๆ ทำให้ Steam เปิด IL2CPP instance (คนละ build) ตามมาอีกตัว และ Melon console ทับจอ (incident 22:39; แก้ AGENTS.md แล้ว)
- คลิกในหน้า Settings ของเกม: ปุ่มหมวดเป็น hitbox แคบ — คำนวณพิกัดจากภาพ full-res ไม่ใช่ภาพย่อ (บทเรียนจากการคลิกพลาด 3 ครั้ง)
- `[EN?]` dump 5,337 terms พร้อมป้อน Phase 4 (`UserData/ffthai2_missing_terms.json`)
- G-02 ยังทำงาน: `Thai fallback added to 36 TMP fonts` (>22 ของเดิม เพราะสแกนซ้ำตามรอบ)

## ตั้งใจเว้น (คงเดิม)

- G5 เต็มรูปแบบรวม non-I2 (ต้องมีไอเทมในฉาก) → หลัง Phase 4
- `tools/check_runtime_log.py` (G5 อัตโนมัติ) → Phase 5/6
- Profile Noto → เมื่อจำเป็นเท่านั้น
- คำแปลจริง → Phase 4 (fixture 9 คำใช้ทดสอบ pipeline)
