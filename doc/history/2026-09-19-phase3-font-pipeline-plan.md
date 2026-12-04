# Phase 3 — Font Pipeline Implementation Plan

> **For agentic workers:** รันตามลำดับ Task 1 → 5; commit ทุก task (gate เขียวก่อน commit)
> **อ้างอิง:** `doc/FONT_PIPELINE.md` (APPROVED), `doc/QA_GATES.md`, `doc/BEHAVIOR_SPEC.md` B-51..B-70, `doc/KNOWLEDGE.md` ของ mod #1 (mod #1 repo — reference-only)

**Goal:** ฟอนต์ไทย PUA 27 glyphs (U+F700–F71A) สร้างจาก Sarabun (OFL) ผ่าน pipeline reproducible; G4 = 0 collision; ฝังใน DLL; ในเกมแสดงไทยถูกตำแหน่ง ไม่เป็น tofu

**Architecture:** `profile_sarabun.json` (data: 27 mappings + shift presets) → `build_pua_font.py` (FontTools: strip shaping tables → สำเนา PUA แบบ shifted **ก่อน**ยก default tones → deterministic save) → `assets/thai_font.ttf` → embed ใน DLL → `FontService.ExtractBundledFont()` แตกไฟล์ไป `_FFThai2Cache`

**Tech Stack:** Python 3.14 (`python -X utf8`), fontTools 4.63.0, Pillow 12.3.0 (ไม่มี numpy — PIL ล้วน), C# net472

**Spec:** `doc/FONT_PIPELINE.md`

## Global Constraints

- **ห้ามคัดโค้ด/ไฟล์ mod #1** — ใช้เป็น hypothesis/archaeology เท่านั้น; ทุกค่าที่ไม่ใช่ 0 ใน profile ต้องมี derivation comment + หลักฐาน pixel ของเราเอง (B-70: ห้าม "optimize" โดยไม่มีหลักฐาน)
- ค่าคงที่ pixel test: `SIZE=48`, `PAD=200`, `OVERLAP_TOLERANCE=4px` (hypothesis — เปลี่ยนได้เฉพาะเมื่อมีหลักฐาน pixel บันทึกใน commit)
- `--auto` ใช้ **max ของ upper vowel set (ี U+0E35 / ื U+0E37)** yMax + gap − tone (่ U+0E48) yMin (ไม่ใช้ ิ ตัวเดียว — mod#1 ได้ 247 ซึ่งไม่พอสำหรับ ี/ื)
- การวาง mark ใน render test: `dx = base advance` (ไม่ใช่ cumulative pen) + `PAD=200` กัน clip PUA ที่ shift ซ้าย
- Deterministic: fix `head.created/modified` + พิมพ์ fontTools version ใน build log; build ซ้ำ → sha256 ตรง
- Commit `assets/thai_font.ttf` เฉพาะตัวที่ G4 เขียว (T1 เป็น WIP ได้ — T2 regenerate แล้ว commit ทับ)
- Corpus G4/Sheets = คำเสี่ยงตาม QA_GATES §4 + fixture ปัจจุบัน (9 คำ) + edge cases ของ G2; **ห้ามรันเงียบบน corpus ว่าง** (ต้อง error ถ้าได้ corpus น้อยกว่าขั้นต่ำ); Phase 4 จะขยาย
- เคส `ฎ/ฏ + สระล่าง (ุ ู ฺ)` ต้องอยู่ใน corpus G4 — ค่า `desc_y` (F718-9) และ `low_y` ตัดสินด้วย pixel test เท่านั้น (อย่ารับ -316 หรือ -400 ก่อนมีหลักฐาน)
- Gate แดง = หยุด; commit conventional style; version string 3 จุดต้องตรงกัน (B-88)
- Python: `python -X utf8` เสมอ; ไฟล์ที่มีไทยสร้างด้วยเครื่องมือแก้ไขไฟล์เท่านั้น
- ตั้งใจเว้น: profile Noto, `check_runtime_log.py`, คำแปลจริง (Phase 4) — G5 เต็มรูปแบบ (non-I2) หลัง Phase 4

---

### Task 1: Assets + PUA font builder

**Files:**
- Create: `assets/Sarabun-Regular.ttf` (base font OFL — ดาวน์โหลดสด)
- Create: `assets/Sarabun-OFL.txt`
- Create: `tools/font/profile_sarabun.json`
- Create: `tools/build_pua_font.py`

**Interfaces:**
- Produces: `assets/thai_font.ttf` (output ของ build) — resource ที่ T4 embed ด้วย LogicalName `FFThaiTranslation2.thai_font.ttf`
- Produces: `profile_sarabun.json` schema `{name, font_in, font_out, variable, shift{default_shift_up, mark_x, left_x, low_y, desc_y, gap}, pua[[pua_hex, src_hex, dx, dy], ...], comment}`

**Steps:**
- [ ] ดาวน์โหลด `https://raw.githubusercontent.com/google/fonts/main/ofl/sarabun/Sarabun-Regular.ttf` + `OFL.txt` → `assets/`; **วัดจริง**: size + sha256 + ยืนยัน license OFL ในไฟล์ (บันทึกใน commit message; ไม่เชื่อตัวเลขที่อ้างล่วงหน้า)
- [ ] เขียน `profile_sarabun.json` (ไฟล์ใหม่ทั้งหมด): 27 mappings ตาม B-69 mapping (F700←0E10, F701-4←0E34-7 left, F705-9←0E48-C left+low, F70A-E←0E48-C low, F70F←0E0D, F710←0E31, F711←0E4D, F712←0E47, F713-7←0E48-C left+default_shift_up, F718-A←0E38-A low/desc) + shift hypothesis (default_shift_up=303, left_x=-110, mark_x=0, low_y=0, desc_y=-316, gap=40, F707/F708=-192, F710=-240, F711=-220, F700=-460, F70F=-130) พร้อม comment derivation ของทุกค่าที่ไม่ใช่ 0
- [ ] เขียน `build_pua_font.py` (ใหม่): โหลด TTF → instantiate ถ้ามี `fvar` (guard `if "fvar" in font`) → `--auto` คำนวณ `default_shift_up` จาก max(ี/ื) → สร้าง 27 PUA เป็น deepcopy shifted **ก่อน** → shift default tones U+0E48-4C (mark_x, default_shift_up) + lower vowels mark_x → strip GSUB/GPOS/GDEF/fvar/gvar/avar/STAT/MVAR/DSIG/… → fix head timestamps → save
- [ ] Self-check ในสคริปต์: exit 1 ถ้าเพิ่ม PUA ไม่ครบ 27 หรือ cmap ขาดตัวใด; พิมพ์ fontTools version + upm
- [ ] รัน build: `python -X utf8 tools/build_pua_font.py --profile sarabun --auto` → 27/27, cmap F700-F71A ครบ, size ~68–100 KB
- [ ] Determinism: รัน build 2 รอบ → `Get-FileHash` sha256 ตรงกัน
- [ ] Commit: `feat: phase-3 PUA font pipeline — assets + profile + builder (WIP font pending G4)`

### Task 2: G4 — exhaustive collision gate

**Files:**
- Create: `tools/font/render_lib.py`
- Create: `tools/check_font_collisions.py`

**Interfaces:**
- Consumes: `tools/shaper_ref.py` (`adjust`), `assets/thai_font.ttf`
- Produces: `render_lib.render_cluster(font_path, shaped_text, size=48) -> overlap_count` (PIL only: mask/advance ต่อ glyph, วางด้วย base advance, `ImageChops.multiply` + นับ pixel > tolerance)
- Produces: exit code 0 = 0 collision; report + ภาพเคส fail → `dump/gates/<ts>/font_collision/`

**Steps:**
- [ ] เขียน `render_lib.py`: cache mask ต่อ glyph, `PAD=200`, วาง mark ที่ `dx = base advance`; กำหนด `SIZE=48`, `OVERLAP_TOLERANCE=4` เป็น module constant + comment ว่าเปลี่ยนได้เฉพาะมีหลักฐาน
- [ ] เขียน `check_font_collisions.py`: สร้าง corpus combinatorial ตาม spec §4 — ฐานทุกตัวที่รับ mark (0E01-0E2E) + พิเศษ (ญ ฐ ฎ ฏ ฤ ฦ ฯ) × รูปแบบ เดี่ยว/base+upper/base+tone/base+upper+tone/base+lower/base+tone(+ำ/ํ) + คำเสี่ยง QA_GATES §4 (น้ำ 2 แบบ, ป้ำ, ป่ำ, ญุ, ฐุ, เปิด, ได้) + fixture + edge cases G2; shaped ผ่าน `shaper_ref.adjust`; guard corpus ขั้นต่ำ (error ถ้า < 100 เคส)
- [ ] Negative test: รันกับ `assets/Sarabun-Regular.ttf` (ยังไม่ PUA) → ต้อง FAIL (พิสูจน์ gate ไม่ vacuous)
- [ ] Tuning loop: รันกับ `assets/thai_font.ttf`, แก้ค่า profile เฉพาะที่มีหลักฐาน pixel (ภาพ + ตัวเลข overlap) → rebuild → จน **0 collision**
- [ ] Commit: `feat: G4 exhaustive font collision gate — 0 collisions on sarabun (evidence: ...)`

### Task 3: Render sheets + visual checkpoint

**Files:**
- Create: `tools/render_sheets.py`

**Interfaces:**
- Consumes: `render_lib` (ถ้าเหมาะ — ถ้าไม่ ใช้ PIL ตรงๆ ใน sheet), `translations/00_fixture_ui.json`, `translations/_non_i2.json`
- Produces: PNG sheets → `dump/font_test/`

**Steps:**
- [ ] เขียน `render_sheets.py`: ทุกกฎ B-62..B-67, คำเสี่ยง QA_GATES §4, คำจาก fixture + `_non_i2.json`, ประโยคยาว; ระบุ label กำกับแต่ละบรรทัด; fail ถ้า corpus ว่าง
- [ ] รัน → `dump/font_test/`
- [ ] **หยุด — ให้ผู้ใช้ตรวจ spot** (spec §5); ไม่ผ่าน → tune + กลับไป G4
- [ ] Commit: `test: font render sheets for visual QA`

### Task 4: Embed font + G1/G2

**Files:**
- Modify: `FFThaiTranslation2.csproj` (embed resource + G-03 argv + comment; version 0.3.0)
- Modify: `tools/check_embedded.py` (sfnt magic สำหรับ `.ttf`)
- Modify: `src/Typography/FontService.cs:34` (ข้อความ B-52 ลบ "Phase 3 pending")
- Modify: `src/Plugin.cs:8,19` (MelonInfo + log version 0.3.0)

**Steps:**
- [ ] csproj: `<EmbeddedResource Include="assets\thai_font.ttf" LogicalName="FFThaiTranslation2.thai_font.ttf" />`; `check_embedded.py translations_by_key.json translations\_non_i2.json assets\thai_font.ttf`; version 0.3.0 ทุก field
- [ ] `check_embedded.py`: เพิ่ม validate `.ttf` = non-empty + 4-byte magic (`\x00\x01\x00\x00`/`OTTO`/`true`) → print FAILED + exit 1 ถ้าพัง
- [ ] แก้ข้อความ FontService + version ใน Plugin (3 จุด: csproj / MelonInfo / log)
- [ ] G1: `dotnet build -c Release` → 0 warnings/errors + `[G-03] build completeness OK (3 resource(s))`
- [ ] G2: `python -X utf8 tools/check_shaper_parity.py` → 100% parity
- [ ] Commit: `feat: embed PUA font + version 0.3.0 (G1 0 warnings, G-03 3 resources, G2 100%)`

### Task 5: In-game smoke (G5) + result doc

**Steps:**
- [ ] Pre-flight: ยืนยัน `Mods\FFThaiTranslation.dll` (mod #1) ไม่มี; **ยืนยันภาษาในเกมยังเป็นไทย** (persist จาก Phase 2 — ถ้าเด้งอังกฤษจะดูเหมือนฟอนต์พัง เพราะ Garuda fallback ไม่ใช่ tofu)
- [ ] Deploy: copy `bin\Release\FFThaiTranslation2.dll` → `Mods\`; `Get-FileHash` ตรงกัน
- [ ] เปิดเกม Mono build ผ่าน Steam UI; ไปหน้า Settings → Language; screenshot ไทย (จาก fixture) — ไม่ tofu/ไม่ลอย/ไม่ทับ
- [ ] ตรวจ log: ต้องมี `[FONT] Extracted embedded Thai font to ...`, `[FONT] Thai fallback added to N TMP fonts` (N>0), `[I2] TOTAL by-key 9`; ต้องไม่มี forbidden ตาม QA_GATES §3
- [ ] เก็บหลักฐาน `dump/gates/<ts>/` (gitignored) + เขียน `doc/history/2026-09-19-phase3-font-pipeline.md` (ผล, hashes, log excerpt, screenshot refs)
- [ ] Commit: `docs: phase-3 font pipeline verified in game (G4 0 collisions, G1/G2 green)`

## Acceptance (จบ Phase 3)

- G4 = 0 collision บน corpus exhaustive + negative test ผ่าน
- G1 เขียวจาก clean checkout + `[G-03] OK (3 resources)`; G2 100%
- In-game: ไทยแสดงด้วยฟอนต์ embedded (log ยืนยัน) ไม่ tofu/ไม่วางผิดตำแหน่งในคำเสี่ยง
- `assets/thai_font.ttf` ที่ commit = ตัวที่ผ่าน G4 (build ซ้ำ deterministic); base font + license อยู่ใน `assets/`
