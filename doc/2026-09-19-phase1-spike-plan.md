# Phase 1 — Skeleton Spike Implementation Plan

> **For agentic workers:** รันตามลำดับ Task 1 → 2 → 3; commit ทุก task (gate เขียวก่อน commit)
> **อ้างอิง:** `doc/BEHAVIOR_SPEC.md`, `doc/ARCHITECTURE.md`, review 2026-09-19 (Desktop) — แผนนี้แก้บั๊ก 5 จุดที่พบในรีวิวแล้ว

**Goal:** mod v2 ขึ้นในเกมจริงและ inject คำไทย 1 คำเข้า I2 สำเร็จ — เกณฑ์ผ่าน: log `[I2] TOTAL by-key 1 | fallback 0 | expanded {e} | errors 0`

**Architecture:** `Plugin` (composition root) → `ModLog` (logger เดียว) → `GameBridge` (reflection จุดเดียว, null-safe) → `I2Injector` (coroutine readiness → stability → ensure Thai → inject 1 term → totals log)

**Tech Stack:** C# net472, MelonLoader 0.7.0 (`MelonLoader\net35` refs), UnityEngine.CoreModule, Python 3.14

## Global Constraints

- net472; refs `Private=false` ทุกตัว (ADR-5); ไม่มี `[HarmonyPatch]` attribute ใน assembly (ADR-3)
- Version `0.1.0` 3 จุดตรง: csproj / MelonInfo / log (B-88)
- Identity: assembly `FFThaiTranslation2`, MelonInfo `FF Thai Translation 2`
- **ห้าม deploy ถ้า `Mods\FFThaiTranslation.dll` (mod #1) ยังอยู่** — ย้ายไป `Mods_disabled\` ก่อน (ไม่ลบ)
- Python: `python -X utf8` เสมอ; ไฟล์ที่มีไทยสร้างด้วยเครื่องมือแก้ไขไฟล์เท่านั้น
- Gate ก่อน commit: G1 (build 0 errors) + partial G5 (หลักฐาน log จากเกมจริง)

**ตั้งใจเว้น (Phase 2):** term ทั้งหมด + chunk 500/frame (B-24) + watcher (B-11) + prefs/toggle/font/dumper/LanguageState (B-29, B-31..B-58, B-79..B-82)

## การแก้จากรีวิว (บั๊ก 5 จุด)

1. `ManagedDir` ต้องเป็น `$(GameDir)\Farthest Frontier_Data\Managed` (รีวิวเขียน `Farthest Frontier (Mono)_Data` — path ไม่มีจริง; ทดสอบแล้ว)
2. เพิ่ม `<Compile Remove="tools\**\*" />` (กัน parity harness หลุดเข้า mod build ใน Phase 2)
3. Self-check ของ `check_embedded.py` ต้องทดสอบ fail path ด้วยไฟล์ว่างจริง (ไม่ใช่ไฟล์ `.py`)
4. Spike data ใช้ embedded `spike_test.txt` (ไม่เพิ่ม TranslationStore/`_spike.json` — ลดชิ้นส่วน; store จริงทำ Phase 2)
5. `I2Injector.Run` เพิ่ม `catch` + log (B-09) และ log term ที่ถูกเขียนทับเพื่อ debug

---

### Task 1: G-03 checker seed

**Files:** Create: `tools/check_embedded.py`

- [x] เขียนสคริปต์: fail เมื่อไฟล์หาย/ว่าง/JSON พัง (รับ path เป็น argv)
- [x] Self-check: ไฟล์ว่างจริง → FAILED + exit 1; `.gitignore` → OK + exit 0
- [x] Commit: `chore: add G-03 build-completeness checker seed`

### Task 2: csproj + spike code

**Files:**
- Create: `FFThaiTranslation2.csproj` (ManagedDir แก้แล้ว + Compile Remove tools + embed spike_test.txt + target `VerifyEmbeddedResources`)
- Create: `src/Localization/spike_test.txt` (`ทดสอบ`)
- Create: `src/Core/ModLog.cs`, `src/Core/GameBridge.cs`, `src/Localization/I2Injector.cs`, `src/Plugin.cs`

- [x] เขียนไฟล์ทั้งหมด (โค้ดตามแผนรีวิว + แก้ข้อ 1/2/5 และ catch)
- [x] G1: `dotnet build -c Release` → 0 errors + `[G-03] build completeness OK (1 resource(s))`
- [x] Commit: `feat: phase1 skeleton spike (csproj + ModLog/GameBridge/I2Injector/Plugin)`

### Task 3: In-game verification (partial G5)

- [x] Pre-flight: ถ้า `Mods\FFThaiTranslation.dll` มีอยู่ → ย้ายไป `Mods_disabled\` (เก็บบันทึกการย้าย)
- [x] Deploy: copy `bin\Release\FFThaiTranslation2.dll` → `Mods\`; `Get-FileHash` ต้องตรงกัน
- [x] เปิดเกมผ่าน Steam → ถึงหน้าเมนู (screenshot เป็นหลักฐาน)
- [x] ปิดเกม → ตรวจ `MelonLoader\Latest.log`:
  - ต้องมี: `[I2] sources ready — {N} terms across {n} source(s)` (N>0), `source 0: ... by-key 1 ...`, **`[I2] TOTAL by-key 1 | fallback 0 | ... | errors 0`**
  - ต้องไม่มี: `Required types not found`, `No source available`, `not ready after 30s`, `term error`, `Manual add failed`, `AddLanguage threw`, `LOCALIZATION TAG NOT FOUND`, stack trace ที่ระบุ `FFThaiTranslation2`
- [x] เก็บหลักฐาน (log excerpt + screenshot) → `dump/gates/<timestamp>/`
- [x] Commit: `feat: phase1 spike verified in game — TOTAL by-key 1, forbidden logs 0`

## Acceptance (จบ Phase 1)

- G1 เขียวจาก clean checkout (`dotnet build -c Release`)
- Log ยืนยันการ inject 1 คำสำเร็จในเกมจริง
- Mod #1 ถูกย้ายออกจาก `Mods\` อย่างปลอดภัย (ไม่ลบ) และบันทึกไว้
- หมายเหตุ: ข้อความไทยจะยังเป็น tofu เพราะยังไม่มี FontService (Phase 3) — การยอมรับอิง log

---

## ผลการดำเนินการ (2026-09-19) — ผ่าน

- **G1:** `dotnet build -c Release` → Build succeeded, 0 warnings, 0 errors; `[G-03] build completeness OK (1 resource(s))`
- **Deploy:** `bin\Release\FFThaiTranslation2.dll` hash `A4FF6110...9EF5A3` ตรงกับไฟล์ใน `Mods\`
- **In-game (partial G5):** รัน Mono build exe ตรง → log:
  - `[I2] sources ready — 5988 terms across 1 source(s)`
  - `[I2] spike overwrote term 'ACH001_DESC'`
  - `[I2] source 0: Thai @ 15 | terms 5988 | expanded 0 | by-key 1 | fallback 0`
  - `[I2] TOTAL by-key 1 | fallback 0 | expanded 0 | errors 0`
- **Forbidden logs:** 0 hits; MelonLoader console ยืนยัน `1 Mod loaded`
- **หลักฐาน:** `dump/gates/20260919-214739/` (log tail + screenshot) — gitignored
- **Mod #1:** ย้ายไป `Mods_disabled\FFThaiTranslation.dll` (ไม่ลบ) — คืนได้เมื่อต้องทดสอบ mod #1
- **บทเรียนการรัน:** Steam protocol launch (`steam://rungameid/1044720`) ไม่โหลด MelonLoader/ไม่เข้า Mono build — ต้องรัน `Farthest Frontier (Mono)\Farthest Frontier.exe` ตรงๆ (Steam client เปิดอยู่) — บันทึกใน AGENTS.md แล้ว
- **การแก้ระหว่างทาง:** C# ห้าม `yield` ใน try ที่มี catch → ใช้ wrapper `Run` (MoveNext+catch) ครอบ `RunCore` (try/finally) ตาม B-09/B-10
