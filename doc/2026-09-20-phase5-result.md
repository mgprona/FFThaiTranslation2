# Phase 5 — QA Automation + Guards — Result (2026-09-20)

**Branch:** `feat/phase5-qa-automation` · **แผน:** `doc/2026-09-20-phase5-qa-automation-plan.md`

## สรุป milestone

| M | สิ่งที่ทำ | สถานะ | Commit |
|---|---|---|---|
| M1 | `tools/check_runtime_log.py` (G5 automation + flood guard) | ✅ self-test 3 fixtures + log จริงผ่าน | `86ba3ce` |
| M2 | `tools/ingest_non_i2.py --check/--self-test` (non-I2 sweep) | ✅ 704 entries ผ่าน (3 WARN known split) | `f23ad62` |
| M3 | `tools/release_check.py` (G6) + perf fix G4 | ✅ self-test 4/4; dry-run เหลือ G4 (known red) | `32f6d76`, `ef1e1c2` |
| M4 | `tools/build_changelog.py` → `translations/_changelog.md` | ✅ idempotent + totals ตรง; ไฟล์ถูก gitignore (generate ตอน release) | `5714b9c` |
| M5 | อัปเดต QA_GATES/RELEASE_PLAN + รันชุดปิด Phase | ✅ | (commit นี้) |

## G4 discovery (known red — ต้อง triage ต่อ)

- **อาการ:** `check_font_collisions.py` บน corpus เต็มค้างนานเป็นชั่วโมง (เดิม Phase 3 รันแค่ fixture 9 คำ)
- **Root cause:** `render_lib.overlap_pixels` สร้าง canvas ขนาดเต็มข้อความต่อ glyph แล้วเทียบทุกคู่ O(n²) บน canvas ใหญ่
- **แก้:** crop เฉพาะช่วง bounding box ที่ทับกันต่อคู่ — พิกเซลนอกช่วงทับมี mask เป็น 0 อยู่แล้ว ผลเท่าเดิม (verify old-vs-new 60 ตัวอย่าง verdict ตรงกัน); เพิ่ม cache ตาม hash(font+corpus) + progress
- **ผลหลังแก้:** corpus 8,600 clusters ใช้เวลา ~2s
- **ผล gate:** **FAIL 286/8,600 clusters** (collision 5–28px) — ตัวอย่างส่วนใหญ่มี PUA ปน (F70A/F70B/F70E)
  หลักฐาน: `dump/gates/20260920-142220-font-collision/` (report.txt + PNG)
- **สถานะ:** known-red, ได้รับอนุมัติจากผู้ใช้ให้ commit ไว้ก่อน (waiver บันทึกใน commit `32f6d76`/`ef1e1c2`); รอ triage: defect ของฟอนต์/shaper profile หรือ overlap ที่ยอมรับได้

## ชุด gate ปิด Phase (evidence: `dump/gates/20260920-150904-phase5/`)

| Gate | ผล |
|---|---|
| G1 build | ✅ Build succeeded, 0 warnings, `[G-03] build completeness OK (3 resource(s))` |
| G2 shaper parity | ✅ 100% parity 6,065 strings |
| G3 check_translations | ✅ blockers=0 across 5,345 |
| G3 glossary_check | ✅ flags=198 (info triage), fixable(auto)=0 |
| G3 non-I2 sweep | ✅ PASS (704 entries; WARN 3 known splits: Delete/Production/Trader) |
| G4 font collision | ❌ known red 286/8,600 (ดูด้านบน) |
| G5 runtime log | ✅ PASS — required ครบ, forbidden=0, ไม่มี flood (`by-key 5345 | non-I2 704`) |
| G6 dry-run (`--skip-assets`) | ❌ เฉพาะ G4 + deploy hash — hash ต่างเพราะ SDK ฝัง git commit (`0.3.0+693fbc7` vs `0.3.0+5714b9c`); release flow = build → deploy → G6 |

## หมายเหตุ

- `tools/progress.py` ไม่มีในเรโป (แผนเดิมอ้างถึง) — G3 ใช้ `check_translations.py` + `glossary_check.py` + `ingest_non_i2.py --check` แทน (แก้ใน QA_GATES แล้ว)
- `translations/_changelog.md` ถูก gitignore แบบ `_progress.md` (generated) — generate ตอน release ตาม RELEASE_PLAN §2
- G6 flake ที่อาจเจอ: build หลัง deploy จะ hash ไม่ตรงเสมอถ้า HEAD เปลี่ยน → รัน G6 หลัง deploy เสมอ
