# FONT_PIPELINE — FFThaiTranslation2

**สถานะ:** APPROVED (2026-09-19)
**หลักการ:** สร้าง pipeline ใหม่ทั้งหมด (โค้ด/โปรไฟล์/ชุดทดสอบ) แต่ใช้ *ความรู้* ที่พิสูจน์แล้วจาก mod #1 เป็นสมมติฐานตั้งต้น — ทุกค่าปรับต้องมีหลักฐานระดับพิกเซล ห้ามเดา

---

## 1. เป้าหมาย

- ฟอนต์ไทย 1 ไฟล์ (ฝังใน DLL) ที่วางสระ/วรรณยุกต์ถูกต้องบน TMP 2022.3 (ไม่มี GPOS/shaping) ผ่าน PUA substitution
- Pipeline reproducible: mapping + offsets เป็น data; build deterministic; ตรวจสอบได้อัตโนมัติ
- รองรับหลาย base font ผ่าน profile (เริ่มที่ Sarabun; Noto เป็น profile ที่สองเมื่อจำเป็น)

## 2. องค์ประกอบ

| ส่วน | ไฟล์ | หน้าที่ |
|---|---|---|
| Base font | `assets/Sarabun-*.ttf` + `assets/Sarabun-OFL.txt` | ฟอนต์ตั้งต้น (OFL) — asset ภายนอก ไม่ใช่ผลงานเรา; แนบ license เสมอ |
| Mapping/dataset | `tools/font/profile_sarabun.json` | 27 PUA glyphs + shift presets + derivation comment (สร้างใหม่ ไม่คัดไฟล์เดิม) |
| Font builder | `tools/build_pua_font.py` | FontTools: instantiate variable font, strip shaping tables, สร้าง PUA glyphs + default mark shifts |
| Collision gate | `tools/check_font_collisions.py` | ชุดทดสอบ combinatorial + วัด overlap pixels |
| Render sheets | `tools/render_sheets.py` | ภาพ preview ทุกกฎ + คำจริงจากคำแปล v2 |
| Shaper ref | `tools/shaper_ref.py` | Python reference ของ `ThaiTextShaper.cs` (parity gate) |

## 3. Mapping model (data schema)

```json
{
  "name": "sarabun",
  "font_in": "...", "font_out": "assets/thai_font.ttf",
  "variable": {"wght": 400},
  "shifts": {
    "default_shift_up": 0,
    "left_x": 0, "mark_x": 0, "low_y": 0, "desc_y": 0, "gap": 40
  },
  "pua": [["0xF710", "0x0E31", "left_x", 0]],
  "comment": "derivation ของทุกค่าที่ไม่ใช่ 0"
}
```

- `pua`: [PUA codepoint, source codepoint, dx, dy] — dx/dy เป็น int หรือชื่อ preset ใน `shifts`
- `default_shift_up` (ยกวรรณยุกต์ Unicode ปกติ): **ห้ามใช้ `--auto` เดี่ยวๆ** — derive จาก glyph ที่สูงสุดที่ใช้จริง (ี/ื) + gap − tone yMin แล้วยืนยันด้วย pixel test (บทเรียน mod #1: ค่าจาก ิ อย่างเดียวไม่พอ ทำให้ ี/ื ซ้อน)
- `desc_y`: ค่าเฉพาะฐานมีหางล่าง (ฎ/ฏ) ตามหลัก typography ของ base font
- ทุกค่าใน profile ต้องมี comment อ้าง derivation + หลักฐาน (ภาพ/sheet) — ค่าใหม่ที่ไม่มีหลักฐาน = ไม่รับ

## 4. Collision test v2 (สร้างใหม่ — exhaustive กว่าชุดเดิม)

- สร้างชุดทดสอบจาก combinatorics ที่มีความหมาย (ไม่ใช่ 88 เคสตายตัว):
  - ฐาน: พยัญชนะทุกตัวที่รับ mark + ฐานพิเศษ (ญ ฐ ฎ ฏ ฤ ฦ ฯ)
  - mark: วรรณยุกต์ 5 + สระบน 7 + สระล่าง 3 + ำ + ํ
  - รูปแบบ: เดี่ยว, base+upper, base+tone, base+upper+tone, base+lower, base+tone(+ำ/ํ), คำจริงจาก dictionary
- วิธีวัด (ตามบทเรียนที่พิสูจน์แล้ว): render 48px, padding ใหญ่กันการ clip ของ PUA ที่ถูกเลื่อน, paste mark ที่ตำแหน่ง advance ของ base, นับ overlap pixel — เกิน threshold = fail
- output: รายงาน + ภาพเคสที่ fail; เกณฑ์ผ่าน: **0 collision ที่ไม่รู้จัก** (unexpected)
- **Allowlist (2026-09-20):** คู่ glyph ที่รีวิวแล้วว่าเป็น "tail touch" ระหว่าง glyph ข้างเคียง (tone `.low` × สระนำ ไ/ใ/โ, สระอี × ใ) อยู่ใน `tools/font/collision_allowlist.json` พร้อม max px ต่อคู่ — เกิดจาก TMP ไม่มี GPOS + mark advance=0 (parity กับ mod #1). คู่ใหม่นอกลิสต์ หรือคู่เดิมที่เกิน max = gate แดง; หลักฐาน triage: `dump/triage/shots/overlay_*.png` + `doc/2026-09-20-phase5-result.md`
- runtime: corpus เต็ม 8,600 clusters ~2s (fast crop เฉพาะ bbox ที่ทับ + cache ตาม hash(font+corpus+allowlist))

## 5. Visual review (มนุษย์)

- `render_sheets.py` สร้าง sheet: ทุกกฎของ shaper (B-62..B-67), คำจริงสุ่มจากคำแปล v2, ประโยคยาว
- คุณตรวจ spot ตาม QA_GATES (ไม่ใช่ทุกครั้งของทุก commit — เฉพาะเมื่อแก้ font/profile)

## 6. Workflow

```text
1. python -X utf8 tools/build_pua_font.py --profile sarabun     # → assets/thai_font.ttf
2. python -X utf8 tools/check_font_collisions.py                # ต้อง 0 collision
3. python -X utf8 tools/render_sheets.py                        # → dump/font_test/ (มนุษย์ตรวจ)
4. python -X utf8 tools/check_shaper_parity.py                  # shaper C# ↔ Python 100%
5. dotnet build -c Release                                      # ฝัง font เข้า DLL (build completeness gate)
6. In-game smoke (QA_GATES G5)
```

## 7. ข้อจำกัด

- Strip `GSUB/GPOS/GDEF/...` ทุกตัว — TMP เรนเดอร์ระดับ codepoint ไม่มี shaping
- ห้ามใช้ asset/โลโก้/ฟอนต์ของเกม; เฉพาะ OFL (Sarabun) หรือฟอนต์ที่แจกฟรีและแนบ license ได้
- **ตัดสินแล้ว: commit binary `assets/thai_font.ttf`** เมื่อสร้างครั้งแรก (precedent: mod #1 commit ฟอนต์ไว้) — G1 ต้องเขียวจาก clean checkout โดยไม่ต้องมี fontTools; `build_pua_font.py` รันเฉพาะเมื่อแก้ profile แล้ว commit ทับ (profile ยังเป็น source of truth สำหรับ regenerate)
- ขนาดฟอนต์ต้องไม่ทำให้ DLL บวมเกินจำเป็น (~หลักร้อย KB ยอมรับได้)
