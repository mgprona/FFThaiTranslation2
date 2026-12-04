# Phase 6 — Release v1.0.0 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: ใช้ superpowers:subagent-driven-development หรือ superpowers:executing-plans รันตามลำดับ M1 → M6; ทุกงาน commit หลัง gate เขียว. Steps ใช้ checkbox (`- [ ]`)

**Goal:** เตรียมและปล่อย **v1.0.0** — workshop assets ครบ, G6 เขียวเต็ม (ไม่มี `--skip-assets`), in-game smoke + G5 ผ่าน, tag + push + GitHub release

**Architecture:** Phase 6 ไม่แตะ runtime ยกเว้น version bump — งานหลักคือ asset generation แบบ deterministic (Python/PIL), in-game capture ผ่าน windows-mcp (Steam Play ตาม AGENTS.md), และรัน gate ชุดเดิมกับ build จริง; หลักฐาน release committed ที่ `doc/releases/v1.0.0.md`

**Tech Stack:** Python 3.14 (PIL 12.3), dotnet CLI, MelonLoader 0.7.0 (Unity 2022.3 Mono), windows-mcp (Steam + screenshots), gh CLI (GitHub release)

**Spec:** `doc/RELEASE_PLAN.md` (§1 assets, §2 versioning, §3 checklist) + `doc/QA_GATES.md` (§1 gates, §3 log assertions, §4 smoke checklist)

## Global Constraints

- รัน Python ด้วย `python -X utf8 ...` เสมอ; **ห้าม inline Thai ใน `python -c`** — ใช้ไฟล์ temp
- **ก่อนทดสอบในเกมทุกครั้ง:** ต้องไม่มี `FFThaiTranslation.dll` (mod #1) ใน `Mods\` (hard rule 1); mod #1 พักที่ `Mods_disabled\`
- เปิดเกมด้วย **Play ใน Steam client เท่านั้น** — ห้ามรัน exe ตรง (incident IL2CPP สองอินสแตนซ์ 2026-09-19)
- คลิก UI ในเกม: Unity UI ไม่มี accessibility tree — หาพิกัดจาก screenshot full-res (PIL/pixel grid) ห้ามประเมินจากภาพย่อ
- preview/screenshots: ห้ามใช้โลโก้หรือ asset ของเกม; ข้อความใน preview ใช้เฉพาะข้อความที่เลือกเอง (ไม่มี combining mark Thai เพื่อกันปัญหา shaping ของ PIL)
- ตัวเลข coverage ทุกที่ใน description/changelog ต้องมาจาก `tools/build_changelog.py` รอบล่าสุด (ห้าม hardcode)
- หลักฐาน: auto gate → `dump/gates/<timestamp>/` (gitignored); release summary → `doc/releases/v1.0.0.md` (committed)
- gate แดง = หยุด commit/รายงาน; commit บน `feat/phase6-release` เท่านั้น (merge เข้า main เมื่อ G6+smoke เขียว)
- หลัง merge เข้า main แล้ว → tag `v1.0.0` บน commit เดียวกัน; pushed history ห้าม amend/force-push
- deploy hash ขึ้นกับ HEAD (SDK ฝัง git commit ใน InformationalVersion): ลำดับคือ build → deploy → รัน G6 เสมอ

---

### M1: Version bump 0.3.0 → 1.0.0

**Files:**
- Modify: `FFThaiTranslation2.csproj:8-11` (4 fields)
- Modify: `src/Plugin.cs:8,19`

**Interfaces:**
- Produces: version `1.0.0` ตรงกัน 3 จุด (csproj `<Version>` / MelonInfo / log literal) — G6 ตรวจข้อ "version 3 จุดตรงกัน"

- [x] **Step 1: แก้ csproj** — `<Version>`, `<AssemblyVersion>`, `<FileVersion>`, `<InformationalVersion>` = `1.0.0`
- [x] **Step 2: แก้ Plugin.cs** — `MelonInfo(..., "0.3.0", ...)` → `"1.0.0"`; `ModLog.Raw("FF Thai Translation 2 v0.3.0")` → `v1.0.0`
- [x] **Step 3: ยืนยันไม่เหลือ 0.3.0 ในโค้ด**

Run: `Select-String -Path FFThaiTranslation2.csproj,src\Plugin.cs -Pattern "0\.3\.0"`
Expected: ไม่มีผลลัพธ์ (เอกสารเก่าใน `doc/` ไม่นับ)

- [x] **Step 4: build เขียว**

Run: `dotnet build -c Release`
Expected: `Build succeeded`, `0 Warning(s)`, `[G-03] build completeness OK (13 resource(s))`

- [x] **Step 5: commit**

```powershell
git add FFThaiTranslation2.csproj src/Plugin.cs
git commit -m "chore(release): bump version 0.3.0 -> 1.0.0 (G1 0 warnings)"
```

---

### M2: Changelog + Workshop descriptions (TH/EN)

**Files:**
- Create: `workshop/DESCRIPTION_TH.md`
- Create: `workshop/DESCRIPTION_EN.md`
- Generate (gitignored): `translations/_changelog.md`

**Interfaces:**
- Consumes: M1 version `1.0.0`; ตัวเลขจาก `tools/build_changelog.py` (by-key 5,345 / non-I2 704 / glossary v8 326+11)
- Produces: กระบวนความ description ที่ G6 ตรวจว่ามีไฟล์ (ยังไม่ตรวจเนื้อหา) + ใช้เป็น release notes ของ GitHub

- [x] **Step 1: generate changelog**

Run: `python -X utf8 tools/build_changelog.py`
Expected: `translations/_changelog.md` หัวข้อ `FF Thai Translation 2 v1.0.0`, by-key 5345, non-I2 704, glossary v8 (326 vocab + 11 proper)

- [x] **Step 2: ตรวจตัวเลขใน changelog ตรงกับ data จริง**

Run: `python -X utf8 tools/check_translations.py`
Expected: exit 0; summary by-key 5345, blockers=0 (ตัวเลขต้องตรงกับ changelog)

- [x] **Step 3: เขียน `workshop/DESCRIPTION_TH.md`** (เนื้อหาด้านล่าง — ตัวเลขคัดจาก Step 1 เท่านั้น)

```markdown
# แปลไทย Farthest Frontier — FF Thai Translation 2

ม็อดแปลภาษาไทยสำหรับ Farthest Frontier (v2) สร้างใหม่ทั้งชุด ครอบคลุมข้อความในเกมทั้งหมด พร้อมฟอนต์ไทยและระบบจัดวางสระ/วรรณยุกต์ที่ออกแบบสำหรับเกมโดยเฉพาะ

## ความครอบคลุม
- ข้อความระบบ I2 (เมนู สร้างเมือง บทเรียน เทคโนโลยี UI): 5,345 รายการ — ครบ 100%
- ข้อความ runtime นอกระบบ I2 (ไอเทม อาชีพ ชื่อเฉพาะ ฯลฯ): 704 รายการ
- รวมทั้งหมด 6,049 ข้อความ
- Glossary เฉพาะทาง: 326 คำ + 11 ชื่อเฉพาะ (v8)

## จุดเด่น
- แปลจากต้นฉบับอังกฤษแบบ blind ไม่ลอกจากม็อดอื่น + รีวิวหลายรอบด้วย glossary กลาง
- ฟอนต์ Sarabun (SIL OFL 1.1) ดัดแปลงเป็น PUA สำหรับจัดวางสระ/วรรณยุกต์ไทย — น้ำ ป้ำ ญุ ฐุ แสดงถูกต้อง
- สลับภาษาไทย/อังกฤษได้ใน Settings → Language และจำค่าข้ามการเปิดเกม
- ครอบคลุมข้อความที่ระบบ I2 ไม่แตะด้วย (ไอเทม อาชีพ ชื่อเฉพาะ) ผ่านระบบ fallback

## วิธีติดตั้ง
1. ติดตั้ง MelonLoader 0.7.0 (Mono build)
2. ถอนม็อด FFThaiTranslation (mod #1) ออกก่อน — ใช้ร่วมกันไม่ได้
3. วาง FFThaiTranslation2.dll ไว้ใน ...\Farthest Frontier (Mono)\Mods\
4. เข้าเกม → Settings → Language → เลือก ไทย

## เครดิต/สัญญาอนุญาต
- ฟอนต์ Sarabun — SIL Open Font License 1.1 (ไฟล์สัญญาอนุญาต: assets/Sarabun-OFL.txt)
- ม็อด/คำแปล: MennzKTR
```

- [x] **Step 4: เขียน `workshop/DESCRIPTION_EN.md`**

```markdown
# Thai Translation for Farthest Frontier — FF Thai Translation 2

A from-scratch Thai translation mod for Farthest Frontier covering all in-game text, with a Thai font and a custom mark-positioning system built for the game.

## Coverage
- Core I2 strings (menus, town building, tutorials, tech tree, UI): 5,345 entries — 100%
- Non-I2 runtime strings (items, occupations, proper nouns, etc.): 704 entries
- Total: 6,049 strings
- Domain glossary: 326 terms + 11 proper nouns (v8)

## Highlights
- Blind re-translation from the English source (no reuse of other mods) with multi-pass review and a shared glossary
- Sarabun font (SIL OFL 1.1) converted to PUA for correct Thai vowel/tone-mark positioning — น้ำ ป้ำ ญุ ฐุ render correctly
- Switch Thai/English in Settings → Language; choice persists across restarts
- Runtime fallback covers strings outside the I2 system (items, occupations, proper nouns)

## Installation
1. Install MelonLoader 0.7.0 (Mono build)
2. Remove the FFThaiTranslation (mod #1) first — they cannot coexist
3. Place FFThaiTranslation2.dll into ...\Farthest Frontier (Mono)\Mods\
4. In game: Settings → Language → select ไทย

## Credits / License
- Font: Sarabun — SIL Open Font License 1.1 (see assets/Sarabun-OFL.txt)
- Mod & translation: MennzKTR
```

- [x] **Step 5: commit**

```powershell
git add workshop/DESCRIPTION_TH.md workshop/DESCRIPTION_EN.md
git commit -m "docs(workshop): TH/EN descriptions v1.0.0 (numbers from build_changelog)"
```

---

### M3: `preview.png` 512×512 (deterministic generator)

**Files:**
- Create: `tools/make_preview.py`
- Generate (committed): `workshop/preview.png`

**Interfaces:**
- Produces: `workshop/preview.png` 512×512 — G6 ข้อ "workshop assets" ตรวจขนาด PNG header
- Consumes: `assets/Sarabun-Regular.ttf` (ไม่ใช่ PUA font — ข้อความไม่มี combining mark จึงไม่ต้องใช้ shaper)

- [x] **Step 1: เขียน `tools/make_preview.py`**

```python
"""สร้าง workshop/preview.png (512x512) — deterministic, ห้ามใช้ asset/โลโก้เกม

Usage: python -X utf8 tools/make_preview.py
"""

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "workshop" / "preview.png"
FONT = ROOT / "assets" / "Sarabun-Regular.ttf"
SIZE = 512


def main():
    img = Image.new("RGB", (SIZE, SIZE), (18, 42, 30))
    draw = ImageDraw.Draw(img)
    for y in range(SIZE):
        t = y / (SIZE - 1)
        draw.line(
            [(0, y), (SIZE, y)],
            fill=(int(18 + 20 * t), int(42 + 34 * t), int(30 + 22 * t)),
        )
    th = ImageFont.truetype(str(FONT), 118)
    en = ImageFont.truetype(str(FONT), 34)
    small = ImageFont.truetype(str(FONT), 26)
    draw.text((SIZE / 2, 176), "แปลไทย", font=th, fill=(255, 255, 255), anchor="mm")
    draw.text((SIZE / 2, 296), "FF Thai Translation 2", font=en, fill=(255, 214, 120), anchor="mm")
    draw.text((SIZE / 2, 344), "Farthest Frontier", font=small, fill=(200, 214, 200), anchor="mm")
    img.save(OUT)
    assert Image.open(OUT).size == (SIZE, SIZE), "preview must be 512x512"
    print(f"[preview] wrote {OUT} {img.size}")


if __name__ == "__main__":
    main()
```

- [x] **Step 2: generate + ตรวจขนาด**

Run: `python -X utf8 tools/make_preview.py`
Expected: `[preview] wrote ... (512, 512)`

- [x] **Step 3: ตรวจด้วยตา** — เปิด `workshop/preview.png` ดูว่าข้อความไทยคมชัด ไม่มีกล่อง tofu (ถ้าโมเดลดูภาพไม่ได้ ใช้ screen-reader subagent)

- [x] **Step 4: commit**

```powershell
git add tools/make_preview.py workshop/preview.png
git commit -m "feat(workshop): preview.png 512x512 generator + asset (no game assets)"
```

---

### M4: Deploy + in-game screenshots + G5 smoke

**Files:**
- Create: `workshop/screenshots/0N_*.jpg` (≥3, target 6 — 1920×1080 QUALITY 85)
- Create (gitignored, หลักฐานดิบ): `dump/gates/<ts>/shots/*.png`, `dump/capture.py`

**Interfaces:**
- Consumes: `bin\Release\FFThaiTranslation2.dll` (build จาก M1); MelonLoader Latest.log
- Produces: screenshots ให้ M5 commit + G6 ตรวจ; ผล G5 (runtime log) ให้ evidence doc

- [x] **Step 1: pre-flight (hard rule)**

Run: `Test-Path "C:\Program Files (x86)\Steam\steamapps\common\Farthest Frontier\Farthest Frontier (Mono)\Mods\FFThaiTranslation.dll"`
Expected: `False` (ถ้า `True` = mod #1 ยังอยู่ → หยุด)

- [x] **Step 2: deploy + verify hash**

```powershell
Copy-Item bin\Release\FFThaiTranslation2.dll "C:\Program Files (x86)\Steam\steamapps\common\Farthest Frontier\Farthest Frontier (Mono)\Mods\" -Force
(Get-FileHash bin\Release\FFThaiTranslation2.dll).Hash -eq (Get-FileHash "C:\Program Files (x86)\Steam\steamapps\common\Farthest Frontier\Farthest Frontier (Mono)\Mods\FFThaiTranslation2.dll").Hash
```
Expected: `True`

- [x] **Step 3: เปิดเกมผ่าน Steam Play** — โฟกัสหน้าต่าง Steam → กด Play (Farthest Frontier) → รอเมนูหลัก (ยืนยัน `v1.1.2a (Mono)`); **ห้ามรัน exe ตรง**
- [x] **Step 4: capture script** — เขียน `dump/capture.py` + `dump/capture_win.py` (client-rect 1600×900, ไม่ commit)

```python
import ctypes
import sys
from pathlib import Path

from PIL import ImageGrab

try:
    ctypes.windll.shcore.SetProcessDpiAwareness(2)
except Exception:
    ctypes.windll.user32.SetProcessDPIAware()

out = Path(sys.argv[1])
out.mkdir(parents=True, exist_ok=True)
img = ImageGrab.grab(all_screens=True)
n = len(list(out.glob("shot_*.png"))) + 1
p = out / f"shot_{n:02d}.png"
img.save(p)
print(p, img.size)
```

- [x] **Step 5: เก็บ 6 ฉาก** (screenshot ก่อน/หลังคลิกทุกครั้ง; คลิกโดยหาพิกัดจาก full-res ตาม AGENTS.md)
  1. เมนูหลัก (ไทย)
  2. Settings → Language (ไทยติ๊กถูก, native toggle ไม่ติ๊ก)
  3. อินเกม — HUD เมือง (โหลดเซฟเดิม; ถ้าไม่มีใช้ New Game ค่า default)
  4. tooltip สิ่งก่อสร้าง/ไอเทม (non-I2)
  5. Build menu / Tech tree (คำยาว + tooltip)
  6. ข้อความ `<b>` ไทย (ตัวหนาแท้) — เลือกฉากที่มี `<b>` จริง (เช่น tooltip ความบันเทิง/ผลผลิต) ถ่ายคำเดียวกับที่ปรากฏแบบ Regular เพื่อเทียบ
- [x] **Step 6: ตรวจภาพด้วยตา** — Thai ครบทุกฉาก, ไม่มี tofu/กล่อง, ไม่มีอังกฤษหลุดในจุดที่แปลแล้ว (ใช้ screen-reader ถ้าดูภาพเองไม่ได้); ตรวจคำเสี่ยงตาม QA_GATES §4 ข้อ 4 ที่ปรากฏในฉาก (`น้ำ`/`ป้ำ`/`ญุ`/`ฐุ` — คลัสเตอร์เหล่านี้ถูกคุมด้วย G2/G4 แล้ว)
  - weight ปกติ: ข้อความ Regular ต้องหน้าตาเหมือนก่อน overhaul (ไม่ถูกเปลี่ยนเป็น Bold)
  - weight หนา: ข้อความ `<b>` ต้องหนาแบบ glyph จริง (Sarabun Bold) ไม่ใช่ faux bold
  - บันทึกคำตอบ slot 700 = Bold หรือ SemiBold (เทียบภาพ) ลง `doc/history/2026-09-21-spike-s1-bold.md` ภาคผนวก; ถ้าเลือก SemiBold ให้แก้ weight table แล้วรัน gate ใหม่
- [x] **Step 7: ทดสอบสลับภาษา + persistence** — สลับเป็น English → ยืนยัน UI อังกฤษ → สลับกลับ ไทย → ปิดเกม → เปิดใหม่ → ยืนยันภาษาไทย persist (RELEASE_PLAN §3.4)
- [x] **Step 8: ปิดเกม → G5**

Run: `python -X utf8 tools/check_runtime_log.py`
Expected: `[G5] PASS` — required ครบ (by-key 5345 | non-I2 704, `[FONT] Thai assets ready: 10`, `weight tables updated on {n>0}`, `[CMP] encoded groups: … | unmapped: 0`), forbidden=0, ไม่มี flood

- [x] **Step 9: ย่อ/แปลงเป็น JPG ลง `workshop/screenshots/`** — 1920×1080 QUALITY 85 ชื่อ `01_main_menu.jpg`, `02_language_settings.jpg`, `03_town_hud.jpg`, `04_building_tooltip.jpg`, `05_build_menu.jpg` (ฉาก Build menu จริงในรอบนี้ — เดิมแผนเขียน 05_tech_tree), `06_bold_text.jpg` (สคริปต์ย่อ: `dump/make_jpgs.py` PIL `resize((1920,1080)).convert("RGB").save(..., quality=85)`)
- [x] **Step 10: commit**

```powershell
git add workshop/screenshots
git commit -m "docs(workshop): in-game Thai screenshots (G5 PASS, smoke checklist §4)"
```

---

### M5: G6 เต็ม + evidence doc + merge + tag + push

**Files:**
- Create: `doc/releases/v1.0.0.md`
- Modify: `README.md` (Status → v1.0.0)

**Interfaces:**
- Consumes: ทุก artifact จาก M1–M4; ผล G6/G5
- Produces: release commit บน `main` + tag `v1.0.0` + GitHub release (notes จาก `translations/_changelog.md`)

- [x] **Step 1: build + deploy (HEAD ปัจจุบัน) + G6 เต็ม**

```powershell
dotnet build -c Release | Tee-Object dump\gates\phase6-build.log
Copy-Item bin\Release\FFThaiTranslation2.dll "C:\Program Files (x86)\Steam\steamapps\common\Farthest Frontier\Farthest Frontier (Mono)\Mods\" -Force
python -X utf8 tools/release_check.py --build-output dump\gates\phase6-build.log
```
Expected: `[G6] PASS — พร้อม tag/อัปโหลด` ทุกข้อรวม `workshop assets` (preview 512×512, descriptions 2 ไฟล์, screenshots ≥3); บันทึก hash ที่พิมพ์

- [x] **Step 2: เขียน `doc/releases/v1.0.0.md`** — โครง:

```markdown
# v1.0.0 — Release Evidence (2026-09-21)

- Commit: <sha เต็ม>, tag `v1.0.0`
- DLL: bin/Release/FFThaiTranslation2.dll — sha256 <hash>
- Version 1.0.0 ตรง 3 จุด (csproj/MelonInfo/log)

## Gates
| Gate | ผล | หลักฐาน |
|---|---|---|
| G1 build | ✅ 0 warnings, G-03 OK (13 resources) | dump/gates/phase6-build.log |
| G2' encoder parity | ✅ 100% (6,065 strings) | dump/gates/<ts>/ |
| G2' cluster parity | ✅ 10/10 weights (9,233 texts × 3,168 clusters, edge 16/16) | dump/gates/<ts>/ |
| G3 translations/glossary/non-I2 | ✅ blockers=0 / 5345 + 704 | dump/gates/<ts>/ |
| G4' font collision | ✅ 0 unexpected (9,081 clusters × 10 weights) | dump/gates/<ts>/ |
| G5 runtime log | ✅ PASS | dump/gates/<ts>/g5_result.json |
| G6 release | ✅ PASS (incl. assets) | ด้านบน |

## Smoke (QA_GATES §4)
1. ติดตั้ง (ไม่มี mod #1) — ✅
2. Language UI — ✅ (ภาพ 02)
3. สลับภาษา + persist หลัง restart — ✅
4. Typography คำเสี่ยง — ✅ (ภาพ 01/03/04/05); weight ปกติไม่เปลี่ยน + ตัวหนาแท้จาก `<b>` — ✅ (ภาพ 06)
5. เนื้อหา 5-10 หน้าจอ — ✅
6. Log G5 — ✅
7. หลักฐานภาพ — workshop/screenshots/01–05

## Changelog
(สรุปจาก translations/_changelog.md — 5345 by-key + 704 non-I2, glossary v8)

## Acceptance 30 นาที (user)
- [ ] รอผล: <วันที่, ผล>
```

- [x] **Step 3: อัปเดต `README.md` Status** เป็น v1.0.0 released (Phase 6 complete)
- [x] **Step 4: commit**

```powershell
git add doc/releases/v1.0.0.md README.md
git commit -m "docs(release): v1.0.0 evidence + README status"
```

- [x] **Step 5: build → deploy → G6 ซ้ำบน HEAD สุดท้าย** (HEAD เปลี่ยนจาก commit เอกสาร; hash จะเปลี่ยน — ถ้า FAIL ให้แก้แล้วรายงาน ไม่ commit ทับเงียบๆ)

Run: `dotnet build -c Release; Copy-Item ... ; python -X utf8 tools/release_check.py`
Expected: `[G6] PASS`

- [x] **Step 6: merge เข้า main + tag + push**

```powershell
git checkout main
git merge --ff-only feat/phase6-release
git tag -a v1.0.0 -m "FF Thai Translation 2 v1.0.0 - first public release"
git push -u origin main
git push origin v1.0.0
```

- [x] **Step 7: GitHub release** (notes จาก changelog)

Run: `gh auth status` → ถ้า login อยู่: `gh release create v1.0.0 --title "FF Thai Translation 2 v1.0.0" --notes-file translations/_changelog.md`
ถ้าไม่ login: รายงานให้ user login แล้วรันซ้ำ (ห้ามใส่ credential เอง)

---

### M6: User acceptance 30 นาที + Workshop handoff

**Files:**
- Modify: `doc/releases/v1.0.0.md` (เติมผล acceptance)

**Interfaces:**
- Consumes: v1.0.0 บน main + หลักฐาน M5
- Produces: acceptance record; user อัปโหลด Workshop (manual ผ่าน Mod Uploader — AI ทำแทนไม่ได้)

- [x] **Step 1: ส่ง checklist ให้ user เล่น 30 นาที** (ครอบคลุม QA_GATES §4 ข้อ 3-5): อินเกมจริง สร้าง/โหลดเมือง, tooltip, ไอเทม, เทคโนโลยี, บทเรียน; สังเกตคำผิด/อังกฤษหลุด/ฟอนต์เพี้ยน
- [x] **Step 2: บันทึกผลลง `doc/releases/v1.0.0.md` + commit** (`docs(release): v1.0.0 user acceptance`) — ถ้าเจอบั๊ก: หยุด, รายงาน, ไม่แก้เงียบ; บั๊กจริงแก้เป็น patch (1.0.1) ตาม protocol เดิม
- [ ] **Step 3: Workshop upload (user)** — ใช้ `workshop/preview.png` + `workshop/screenshots/*` + `workshop/DESCRIPTION_TH.md`/`_EN.md`; ชื่อแสดงผล `Thai Translation 2 / แปลไทย 2`; visibility Friends → ทดสอบ subscribe → Public
- [ ] **Step 4: ปิด Phase 6** — ยืนยัน Workshop public + แนบ link ใน `doc/releases/v1.0.0.md` + commit ปิด

## Acceptance (จบ Phase 6)

- `release_check.py` (ไม่มี `--skip-assets`) PASS: G1–G4 + deploy hash + version 3 จุด + assets ครบ
- `check_runtime_log.py` PASS บน build v1.0.0 (by-key 5345 / non-I2 704)
- `workshop/`: preview.png 512×512, descriptions TH/EN, screenshots ≥3 (1920×1080)
- `doc/releases/v1.0.0.md` committed + ผล acceptance 30 นาทีของ user
- tag `v1.0.0` บน main + push แล้ว; GitHub release สร้างแล้ว
- Workshop item ใหม่ upload + public (manual โดย user)

## Open items (ต้องดูตอน execute)

- `gh` login state ยังไม่ทราบ — Step 7 ของ M5 มี fallback
- `git push` ต้องยืนยันก่อนรันจริง (นโยบาย repo) — user อนุมัติ remote + push ผ่านการเลือกในเซสชันนี้แล้ว; ถ้า credential manager ยังไม่ตั้ง จะรายงาน
- ถ้าถ่ายภาพจอแล้วดำ (exclusive fullscreen) → เปลี่ยนเป็น borderless windowed
