# RELEASE_PLAN — FFThaiTranslation2

**สถานะ:** UPDATED (2026-12-22) — เปลี่ยนจาก "สร้าง Workshop item ใหม่" เป็น **อัปทับ item เดิม `3721110458`**; เวอร์ชันปัจจุบัน 4.0.3 (tag `v4.0.3` แล้ว, gate evidence ใน `releases/v4.0.3.md`)
**ขอบเขต:** การปล่อยสาย 4.x แบบ in-place replacement, การดูแลหลังปล่อย, และ rollback

---

## 1. Identity & Assets

| รายการ | ค่า |
|---|---|
| Steam App | 1044720 (Farthest Frontier) |
| Workshop item | **item เดิม `3721110458`** (`Thai Translation / แปลไทย`) — อัปทับเท่านั้น; ห้ามสร้าง item ใหม่ |
| Mod file (build) | `bin\Release\FFThaiTranslation2.dll` (ไฟล์เดียว) |
| Upload artifact | สำเนาเปลี่ยนชื่อ `bin\Release\upload\FFThaiTranslation.dll` — sha256 ต้องเท่ากับ build |
| ผู้อัปโหลด | manual ผ่าน Farthest Frontier Mod Tools → Mod Uploader ("select existing mod" → เปลี่ยน modFile เป็น upload artifact) |
| ประเภท | Melon Loader Mod |
| ชื่อแสดงผล | Workshop คงชื่อเดิม `Thai Translation / แปลไทย`; MelonInfo console = `FF Thai Translation 2` (ไม่เปลี่ยน) |

**Assets ที่ต้องเตรียม (ใน `workshop/`):**
- `preview.png` 512×512 = **หน้าปกเดิมของ mod #1** (ก๊อปจาก `FFThaiTranslation\workshop\preview.png`; generator เดิมถูกลบแล้ว)
- `screenshots/` — คงของเดิมบน Workshop (ไม่อัปใหม่)
- metadata หน้า Workshop (ชื่อ/description/preview/screenshots) **คงเดิมทั้งหมด** — user จัดการเอง; ไม่มีขั้นตอน "ถอน mod #1" ใน description อีก
- change note ตอนอัป (ถ้าใส่): ใช้ข้อความใน `releases/vX.Y.Z.md` ของเวอร์ชันที่อัป

## 2. Versioning

- **v0.x** = ภายใน (Phase 1–6) — ไม่เผยแพร่
- **v1.0.0 / v1.0.1 / v1.0.2** = internal pre-public (tag เก็บเป็นประวัติ; ไม่เคยขึ้น Workshop)
- **v4.0.0** = public release แรก (tag + GitHub release) — pre-fix; **v4.0.1** = patch ที่ใช้อัป Workshop จริง (TMP weight-table off-by-one: Bold ถูกต้อง)
- **v4.0.2** = patch ถัดมา (conflict guard กับ mod #1, toggle ภาษาแบบไดนามิก, ปรับ SDF ฟอนต์, แก้คำแปลตาม MQM) — **ข้าม ไม่ปล่อยแยก** (ไม่มี tag) — รวมเข้า v4.0.3 (ดู `releases/v4.0.2.md`)
- **v4.0.3** = release ถัดจาก v4.0.1 ที่อัปทับ Workshop แล้ว — รวม 4.0.2 + perf scan ฟอนต์, แก้ fallback weight/outline/multi-atlas (ดู `releases/v4.0.3.md`)
- **กฎ tag:** tag ที่ push แล้วห้ามขยับ/ลบ — ถ้ามี src change หลัง tag ต้อง bump patch ใหม่เสมอ
- หลังจากนี้ SemVer บนสาย 4.x (feat = minor, fix = patch)
- Version string 3 จุด (csproj / MelonInfo / log) ต้องตรงกัน — G6 ตรวจ
- Git tag `vX.Y.Z` บน commit ที่ build/deploy/G6 ผ่าน (build ต้องทำที่ commit เดียวกับ tag — InformationalVersion ผูก git commit); GitHub release notes จาก `translations/_changelog.md` (generated โดย `python -X utf8 tools/build_changelog.py`; ไฟล์ถูก gitignore — ห้ามแก้มือ)

## 3. Release checklist (ก่อนอัปทับ)

1. `python -X utf8 tools/release_check.py` PASS — G1–G4′ + deploy hash + version 3 จุด + workshop assets
2. G5 smoke (boot ผ่าน Steam Play) + log assertions; เก็บหลักฐานใน `doc/releases/vX.Y.Z.md`
3. สร้าง upload artifact: `Copy-Item bin\Release\FFThaiTranslation2.dll bin\Release\upload\FFThaiTranslation.dll` + ตรวจ sha256 เท่ากับ build
4. Rollback พร้อม: DLL mod #1 v3.7.1 — `FFThaiTranslation\bin\Release\FFThaiTranslation.dll` (780,288 B, sha256 `62A5CDE68FB4445F7931090C568FD8992FD06AAA396397A9A3FCDCEA6E107D1B`); ห้ามลบ repo mod #1
5. อัปโหลด manual: Mod Uploader → select `Thai Translation / แปลไทย` (`3721110458`) → modFile = upload artifact → คง metadata เดิม → upload
6. ตรวจหลังอัป: subscribe เครื่องตัวเอง (ลบ sideload ออกจาก `Mods\` ก่อน — กันโหลดซ้ำ) → launch ผ่าน Steam Play → log ต้องเป็น version ใหม่ + G5 PASS
7. เฝ้า comments 48 ชม.; พบ DLL เก่าค้าง/ชน → conflict guard (ทำแล้วใน 4.0.2 แต่ต้อง release ถึงจะถึงผู้ใช้); ถ้าวิกฤต → rollback (ข้อ 4)

## 4. แผนแทนที่ mod #1 (in-place) + Rollback

| ระยะ | การกระทำ |
|---|---|
| R0 (done) | mod #1 = archived/reference เท่านั้น; maintenance ทั้งหมดที่ v2 |
| แทนที่ | อัปทับ item `3721110458` → ผู้ใช้เดิมได้อัตโนมัติ (จำนวนผู้ติดตามดูหน้า Workshop) — ไม่มีช่วง Friends บน item จริง; gates + rollback ต้องพร้อมก่อนอัป |
| เฝ้า | 48 ชม.แรก; ปัญหาไฟล์เก่าค้าง/โหลดซ้ำ → conflict guard ใน 4.0.2 |
| Rollback | อัป DLL mod #1 v3.7.1 กลับเข้า item เดิมได้ทันที (ข้อ 3.4) |

## 5. การดูแลหลังปล่อย (game patch)

```text
เกมแพตช์ → extract_terms.py → diff_game_terms.py → plan_batches.py --delta → แปล/รีวิว batch ใหม่ (protocol เดิม)
→ G1–G4′ → smoke → bump version (patch/minor) → tags + อัปทับ item 3721110458
```

- เนื้อหาใหม่เข้า protocol §4 ของ TRANSLATION_SYSTEM โดยอัตโนมัติ (มติล็อกแล้ว)
- รายงาน `translations/_changelog.md` + coverage จาก tool → ใช้ทั้ง GitHub release notes และ change notes

## 6. สิ่งที่ห้าม

- ห้ามอัปทับ item `3721110458` ด้วย DLL ที่ไม่ผ่าน G6 หรือไม่ตรง sha256 กับ upload artifact
- ห้ามสร้าง Workshop item ใหม่สำหรับสาย v4.x
- ห้ามลบ/แก้ repo mod #1 (rollback asset) หรือ rewrite git history ของ tag ที่ push แล้ว
- ห้ามใส่ลิงก์ donation/โฆษณาม็อดอื่น (ตามข้อกำหนด Workshop)
- ห้ามระบุจำนวน coverage ด้วยตัวเลขที่ไม่ได้มาจาก tool รอบล่าสุด
