# Phase 5 — QA Automation + Guards — Result (2026-09-20)

**Branch:** `feat/phase5-qa-automation` · **แผน:** `doc/history/2026-09-20-phase5-qa-automation-plan.md`

## สรุป milestone

| M | สิ่งที่ทำ | สถานะ | Commit |
|---|---|---|---|
| M1 | `tools/check_runtime_log.py` (G5 automation + flood guard) | ✅ self-test 3 fixtures + log จริงผ่าน | `86ba3ce` |
| M2 | `tools/ingest_non_i2.py --check/--self-test` (non-I2 sweep) | ✅ 704 entries ผ่าน (3 WARN known split) | `f23ad62` |
| M3 | `tools/release_check.py` (G6) + perf fix G4 + allowlist (triage) | ✅ self-test 4/4; dry-run PASS | `32f6d76`, `ef1e1c2`, `169ab67` |
| M4 | `tools/build_changelog.py` → `translations/_changelog.md` | ✅ idempotent + totals ตรง; ไฟล์ถูก gitignore (generate ตอน release) | `5714b9c` |
| M5 | อัปเดต QA_GATES/RELEASE_PLAN + รันชุดปิด Phase | ✅ | (commit นี้) |

## G4 triage (ปิดแล้ว — 2026-09-20)

- **อาการเดิม:** `check_font_collisions.py` บน corpus เต็มค้างนานเป็นชั่วโมง (Phase 3 รันแค่ fixture 9 คำ) → แก้ perf: crop เฉพาะ bbox ที่ทับ (ผลเท่าเดิม) + cache → 8,600 clusters ใน ~2 วิ (`32f6d76`)
- **ผลรันเต็ม:** FAIL 286/8,600 clusters
- **Triage (หลักฐาน `dump/triage/`):**
  - จัดกลุ่มรายคู่: **7 คู่เท่านั้น** — `F70B`(tone .low) × `0E43/0E44/0E42` (ใ/ไ/โ), `F70E` × `0E44/0E43/0E42`, `0E35`(สระอี) × `0E43` — รวม 309 pair-hits
  - ภาพ overlay ขยาย 8x (`dump/triage/shots/overlay_*.png`): ทุกเคสเป็น **"tail touch"** ระหว่าง glyph ข้างเคียง (หางวรรณยุกต์/สระแตะหางสระนำตัวถัดไป) — ไม่ใช่ mark ทับตัวอักษร (เทียบ anchor: variant ผิด `ปิ่` ดิบ = tone ทับสระบนจริง 23px solid ซึ่ง PUA แก้อยู่แล้ว)
  - ไม่มีคู่ไหนเป็น base-mark collision; ทั้งหมดเป็นผลของ TMP ไม่มี GPOS + mark advance=0 → **parity กับ mod #1** (KNOWLEDGE.md: corpus เดิมแค่ 88 clusters จึงไม่เคยเจอ)
- **ทางแก้:** pair-level detection + `tools/font/collision_allowlist.json` (7 คู่ + max px ต่อคู่; คู่ใหม่/เกิน max = แดง) — `169ab67`
- **ผลหลังแก้:** `--self-test` 4/4; รันเต็ม **0 unexpected collisions (suppressed 309 known-pair hits)** → G4 🟢
- ทางเลือกในอนาคตถ้าจะลดการแตะ: ปรับ shaper เลือก `.left` variant เมื่อตามด้วยสระนำ (ต้องทดลองกับ profile + G2 parity)

## ผลรันหลัง G4 เขียว (2026-09-20 15:2x)

- G6 dry-run `--skip-assets`: **PASS ทั้งหมด** (G1/G2/G3/G4 + deploy hash `7B1A69…` + version 3 จุด) — เหลือเฉพาะ assets ที่เป็นงาน Phase 6
- หมายเหตุ deploy hash: SDK ฝัง git commit ใน `InformationalVersion` → ลำดับที่ถูกคือ **build (G6) → deploy bin → รัน G6 ซ้ำ** (build ที่ HEAD เดิมให้ hash เดิม; reproducible verified)

## ชุด gate ปิด Phase (evidence: `dump/gates/20260920-150904-phase5/`)

| Gate | ผล |
|---|---|
| G1 build | ✅ Build succeeded, 0 warnings, `[G-03] build completeness OK (3 resource(s))` |
| G2 shaper parity | ✅ 100% parity 6,065 strings |
| G3 check_translations | ✅ blockers=0 across 5,345 |
| G3 glossary_check | ✅ flags=198 (info triage), fixable(auto)=0 |
| G3 non-I2 sweep | ✅ PASS (704 entries; WARN 3 known splits: Delete/Production/Trader) |
| G4 font collision | ✅ 0 unexpected / 8,600 clusters (suppressed 309 known tail-touch hits — allowlist 7 คู่) |
| G5 runtime log | ✅ PASS — required ครบ, forbidden=0, ไม่มี flood (`by-key 5345 | non-I2 704`) |
| G6 dry-run (`--skip-assets`) | ✅ PASS ทั้งหมด (build → deploy → rerun; เหลือ assets = Phase 6) |

## หมายเหตุ

- `tools/progress.py` ไม่มีในเรโป (แผนเดิมอ้างถึง) — G3 ใช้ `check_translations.py` + `glossary_check.py` + `ingest_non_i2.py --check` แทน (แก้ใน QA_GATES แล้ว)
- `translations/_changelog.md` ถูก gitignore แบบ `_progress.md` (generated) — generate ตอน release ตาม RELEASE_PLAN §2
- G6 flake ที่อาจเจอ: build หลัง deploy จะ hash ไม่ตรงเสมอถ้า HEAD เปลี่ยน → รัน G6 หลัง deploy เสมอ
