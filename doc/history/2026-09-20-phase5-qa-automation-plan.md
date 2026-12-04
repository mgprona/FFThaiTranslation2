# Phase 5 — QA Automation + Guards Implementation Plan

> **For agentic workers:** รันตามลำดับ M1 → M5; ทุกงาน commit หลัง gate เขียว. Steps ใช้ checkbox (`- [ ]`)

**Goal:** ปิดช่อง QA ที่ยังเป็น manual/ไม่มี — G5 อัตโนมัติ, G6 release gate, guard กันบั๊กซ้ำรอย (setter recursion flood / non-I2 self-map), changelog generator

**Architecture:** Python stdlib only, ตามแบบ tools เดิม (argparse, `ROOT = Path(__file__).parent.parent`, docstring มีรหัส gate). ตรวจจาก **ข้อมูลจริงในเรโป** ไม่ hardcode ตัวเลข. ทุก tool ต้องมี `--self-test` (fixture ในตัว) รันได้โดยไม่ต้องมีเกม/ไฟล์จริง

**Tech Stack:** Python 3.14 (stdlib), dotnet CLI (เรียกผ่าน subprocess ใน G6), MelonLoader Latest.log (อ่านเท่านั้น)

**Spec:** `doc/QA_GATES.md` (§1 gates, §3 log assertions) + `doc/RELEASE_PLAN.md` (§2 versioning, §3 checklist)

## Global Constraints

- รัน Python ด้วย `python -X utf8 ...` เสมอ (Thai/UTF-8 ใน PowerShell console เพี้ยน)
- ห้ามเพิ่ม dependency ใหม่ (stdlib เท่านั้น); ห้ามให้ tool เขียนทับ source/game files (อ่านเท่านั้น ยกเว้น changelog ที่เป็น output ของ generator)
- ตัวเลขคาดหวังคำนวณจาก `translations/*.json` + `translations/_non_i2.json` เสมอ (ห้าม hardcode)
- G5 forbidden patterns นับเฉพาะบรรทัดม็อด (prefix `[I2] [PREF] [LANG] [FONT] [DUMP] [EN?]` + stack trace ที่ระบุ `FFThaiTranslation2`) ตาม QA_GATES §3
- หลักฐาน auto gate → `dump/gates/<timestamp>/` (gitignored); สรุปผลลง commit message
- gate แดง = หยุด commit/รายงาน

---

### M1: `tools/check_runtime_log.py` (G5 automation)

**Files:**
- Create: `tools/check_runtime_log.py`

**Interfaces (CLI):**
- `--log PATH` (default: `C:\Program Files (x86)\Steam\steamapps\common\Farthest Frontier\Farthest Frontier (Mono)\MelonLoader\Latest.log`; ถ้าไม่พบ = exit 2 พร้อมข้อความ)
- `--self-test` : รัน fixture ในตัว (3 เคส) แล้ว exit 0/1 — ไม่แตะ log จริง
- exit code: 0 = ผ่าน, 1 = gate แดง, 2 = ใช้ tool ผิด/ไฟล์หาย

**นิยาม expected (คำนวณจาก data):**
- `by_key_expected` = จำนวน entry ที่ `th` ไม่ว่างใน `translations/*.json` (ข้ามไฟล์ขึ้นต้น `_`)
- `non_i2_expected` = `len(translations/_non_i2.json)`

**Session scoping:** เอาเฉพาะท่อนตั้งแต่ occurrence สุดท้ายของ `FF Thai Translation 2 v` ถึง EOF

**Required (ทุกข้อ ต้องเจอ):**
1. `[FONT] Extracted embedded Thai font`
2. `[FONT] Thai fallback added to {n} TMP fonts` โดย n > 0
3. `[I2] TOTAL by-key {N} | fallback {f} | expanded {e} | errors {r}` โดย N == by_key_expected และ r == 0
4. `[LANG] Thai toggle added`
5. `[PREF] Applied saved language` หรือ `[PREF] Last language:` อย่างใดอย่างหนึ่ง
6. `[OK] {n} by-key + {m} non-I2 translations` โดย n == by_key_expected และ m == non_i2_expected

**Forbidden (เจอ = แดง):**
- บรรทัดที่ขึ้นต้น prefix ม็อดและเข้า regex `Exception|\[ERROR\]|at FFThaiTranslation2\.`
- `LOCALIZATION TAG NOT FOUND`, `not ready after 30s`, `[I2] Required types not found`, `[I2] No source available`, `[FONT] No Thai font available`

**Flood guard (regression test ของ crash 2026-09-20):**
- นับบรรทัดที่ normalize แล้ว (ตัด timestamp) ซ้ำกันทุกบรรทัดใน session; ตัวไหนซ้ำ ≥ 100 ครั้ง = แดง พร้อมพิมพ์ตัวอย่างบรรทัดนั้น 5 ครั้งแรก
- เหตุผล: setter recursion ทำให้บรรทัด `[DIAG][N2] PageUp => PageUp` ซ้ำหลักพัน (incident 2026-09-20)

**Output:** พิมพ์ `[G5] PASS ...` / `[G5] FAIL ...`; เขียน JSON สรุป (`dump/gates/<auto-ts>/g5_result.json`) เสมอเมื่อรันกับ log จริง

- [ ] **Step 1: เขียน self-test ก่อน (แดง)**
  - fixture A (ผ่าน): ไฟล์ log สังเคราะห์มี required ครบ, by-key ตรง, ไม่มี forbidden, ไม่มีบรรทัดซ้ำ
  - fixture B (flood): required ครบ แต่มีบรรทัด `[I2] x` ซ้ำ 150 ครั้ง → ต้อง FAIL และต้องรายงาน flood (ไม่ใช่ required-missing)
  - fixture C (missing+forbidden): ไม่มี `[LANG] Thai toggle added` และมี `[I2] Required types not found` → FAIL 2 เหตุผล
  - รัน: `python -X utf8 tools/check_runtime_log.py --self-test` → คาดว่า FAIL (ยังไม่มี implementation) หรือ assert fixture B/C verdict ผิด
- [ ] **Step 2: implement จน self-test ผ่าน** — `python -X utf8 tools/check_runtime_log.py --self-test` → PASS
- [ ] **Step 3: รันกับ log จริง** — `python -X utf8 tools/check_runtime_log.py` → PASS (session ปัจจุบัน 13:17 ของ build `39BCE47…`); เก็บ evidence
- [ ] **Step 4: commit** `feat(tools): G5 runtime log checker + flood guard (self-test)`

---

### M2: non-I2 sweep guard (extend `tools/ingest_non_i2.py`)

**Files:**
- Modify: `tools/ingest_non_i2.py` (เพิ่ม `--check`; ไม่แตะ `--worklist`/`--merge`)

**Interfaces:**
- `python -X utf8 tools/ingest_non_i2.py --check` → exit 0/1; พิมพ์สรุปแต่ละ check เป็น `[non-I2] OK/FAIL ...`
- checks บน `translations/_non_i2.json`:
  1. `th` ไม่ว่างทุก entry
  2. `en != th` ทุก entry **ยกเว้น** allowlist คีย์บอร์ด (Alt, PageUp, …, รายการเดียวกับที่ใช้ตอน merge)
  3. ไม่มีคีย์ชนกับ EN ของ by-key (`translations/*.json` entry `en`) — กัน I2 ปนเข้า legacy (B-02)
  4. ไม่มีคีย์ชน glossary vocab/proper (`translations/_glossary.json`)
  5. ค่าไม่มี PUA (U+F700–F71A, U+F700+), เป็น NFC, และ `{}` placeholder เป็น subset ของ EN
  - หมายเหตุ: ข้อ 3–5 บางส่วนมีใน merge-path แล้ว — ต้อง refactor ให้ `--check` เรียกตัวเดียวกัน (ไม่ duplicate logic)
- self-test: สร้าง temp copy ที่ละเมิดทีละข้อ (2 เคสพอ: self-map ที่ไม่อยู่ allowlist, คีย์ชน glossary) → ต้อง FAIL; ไฟล์จริง → PASS

**ผลลัพธ์จริง ณ วันเขียนแผน:** `_non_i2.json` = 704 entries, I2 by-key = 5,345 — ถ้า `--check` วันนี้ FAIL ข้อ 3 (คีย์ซ้ำ EN กับ I2) ให้รายงานก่อนแก้ (ยังไม่มีหลักฐานว่าซ้ำหรือไม่)

- [ ] **Step 1: self-test แดง** (`--self-test`) — assert เคสละเมิดต้อง FAIL
- [ ] **Step 2: refactor checks ให้ใช้ร่วม + implement `--check`/`--self-test`** → PASS self-test
- [ ] **Step 3: รัน `--check` กับไฟล์จริง** → ต้อง PASS (ถ้า FAIL: หยุด รายงาน ห้ามแก้ data เงียบๆ)
- [ ] **Step 4: commit** `feat(tools): non-I2 sweep checks (self-map/glossary/I2-collision/PUA)`

---

### M3: `tools/release_check.py` (G6)

**Files:**
- Create: `tools/release_check.py`

**Interfaces:**
- `--build-output PATH` : ไฟล์ log ของ `dotnet build -c Release` (default: รัน build เองแล้วจับ output)
- `--mods-dir PATH` (default: game Mods path), `--skip-assets` : ใช้เฉพาะ dry-run ก่อน Phase 6 พร้อมพิมพ์เตือนชัดว่า "assets ยังไม่ตรวจ"
- `--self-test` : ทดสอบ version parser + hash compare ด้วย temp dirs
- ขั้นตอน (ตามลำดับ, fail ตัวไหนพิมพ์สาเหตุ):
  1. G1: `dotnet build -c Release` → ต้องมี `Build succeeded` + `0 Warning(s)` + `[G-03] OK` (ข้อความจาก csproj target)
  2. G2: `python -X utf8 tools/check_shaper_parity.py` exit 0
  3. G3: `check_translations.py` + `glossary_check.py` + `progress.py` exit 0 (coverage 100%)
  4. G4: `check_font_collisions.py` exit 0
  5. deploy hash: sha256(`bin/Release/FFThaiTranslation2.dll`) == sha256(`<mods-dir>/FFThaiTranslation2.dll`)
  6. version 3 จุดตรงกัน: csproj `<Version>` == `Plugin.cs` `MelonInfo(... "x.y.z" ...)` == `Plugin.cs` log literal `FF Thai Translation 2 vX.Y.Z`
  7. assets (ข้ามด้วย `--skip-assets`): `workshop/preview.png` (มีอยู่, 512×512), `workshop/DESCRIPTION_TH.md` + `DESCRIPTION_EN.md`, `workshop/screenshots/` ≥ 3 ไฟล์
- exit 0 = ผ่าน, 1 = แดง, 2 = ใช้ผิด

- [ ] **Step 1: self-test ก่อน (แดง)** — synthetic: csproj/MelonInfo/log ไม่ตรงกัน (แก้ฝั่งเดียว) ต้อง FAIL; temp DLL คู่ที่ hash ตรง ต้อง PASS
- [ ] **Step 2: implement จน `--self-test` PASS**
- [ ] **Step 3: รันจริง** `python -X utf8 tools/release_check.py --skip-assets` → คาด PASS (build/gates/hash/version); รันไม่ใส่ flag → คาด FAIL เฉพาะข้อ 7 (assets ยังไม่มี — เป็นงาน Phase 6) แล้วบันทึกผลตามจริง
- [ ] **Step 4: commit** `feat(tools): G6 release_check (gates+hash+version+assets)`

---

### M4: `tools/build_changelog.py` → `translations/_changelog.md` (generated)

**Files:**
- Create: `tools/build_changelog.py`
- Output (generated, committed): `translations/_changelog.md`

**Interfaces:**
- `python -X utf8 tools/build_changelog.py` → เขียน `translations/_changelog.md` (หัวไฟล์ระบุ "generated — ห้ามแก้มือ")
- เนื้อหา (deterministic จาก data ล้วน — ไม่ใส่ timestamp):
  - version จาก csproj + coverage (by-key/total, non-I2 count) ต่อหมวด (ชื่อไฟล์ → จำนวน key)
  - glossary version + จำนวน vocab/proper
  - นับจาก `translations/*.json` + `_non_i2.json` + `_glossary.json`
- **ไม่ใช้** git history/วันที่ (กัน non-deterministic — ถ้าต้องการวันที่ค่อยเพิ่มทีหลังตอน Phase 6)
- self-test: รัน 2 ครั้งเทียบ byte-identical + ตรวจว่าตัวเลขในไฟล์เท่ากับที่คำนวณสด

- [ ] **Step 1: self-test (idempotence + ตัวเลขตรง) แดงก่อน**
- [ ] **Step 2: implement → PASS; รัน generate จริง**
- [ ] **Step 3: commit** `feat(tools): changelog generator (translations/_changelog.md)`

---

### M5: ผูกเข้าเอกสาร + ปิด Phase 5

**Files:**
- Modify: `doc/QA_GATES.md` (§1: เติมคำสั่งจริงของ G5/G6 ให้ตรง tool; §5: evidence)
- Modify: `doc/RELEASE_PLAN.md` (§3 checklist: ระบุคำสั่ง exact)
- Create: `doc/history/2026-09-20-phase5-result.md` (ผลรันทุก tool + evidence + commit hashes)

- [ ] **Step 1: อัปเดต QA_GATES/RELEASE_PLAN** ให้คำสั่งตรงกับ tool จริง (รวม `--skip-assets` semantics)
- [ ] **Step 2: รันชุดปิด Phase:** G1 (build) + G2 + G3 + G4 + G5 (tool กับ Latest.log) → บันทึก evidence `dump/gates/<ts>/`
- [ ] **Step 3: เขียน `doc/history/2026-09-20-phase5-result.md`** + commit `docs(phase5): QA automation complete + results`

## Acceptance (จบ Phase 5)

- `check_runtime_log.py --self-test` ผ่าน; รันกับ Latest.log จริงผ่าน (รวม flood guard)
- `ingest_non_i2.py --check` ผ่านกับ `_non_i2.json` (704)
- `release_check.py --self-test` ผ่าน; รันจริงด้วย `--skip-assets` ผ่าน; ไม่ใส่ flag = แดงเฉพาะ assets (บันทึกไว้เป็นPhase 6)
- `build_changelog.py` idempotent + `translations/_changelog.md` committed
- G1–G5 เขียว; doc อัปเดต; ทุกอย่าง commit บน branch งาน (ไม่ใช่ main)
