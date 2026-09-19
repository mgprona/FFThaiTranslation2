# Phase 2 — Runtime Core (parity scope) — Result

**สถานะ:** COMPLETE (2026-09-19)
**แผนอ้างอิง:** `doc/ARCHITECTURE.md` §2/§7, `doc/BEHAVIOR_SPEC.md` B-03..B-58, B-71..B-82, B-93..B-104, `doc/QA_GATES.md`

## สิ่งที่ส่งมอบ

| ส่วน | ไฟล์ | สถานะ B |
|---|---|---|
| PUA shaper (portable) + parity | `src/Typography/ThaiTextShaper.cs`, `tools/shaper_ref.py`, `tools/parity_check/`, `tools/check_shaper_parity.py` | B-59..B-70 (G2) |
| Translation store (2 ชั้น) | `src/Core/TranslationStore.cs` + `tools/build_translations.py` | B-02, B-22, B-84 |
| Preferences + game sync | `src/Core/PreferencesStore.cs` | B-31..B-37 |
| Language state (hot-path cache) | `src/Core/LanguageState.cs` | B-29, B-50 |
| GameBridge (reflection จุดเดียว) | `src/Core/GameBridge.cs` | B-05..B-30, B-36, B-40 |
| Font service + late-font guard | `src/Typography/FontService.cs` | B-51..B-58, G-02 |
| Missing-terms dump | `src/Localization/MissingTermDumper.cs` | B-79..B-82 |
| Injector เต็ม (chunk/watcher/fallback/apply) | `src/Localization/I2Injector.cs` | B-03..B-30 |
| Toggle UI + patches (manual registration) | `src/Ui/LanguageToggle.cs`, `src/Patches/*` | B-38..B-49, B-71..B-77 |
| G-03 build completeness | `FFThaiTranslation2.csproj` target + `tools/check_embedded.py` | B-85/G-03 |
| G3 seed | `tools/check_translations.py` | — |
| Dev fixture (ใช้ชั่วคราว, T-M1..T-M5 จะแทน) | `translations/00_fixture_ui.json`, `translations/_non_i2.json` | — |

**ตั้งใจเว้น (Phase 3+):** ฟอนต์ embedded (ยังไม่ build — FontService ใช้ OS fallback), คำแปลจริง (Phase 4)

## ผลตรวจ (Gates)

| Gate | คำสั่ง | ผล |
|---|---|---|
| G1 | `dotnet build -c Release` | ✅ Build succeeded, 0 warnings / 0 errors, `[G-03] build completeness OK (2 resource(s))` |
| G2 | `python -X utf8 tools/check_shaper_parity.py` | ✅ 100% parity 25 strings (16 edge + 9 fixture) |
| G3 | `python -X utf8 tools/check_translations.py` | ✅ blockers=0 (9 entries) |
| G5 (partial, in-game) | Steam launch → Mono build | ✅ ดูด้านล่าง |

## หลักฐานในเกม (2026-09-19 22:03–22:10)

รอบที่ 1 (คลิก toggle ไทย):
```text
[22:03:29.058] [PREF] Last language: (none)
[22:03:34.872] [I2] TOTAL by-key 9 | fallback 5978 | expanded 0 | errors 0
[22:03:39.919] [LANG] Thai toggle added          (+ placed at (121.5, -432.4))
[22:04:56.517] [PREF] Saved language: Swedish    (คลิกทดสอบแถวข้างเคียง)
[22:05:12.997] [PREF] Saved language: Ukrainian
[22:05:21.051] [PREF] Saved language: Thai       ← คลิก toggle ไทย
                [EN?] diagnostics ทำงาน (16 ข้อความ)
```
ผลข้างเคียงที่ยืนยันด้วยภาพ: เมนู/แท็บ Settings เปลี่ยนเป็นไทยทันที, toggle ไทยติ๊กถูก, native toggle อื่นถูกปิดติ๊ก

รอบที่ 2 (persistence หลังปิด-เปิดใหม่ผ่าน Steam):
```text
[22:10:22.714] [PREF] Last language: Thai
[22:10:28.543] [I2] TOTAL by-key 9 | fallback 5978 | expanded 0 | errors 0
[22:10:28.565] [PREF] Applied saved language: Thai
[22:10:33.679] [LANG] Thai toggle added
```
เมนูขึ้นเป็นไทยทันทีโดยไม่ต้องเลือก — ผ่านเกณฑ์ acceptance ข้อ 3

**หลักฐาน:** `dump/gates/20260919-220543-phase2/` (screenshot + log ตอนเลือกไทย) และ `dump/gates/20260919-221055-phase2-persist/` (screenshot หลัง restart + log) — gitignored

## หมายเหตุ/บทเรียน

- การเปิดเกมเพื่อทดสอบต้องใช้ Steam UI (ปุ่มเล่น) เท่านั้น — `steam.exe -applaunch` เปิดตัว IL2CPP (Melon ไม่โหลด) และ exe ตรงทำให้คอนโซล Melon ทับหน้าจอ
- `[EN?]` diagnostics ทำงาน (B-74) — ข้อความอังกฤษที่ยังไม่มีคำแปลถูกเก็บไว้เป็นรายการสำหรับ Phase 4
- Non-I2 path (B-73) ยังไม่ถูกกระตุ้นในเกมจริง (ไม่มีไอเทมในฉากทดสอบ) — จะตรวจใน G5 เต็มรูปแบบหลัง Phase 4
- เมนูที่ inject จาก fixture แสดงไทยได้ (เล่นต่อ/ตั้งค่า/ภาษา ฯลฯ) — พิสูจน์การฉีดครบวงจร
