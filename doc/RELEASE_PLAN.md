# RELEASE_PLAN — FFThaiTranslation2

**สถานะ:** APPROVED (2026-09-19)
**ขอบเขต:** การปล่อย v2 (Workshop item ใหม่), การดูแลหลังปล่อย, และแผน retire mod #1

---

## 1. Identity & Assets

| รายการ | ค่า |
|---|---|
| Steam App | 1044720 (Farthest Frontier) |
| Workshop item | **สร้างใหม่** (ID ระบุตอนอัปโหลด) — ห้ามใช้ item 3721110458 ของ mod #1 |
| Mod file | `bin\Release\FFThaiTranslation2.dll` (ไฟล์เดียว) |
| ผู้อัปโหลด | manual ผ่าน Farthest Frontier Mod Tools → Mod Uploader (เหมือนเดิม) |
| ประเภท | Melon Loader Mod |
| ชื่อแสดงผล | `Thai Translation 2 / แปลไทย 2` (ปรับได้ตอนอัปโหลด) |

**Assets ที่ต้องเตรียม (ใน `workshop/`):**
- `preview.png` 512×512 (ห้ามใช้โลโก้/asset ของเกม)
- `screenshots/` 3–5 ภาพในเกม (มีภาษาไทยแสดงชัด)
- `DESCRIPTION_TH.md`, `DESCRIPTION_EN.md` — เนื้อหาดึงตัวเลข coverage จาก `progress.py` เสมอ (ห้าม hardcode)
- ระบุใน description: ต้องถอน mod #1 ก่อนติดตั้ง v2 (ถ้าอัปเกรดจากผู้ใช้เดิม)

## 2. Versioning

- **v0.x** = ภายใน (Phase 1–6) — ไม่เผยแพร่
- **v1.0.0** = เปิดสาธารณะครั้งแรก: parity ครบ + gates ทั้งหมดเขียว + smoke ผ่าน
- SemVer: `feat`/เนื้อหาใหม่ = minor, แก้บั๊ก = patch
- Version string 3 จุด (csproj / MelonInfo / log) ต้องตรงกัน — G6 ตรวจ
- Git tag `vX.Y.Z` + GitHub release (notes จาก `translations/_changelog.md` — generated โดย `python -X utf8 tools/build_changelog.py`; ไฟล์ถูก gitignore แบบ `_progress.md` — generate ตอน release; ห้ามแก้มือ)

## 3. Release checklist (ก่อนอัปโหลด)

1. G6 ผ่านทั้งหมด (`python -X utf8 tools/release_check.py`): G1–G4 + hash + version + assets
   (dry-run ก่อนทำ assets ใช้ `--skip-assets` ได้ — ห้ามใช้ตอนอัปโหลดจริง)
2. G5 smoke ครบ checklist + log assertions; เก็บหลักฐานใน `doc/releases/vX.Y.Z.md`
3. ทดสอบติดตั้งจริง: ถอน mod #1 → subscribe/sideload v2 → เล่น 30 นาที (ครอบคลุมข้อ 4 ใน QA_GATES §4)
4. ทดสอบสลับกลับอังกฤษ + restart (persistence)
5. ตรวจ descriptions/preview/screenshots ตาม §1
6. Tag + push; อัปโหลด; ตั้ง visibility Friends/Private → ทดสอบ subscribe → เปลี่ยน Public

## 4. แผน retire mod #1 (เมื่อ v2 เหนือกว่า)

| ระยะ | เงื่อนไข | การกระทำ |
|---|---|---|
| R0 | ระหว่างพัฒนา v2 | mod #1 หยุดรับฟีเจอร์; รับเฉพาะ bugfix วิกฤต; ยังเป็นตัว shipping |
| R1 | v2 v1.0.0 ผ่านเกมจริง ≥ 2 สัปดาห์ ไม่มีบั๊กวิกฤต | เปลี่ยน description mod #1 เป็น "มีเวอร์ชันใหม่: <link v2>" |
| R2 | v2 เสถียร ไม่มีปัญหาค้าง | หยุดอัปเดต mod #1 ทั้งหมด (freeze) |
| R3 | ผู้ใช้ย้ายส่วนใหญ่ | คง mod #1 ไว้เป็น fallback หรือ unpublish — ตัดสินจากผลตอบรับ (ถ้าไม่มี conflict ค้าง ให้คงไว้) |

**Rollback:** ถ้า v2 มีปัญหาวิกฤต → แจ้งใน description v2 ให้กลับไปใช้ mod #1 (ยังไม่ unpublish จนกว่า v2 จะเสถียรจริง); เก็บ DLL v2 เวอร์ชันก่อนหน้าไว้เสมอ

## 5. การดูแลหลังปล่อย (game patch)

```text
เกมแพตช์ → extract_terms.py → plan_batches.py → แปล/รีวิว batch ใหม่ (protocol เดิม)
→ G1–G4 → smoke → bump version (patch/minor) → tags + Workshop update
```

- เนื้อหาใหม่เข้า protocol §4 ของ TRANSLATION_SYSTEM โดยอัตโนมัติ (มติล็อกแล้ว)
- รายงาน `translations/_changelog.md` + coverage จาก tool → ใช้ทั้ง GitHub release notes และ Workshop description

## 6. สิ่งที่ห้าม

- ห้ามอัปโหลด DLL ที่ยังไม่ผ่าน G6
- ห้ามใส่ลิงก์ donation/โฆษณาม็อดอื่น (ตามข้อกำหนด Workshop)
- ห้ามระบุจำนวน coverage ด้วยตัวเลขที่ไม่ได้มาจาก tool รอบล่าสุด
- ห้ามลบ/แก้ Workshop item ของ mod #1 ก่อน v2 ผ่าน R1
