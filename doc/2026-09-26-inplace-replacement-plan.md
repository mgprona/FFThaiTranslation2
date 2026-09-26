# In-place Workshop Replacement — v4.0.0 Plan (2026-09-26)

**มติ (ล็อกแล้ว):** แทนที่ mod #1 ด้วย v2 บน **Workshop item เดิม `3721110458`** (`Thai Translation / แปลไทย`) — ไม่สร้าง item ใหม่, คง metadata หน้า Workshop ทั้งหมด (user จัดการ)

## เป้าหมาย

- รักษา audience ของ mod #1 (~725 subscribers, 48 ratings) — ผู้ใช้เดิมได้ v2 ทันทีเมื่ออัปทับ
- ล้างหนี้เทคนิค: mod #1 = archived/reference เท่านั้น; maintenance ต่อไปที่ v2 ที่เดียว

## สิ่งที่ล็อก

1. Upload artifact = สำเนา `bin\Release\FFThaiTranslation2.dll` เปลี่ยนชื่อเป็น `FFThaiTranslation.dll` (ชื่อไฟล์เดิมของ mod #1 — ทับไฟล์ผู้ใช้เดิม, ลดความเสี่ยง dual-load จากกลไก `_FF` ที่ยังไม่ยืนยัน) — **build ปัจจุบัน: v4.0.1 sha256 `0E024A4A119BE46A8AE617A941AA5E99A6D02DA30100E921B97B80EEC21F1202`**
2. Version = `4.0.1` — ต่อเลข public จาก mod #1 v3.7.1 (v4.0.0 = pre-fix, superseded); tag `v4.0.1` ที่ commit ซึ่ง build/deploy/G6 ผ่าน (`1639e22`)
3. MelonInfo console name คง `FF Thai Translation 2` (ไม่แก้ tooling)
4. หน้าปก: `workshop/preview.png` = ก๊อปจาก mod #1 (`workshop\preview.png`, 512×512); generator เดิม `tools/make_preview.py` ถูกลบ
5. mod #1 repo = rollback asset (ห้ามลบ): `FFThaiTranslation.dll` 780,288 B, sha256 `62A5CDE68FB4445F7931090C568FD8992FD06AAA396397A9A3FCDCEA6E107D1B`

## ลำดับงาน

- [x] ตรวจ v1.0.2 (G6 log + deploy hash + รัน G3 tools ซ้ำ 2026-09-26) — ผ่าน
- [x] Docs + preview (commit `1778461`, `99533c0`)
- [x] v4.0.0 (bump `049cd5c`, tag + push + GitHub release)
- [x] fix TMP weight-table off-by-one (`08e4228` — Bold เคยเรนเดอร์เป็น ExtraBold) → **bump v4.0.1** (`1639e22`)
- [x] build → deploy → G6 + boot smoke + G5 ที่ 4.0.1 (hash `0E024A4A…`) + re-shot `06_bold_text.jpg`
- [ ] push tag `v4.0.1` + GitHub release (ขออนุมัติ)
- [ ] Upload artifact `bin\Release\upload\FFThaiTranslation.dll` (sha256 `0E024A4A…`) → user อัป Mod Uploader (item `3721110458`, metadata เดิม)
- [ ] ตรวจหลังอัป (subscribe test, Mods สะอาด) + เฝ้า comments 48 ชม.

## ความเสี่ยง / unknown

- กลไก `_FF` / การติดตั้ง Workshop ของเกมยังไม่ยืนยัน (`RESEARCH_NOTES.md`) — ชื่อไฟล์เดิมลดความเสี่ยง; ถ้าผู้ใช้รายงาน DLL ชน → conflict guard ใน 4.0.1
- อัปทับ = ผู้ใช้เดิม auto-update พร้อมกันทั้งหมด ไม่มี staged testing บน item จริง → gates + rollback ต้องพร้อมก่อนอัป
- Language preference ข้ามจาก mod #1 ไม่ได้ (คนละ pref category) → change note ระบุให้เลือก "ไทย" ใหม่ 1 ครั้ง
