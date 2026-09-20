# QA_GATES — FFThaiTranslation2

**สถานะ:** APPROVED (2026-09-19)
**หลักการ:** gate ต้องรันด้วยคำสั่งเดียวและตัดสินแบบ deterministic; คนตรวจเฉพาะ visual (ระบุชัด); **gate แดง = หยุด** — ห้าม commit/release จนกว่าจะเขียว; หลักฐานทุกครั้งถูกเก็บ

---

## 1. Gates

| ID | ชื่อ | คำสั่ง | เกณฑ์ผ่าน | ใช้เมื่อ |
|---|---|---|---|---|
| **G1** | Build + completeness | `dotnet build -c Release` | 0 errors; target ตรวจว่าข้อมูล/ฟอนต์ที่ฝังไม่ว่าง (G-03) | ทุก build |
| **G2** | Shaper parity | `python -X utf8 tools/check_shaper_parity.py` | 100% byte-for-byte บน corpus: by-key + non-I2 + edge cases | commit ที่แตะ shaper/ฟอนต์/ข้อมูล by-key |
| **G3** | Translation QA | `python -X utf8 tools/check_translations.py`, `glossary_check.py`, `ingest_non_i2.py --check` | blockers = 0; glossary flags triaged; non-I2 sweep ผ่าน | commit ที่แตะ `translations/` |
| **G4** | Font collision | `python -X utf8 tools/check_font_collisions.py` | 0 collision | commit ที่แตะฟอนต์/profile |
| **G5** | Runtime smoke | checklist §4 + `python -X utf8 tools/check_runtime_log.py` | log ครบ/จำนวนตรง/ไม่มีข้อความต้องห้าม; ภาพ UI ถูกต้อง | ทุก milestone (Phase 2+) และก่อน release |
| **G6** | Release | `python -X utf8 tools/release_check.py` | G1–G4 + deploy hash ตรง + version 3 จุดตรง + workshop assets ครบ | ก่อน tag/อัปโหลด |

## 2. Trigger matrix (เปลี่ยนอะไร → รันอะไร)

| สิ่งที่แก้ | G1 | G2 | G3 | G4 | G5 | G6 |
|---|---|---|---|---|---|---|
| โค้ด runtime (ไม่แตะ shaper) | ✔ | — | — | — | milestone | — |
| `ThaiTextShaper.cs` / `shaper_ref.py` | ✔ | ✔ | — | — | milestone | — |
| ฟอนต์ / profile | ✔ | ✔ | — | ✔ | milestone | — |
| `translations/**`, `_non_i2.json`, glossary | ✔ | ✔ (ข้อมูลที่ shaper เห็น) | ✔ | — | — | — |
| เอกสารเท่านั้น | — | — | — | — | — | — |
| ก่อน tag/อัปโหลด | ✔ | ✔ | ✔ | ✔ | ✔ | ✔ |

## 3. Runtime log assertions (`check_runtime_log.py`)

อ่าน `MelonLoader\Latest.log` ของรอบ smoke:

**ต้องมี (บังคับ):**
- `[I2] TOTAL by-key {N}` — N ต้องเท่ากับจำนวน key ที่ฝังจริง (เทียบจาก build artifact ไม่ hardcode ในเอกสาร)
- `[LANG] Thai toggle added`
- `[FONT] Thai fallback added to {n} TMP fonts` (n > 0)
- `[PREF] Applied saved language` (เมื่อมีค่า saved) หรือ `[PREF] Last language: (none)`

**ต้องไม่มี (forbidden):**
- `Exception`/`[ERROR]`/stack trace — **นับเฉพาะบรรทัดของม็อด** (ขึ้นต้นด้วย prefix `[I2] [PREF] [LANG] [FONT] [DUMP] [EN?]`) และ stack trace ที่ระบุ `FFThaiTranslation2`; log ของเกม/MelonLoader ไม่นับ
- `LOCALIZATION TAG NOT FOUND`
- `not ready after 30s`
- `[I2] Required types not found`, `[I2] No source available`
- `[FONT] No Thai font available`

**Flood guard (เพิ่ม 2026-09-20):** บรรทัด (normalize ตัด timestamp) ที่ซ้ำ ≥ 100 ครั้งใน session = แดง — regression test ของ crash 2026-09-20 (TMP setter เรียกซ้ำไม่จำกัด)

> เกณฑ์จำนวนเป็นค่าที่ tool เทียบกับ data จริง ไม่ใช่ตัวเลขตายตัวในเอกสาร (บทเรียน G-04)

## 4. In-game smoke checklist (มนุษย์ + AI ช่วยดูภาพ)

ทำเมื่อ: ทุก milestone ของ Phase 2+ และก่อน release

1. **ติดตั้ง:** ถอน mod #1 ออกจาก `Mods\` ก่อน (hard rule) → วาง DLL v2 → เข้าเกมผ่าน Steam
2. **Language UI:** Settings → Language → เห็น "ไทย"; คลิกแล้วติ๊กถูกย้ายมา; native toggle ถูกปิดติ๊ก
3. **Start screen:** สลับภาษาจาก dropdown ได้; ค่า persist หลัง restart
4. **Typography:** ไล่ดูคำเสี่ยง (ระบุ codepoint กันสับสน): `น้ำ` (U+0E33 ก่อน U+0E49) / `น้ำ` (U+0E49 ก่อน U+0E33), `ป้ำ`, `ป่ำ`, `ญุ`, `ฐุ`, คำยาว, tooltip สร้างเมือง, ชื่อไอเทม (non-I2)
5. **เนื้อหา:** สุ่ม 5-10 หน้าจอ (เมนู, ตั้งค่า, สร้างเมือง, บทเรียน) — ไม่มีข้อความอังกฤษหลุดในจุดที่แปลแล้ว, ไม่มีช่องว่าง/แท็กแสดงเป็นข้อความ
6. **Log:** G5 assertions ผ่านทั้งหมด
7. **บันทึกหลักฐาน:** ภาพหน้าจอ + log excerpt → `doc/releases/vX.Y.Z.md` (release, committed) และ `dump/gates/<timestamp>/` (หลักฐานดิบ, gitignored)

## 5. หลักฐาน (evidence)

- Auto gates: เขียนผลลง `dump/gates/<timestamp>/` (gitignored)
- Release: สรุปผล + hash + log excerpts เก็บใน `doc/releases/vX.Y.Z.md` (committed)
- ทุก commit message ที่อ้าง gate เขียว ให้ระบุ gate + ผล (เช่น `G3 blockers=0`)

## 6. นโยบาย waiver

- gate ไหนไม่ผ่านแล้วจำเป็นต้อง commit/release: **ต้องได้รับอนุมัติจากผู้ใช้** และบันทึกเหตุผลใน commit message (`waiver: G4 pending font profile final`) — ห้ามยกเว้นเงียบๆ
- ข้อยกเว้นที่รู้อยู่แล้ว (known-legit) ต้องอยู่ในรายการที่ tool ประกาศอย่างชัดเจนเท่านั้น (เช่น flag ทางภาษาแบบ `ผู้ตั้งถิ่นฐาน` — จะนิยามใหม่ใน v2 ตามผลรีวิว ไม่คัดลอกของเดิม)
