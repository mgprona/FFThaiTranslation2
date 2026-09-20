# Phase 4 — G5 in-game smoke (2026-09-20)

## สรุป

ผ่านหลังแก้ bug 1 ตัว (crash ที่เจอระหว่าง smoke). Build สุดท้าย `39BCE473E5813331553D27F490F38423C03833074DE1239EEAED0C22E15F854A`
deploy ตรงกับ `bin\Release`, เปิดเกมผ่าน Steam Play (Mono v1.1.2a) แล้วอยู่ได้ต่อเนื่องที่เมนู + Settings→ภาษา โดยไม่มี crash.

## Crash incident (แก้แล้ว)

- อาการ: เกมเด้งหลุดเองหลังเข้าเมนูแรก (start screen) 2 ครั้งติด (13:06:15, 13:07:02) และอีกครั้งตอนรัน build วินิจฉัย (13:11:26)
- หลักฐาน: WER `APPCRASH 0xc0000005` faulting module `ntdll.dll` + MelonLoader log ท่วมด้วย `PageUp => PageUp` หลายร้อยบรรทัด/วินาที
- Root cause: `TmpTextPatch.Postfix` (B-73 non-I2 path) เขียน `__instance.text` ทับด้วยค่าเดิมสำหรับ key ที่ map เป็นตัวเอง
  (เช่นปุ่มคีย์บอร์ด `PageUp => PageUp` ที่เพิ่งเข้า dict จากงาน non-I2) → property setter ถูกเรียกซ้ำไม่จำกัด → stack ล้น → native crash
- Fix: เขียนเฉพาะเมื่อค่าเปลี่ยน — `src/Patches/TmpTextPatch.cs` (`if (replaced != text) __instance.text = replaced;`)
- Verify: รันซ้ำ 3 รอบ — fixed+diag (13:14:53–13:16:40) และ clean build 39BCE… (13:17:39–13:20:xx) เสถียรทั้งคู่;
  log ไม่มี `PageUp => PageUp`, WER ไม่มี crash ใหม่หลัง 13:11:26

## หลักฐาน (dump/gates/20260920-131633-phase4-g5-fixed/)

- `menu-thai-fixed.png` — เมนูหลักไทยครบ (เล่นต่อ/ตั้งถิ่นฐานใหม่/โหลดเกม/ตั้งค่า/เครดิต/คู่มือเกม/ชุมชน/ออกเกม)
- `language-panel-thai.png` — Settings → ภาษา แสดง `ไทย` ติ๊กอยู่จริง
- `session.log` — session log (clean build)

## Log assertions (session 13:17:39, hash 39BCE…)

```
[FONT] Extracted embedded Thai font to ...\Mods\_FFThai2Cache\thai_font.ttf
[I2] TOTAL by-key 5345 | fallback 642 | expanded 0 | errors 0
[LANG] Thai toggle added
[PREF] Applied saved language: Thai
```

- `[EN?]` = 3 (เฉพาะข้อความ video settings: `1600x900`, `100% (1600x900)`, `2x MSAA` — คง EN โดยเจตนา)
- forbidden patterns (Exception/[ERROR]/LOCALIZATION TAG NOT FOUND/…) = 0
- `[DUMP] 1 untranslated-by-key` = key ที่ EN ว่างโดยเจตนา (`TechTree_DescriptionOverride_036`)

## Gaps / ยังไม่ครอบคลุมในรอบนี้

- ยังไม่ได้เข้า save จริง (in-game screens: Trading Post/TechTree/TownOverview/tooltip) — เมนูกับ Settings เท่านั้น
- ยังไม่ทดสอบ dropdown เปลี่ยนภาษาสลับไป-กลับในรอบนี้ (Phase 3 เคยทดสอบ; รอบนี้ดูค่า persisted เท่านั้น)
