# AGENTS.md — FFThaiTranslation2

Greenfield rewrite (mod #2) of the Thai translation mod for Farthest Frontier. **Parity scope** with mod #1 (`C:\Users\MennzKTR\repo\FFThaiTranslation`) — same feature set, rebuilt architecture, QA built in from day one. Everything is written from scratch: runtime C#, toolchain, glossary, translations, font pipeline. Mod #1 is archived (reference only); v2 replaces it on the same Workshop item (`3721110458`) as of v4.0.0 — see `doc/RELEASE_PLAN.md` §4.

## Current status (v4.0.2) — maintenance & patch updates

- Runtime (`src/`), 10-weight cluster font pipeline (`tools/font/`), and full translations (`translations/`) are complete (v4.0.2).
- Specs live in `doc/`: `BEHAVIOR_SPEC.md`, `ARCHITECTURE.md`, `TRANSLATION_SYSTEM.md`, `FONT_PIPELINE.md`, `QA_GATES.md`, `RELEASE_PLAN.md`. Keep specs in sync when behavior or gates change.

## Hard rules

1. **Never install mod #1 and mod #2 together in `Mods\`.** Both inject language "Thai" into I2 and patch `TMP_Text.set_text` / the settings panel → they fight. Before any in-game test of mod #2, confirm `FFThaiTranslation.dll` (mod #1) is NOT in the game's Mods folder.
2. **No copying from mod #1.** Code: write fresh (old code is reference-only for behavior archaeology). Translations: **blind** — translate from the EN source without reading mod #1's Thai; old translations may only be used as a *post-hoc diff signal* after a batch is reviewed and locked, never as input.
3. **One canonical truth per topic.** Never edit generated files by hand (`translations_by_key.json`-equivalents). Glossary is the terminology truth; changes go through it.
4. **QA gates before every commit** that touches runtime, translations, or font. A red gate blocks the commit. Gates are defined in `doc/QA_GATES.md`.
5. **Identity:** assembly `FFThaiTranslation2` (MelonInfo display name: `FF Thai Translation 2`) — ห้ามใช้ assembly name ของ mod #1 (MelonLoader de-dup). Workshop: อัปทับ **item เดิม `3721110458`** (`Thai Translation / แปลไทย`) ด้วย payload ชื่อไฟล์ `FFThaiTranslation.dll`; ห้ามสร้าง item ใหม่; metadata หน้า Workshop คงเดิม (user จัดการ manual). เลข public ต่อจาก mod #1: `3.7.1 → 4.0.0 → 4.0.1 → 4.0.2`.
6. **Runtime constraints (parity with mod #1):** `net472`, MelonLoader 0.7.0 (Unity 2022.3 Mono), single-file DLL distribution, all resources embedded (font + translation data). No new runtime dependencies.
7. **Commits:** concise conventional style (`feat:`, `fix:`, `docs:`, `chore:`, `test:`), Thai/EN mix ok. No empty commits.
8. **Never commit secrets.** Steam credentials etc. stay out of the repo.

## Environment (verified)

- Game: `C:\Program Files (x86)\Steam\steamapps\common\Farthest Frontier\Farthest Frontier (Mono)\` (Mods, MelonLoader\Latest.log). Mod #1 is parked in `Mods_disabled\` during v2 development — move it back only when testing mod #1.
- **In-game testing (verified 2026-09-19 22:45):** ต้องกด **Play ใน Steam client** เท่านั้น — Steam จะเปิด Mono build ให้ (หน้าจอขึ้น `v1.1.2a (Mono)` + MelonLoader โหลด mod + log ที่ `MelonLoader\Latest.log`)
- **ห้ามรัน exe ตรง:** `Farthest Frontier (Mono)\Farthest Frontier.exe` (หรือ `steam://rungameid`) ทำให้ Steam เปิด IL2CPP instance ที่ parent folder ตามมาอีกตัว (สองอินสแตนซ์ชนกัน + Melon console ทับจอ) — incident 2026-09-19 22:39
- **คลิก UI ในเกม:** Settings dialog เป็น Unity UI ไม่มี accessibility tree — หาพิกัดจาก screenshot full-res (คำนวณด้วย PIL/pixel grid) อย่าประเมินจากภาพย่อ (hitbox ปุ่มแคบ; พลาดง่าย)
- Toolchain: git 2.56+, Python 3.13 (`pip install -r tools/requirements.txt`), .NET SDK 10/11.
- **PowerShell console mangles Thai/UTF-8:** always run Python as `python -X utf8 ...`; never inline Thai text in `python -c`/`\x`/`\u` escapes — write a temp script file instead.
- Build (mod): `dotnet build -c Release` — the only build flow. Deploy = copy DLL to game `Mods\`; verify deployed hash matches `bin\Release`.
- **Perf probe (เฉพาะวัด):** `dotnet build -c Release -p:PerfProbe=true` → `bin\PerfProbe\FFThaiTranslation2.dll` (log `[PERF] <ชื่อ> <ms> ms @ t=<s>` เมื่อ tick/Postfix เกิน 8 ms); release ปกติไม่มีโค้ดวัด ห้าม deploy/อัป Workshop ด้วย build นี้
- **ทดสอบในเกม (subscriber-realistic):** deploy build เป็น `Mods\FFThaiTranslation.dll` ได้ (mod #1 พัก `Mods_disabled\`) — G6 (`release_check.py`) รองรับ `--deployed-name FFThaiTranslation.dll` หรือ `--mods-dir` ชี้ staging dir

## Repo layout

```text
src\            C# runtime (laid out per doc/ARCHITECTURE.md)
tools\          Python toolchain: translation pipeline, font pipeline, QA gates, release
translations\   Source of truth per-category translation files + _glossary.json
assets\         Fonts and other embedded resources
doc\            Specs + release notes (index: doc/README.md; dated plans/audits live in doc/history/; release checklist in doc/RELEASE_PLAN.md)
workshop\       Steam Workshop description sources, preview, and screenshots
```

## Reference material (read-only)

Mod #1 repo: `C:\Users\MennzKTR\repo\FFThaiTranslation` — `doc/KNOWLEDGE.md` (game internals), `doc/THAI_MOD_PLAYBOOK.md` (modding playbook), `doc/AUDIT_2026-08-29.md` (translation audit method), `doc/PROJECT_COMPARISON.md` (vs the FFT prototype), `AGENTS.md` (hard-won runtime contracts), git history (bug fixes = requirements). Treat all of it as *requirements archaeology*, not code to copy.


## Agent skills

### Issue tracker

Issues live in GitHub Issues (`mgprona/FFThaiTranslation2`, via `gh`). See `docs/agents/issue-tracker.md`.

### Triage labels

Default five-label vocabulary (`needs-triage`, `needs-info`, `ready-for-agent`, `ready-for-human`, `wontfix`). See `docs/agents/triage-labels.md`.

### Domain docs

Single-context: `GLOSSARY.md` + `docs/adr/` at the repo root (created lazily). See `docs/agents/domain.md`.