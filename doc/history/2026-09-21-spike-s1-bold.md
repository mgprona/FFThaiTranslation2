# SPIKE S1 — Thai bold via TMP weight table

**สถานะ:** ✅ PASS (S1 core) — controller re-ran in-game แล้ว; visual heaviness (Bold vs SemiBold) **ตัดสินแล้ว 2026-09-26: คง Bold** (ดูภาคผนวก M4)
**Branch:** `feat/font-cluster-overhaul`
**Asset:** `spike_bold.ttf` (Sarabun-Bold, 89,804 B) — extract สำเร็จ

## In-game evidence รอบแรก (FAILED)

```
[07:56:41.002] [FFThaiTranslation2] [FONT] Thai fallback added to 36 TMP fonts
[07:56:41.054] [FFThaiTranslation2] [FONT] weight-table spike: Bold slot on 0 TMP fonts
```

## Root cause (verified by reflection on game `Unity.TextMeshPro.dll`)

`TMPro.FontWeight` เป็นค่า CSS weight ไม่ใช่ array index:
`Thin=100, ExtraLight=200, Light=300, Regular=400, Medium=500, SemiBold=600, Bold=700, Heavy=800, Black=900`.

โค้ดเดิม `int idx = (int)TMPro.FontWeight.Bold;` → 700 → `table.GetValue(700)` โยน `IndexOutOfRangeException`, ถูก `catch { }` กลืน → 0 updates. TMP เอง (`TMP_FontAssetUtilities.GetCharacterFromFontAsset`) map enum → **index 1..9** ด้วย switch (Thin→1 … Regular→4 … Bold→7 … Black→9; index 0 ไม่ใช้) — ⚠️ เอกสารนี้เคยระบุ 0..8 ซึ่ง**ผิด** ดูภาคผนวก 2

## Fix (`src/Typography/FontService.cs`, commit `dedeaeb`)

- เพิ่ม `WeightTableIndex(TMPro.FontWeight w) => Math.Min(8, Math.Max(0, (int)w / 100 - 1))` (Bold → 6)
- ใช้ mapping นี้กับ Bold slot; resize table เป็น 10 ช่องเมื่อสั้นกว่า (เหมือนเดิม)
- เปลี่ยน `catch { }` → log ข้อความ exception ครั้งแรกครั้งเดียว (`ModLog.Error("[FONT] weight-table update failed: ...")`) กัน log flood

Diff summary: `src/Typography/FontService.cs | 14 insertions(+), 2 deletions(-)`

## In-game evidence รอบสอง (PASS)

```
[07:59:10.664] [FF_Thai_Translation_2] FF Thai Translation 2 v1.0.0
[07:59:10.667] [FONT] Extracted embedded Thai font ...
[07:59:15.646] [FONT] Thai fallback added to 36 TMP fonts
[07:59:15.698] [FONT] weight-table spike: Bold slot on 37 TMP fonts
[07:59:15.748] [FONT] Thai fallback added to 1 TMP fonts
[07:59:16.552] [I2] TOTAL by-key 5345 | fallback 642 | expanded 0 | errors 0
[07:59:21.700] [LANG] Thai toggle added
```

- `Bold slot on 37 TMP fonts` (37 = 36 รอบแรก + 1 late font) และ**ไม่มี** `weight-table update failed` → mapping enum→index ถูกต้องกับทุก asset
- Menus ภาษาไทยที่แสดงบนหน้าจอ (main menu) ยัง render ปกติ → weight-table patch ไม่มี regression ต่อ fallback เดิม

## Ruling: visual check (Bold vs SemiBold) DEFERRED

Controller: ยังไม่มี `<b>` string ที่เข้าถึงได้จาก main menu (ข้อความ `<b>` ทั้งหมดอยู่ใน in-game tooltip/stat) และการโหลด save เพื่อวัดจุดเดียวไม่คุ้ม → **defer การตัดสินน้ำหนักจริงของ slot 700 (Bold เทียบ SemiBold เมื่อเจอ faux-bold ของ TMP ทับ)** ไปที่ **post-Task-8 in-game smoke** ซึ่งมีเนื้อหาจริงให้ทดสอบ; ถ้า Bold จริงหนาเกินจะเปลี่ยนเป็น SemiBold ตอนนั้น

## Build / deploy

- `dotnet build -c Release` → Build succeeded, **0 Warning(s), 0 Error(s)**; G-03 build completeness OK (3 resources)
- Deploy: `Mods\FFThaiTranslation2.dll` (mod #1 ไม่มีใน Mods — hard rule 1 ผ่าน)
- SHA256 (bin\Release == deployed รอบสอง): `17B9C6A1571A9C59C0B743F236CBE97BCDAF013BF8DEC7033E6EC87ED811F396`

## Teardown (Step 7)

- ลบ SPIKE extraction block + `_cachedBoldPath` + SPIKE asset creation/`EnsureWeightTables` call ออกจาก `FontService.cs`
- ลบ `EmbeddedResource` ของ `assets\sarabun\Sarabun-Bold.ttf` ออกจาก `FFThaiTranslation2.csproj`
- **คง `EnsureWeightTables` + `WeightTableIndex` ไว้** (Task 8 ใช้จริง) — log line `weight-table spike: Bold slot on {n} TMP fonts` คือ implementation จริงของ Task 8

## ภาคผนวก — M4 in-game decision (2026-09-26, Phase 6 smoke, v1.0.0)

- ฉาก: การ์ดอาคาร `ที่พัก` (shelter) → hover ปุ่ม `อัปเกรด` → tooltip เงื่อนไขการอัปเกรด (`Other.json` keys 363/367)
- ข้อความที่เห็น: `ที่พัก` (เหลือง, `<b>`) `ยังไม่` (แดง, `<b>`) + บรรทัดปกติ `ผ่าน เงื่อนไขการอัปเกรดในขณะนี้`
- หลักฐาน (gitignored): `dump/gates/20260926-m4/shots2/shot_07.png` (full-res, OSD-free รอบ capture สะอาด) + `snip_bold_zoom2.png` (crop ×4); รอบแรก `shots/shot_17.png` + `snip_bold_zoom.png` (มี OSD ทับ)
- ผลตรวจ:
  - ตัวหนาเป็น glyph หนาจริงของ Sarabun Bold — หนักกว่าบรรทัดปกติใน tooltip เดียวกันอย่างชัดเจน ไม่มีรอยปาด/บวมแบบ faux bold ของ TMP
  - ข้อความ Regular ในฉากเดียวกันไม่ถูกทำให้หนา (weight-table patch ไม่รั่วไปน้ำหนักอื่น)
- **คำตัดสิน: คง slot 700 = Bold (Sarabun-Bold)** — น้ำหนักพอดีกับ UI; ไม่เลือก SemiBold → ไม่ต้องแก้ weight table / ไม่ต้องรัน gate ใหม่

## ภาคผนวก 2 — OFF-BY-ONE index fix (2026-09-26)

- **บั๊ก:** `WeightTableIndex` เขียน `(int)w / 100 - 1` → slot 0..8 แต่ TMP 3.0.6 อ่าน slot **1..9** (Regular=4, Bold=7, index 0 ไม่ใช้) → ทุกน้ำหนักเลื่อนลง 1 ช่อง: Medium→SemiBold, **Bold→ExtraBold**
- **อาการที่ผู้ใช้เจอ (2026-09-26):** "ฟอนต์กลายเป็นตัวหนา" ทั้ง UI — main menu/tooltip หนากว่า mod #1 ชัดเจน
- **หลักฐานเทียบภาพ** (gitignored): `dump/gates/20260926-fontweight-fix/tooltip_bold_before_extraBold.png` (ก่อน fix = ExtraBold) เทียบ `tooltip_bold_after.png` (หลัง fix = Bold จริง); `menu_after.png` = main menu หลัง fix
- **fix:** แยก mapping เป็น pure class `src/Typography/TmpFontWeights.cs` ตาม switch ของ TMP + guard self-test 9 น้ำหนักใน parity harness (ถูกรันใน G2′ข) — `FontService` เรียกผ่าน class นี้เท่านั้น
- **ผลต่อคำตัดสิน M4 ด้านบน:** ภาพที่ใช้ตัดสิน "slot 700 = Bold" จริงๆ คือ Sarabun ExtraBold; หลัง fix ตรวจในเกมแล้ว: `<b>` = Sarabun Bold (หนากว่าปกติแบบพอดี ไม่บวม), Regular/Medium ไม่ถูกทำให้หนา
- **ตามต่อ:** `workshop/screenshots/06_bold_text.jpg` ยังเป็นภาพยุค ExtraBold — ถ่ายใหม่ก่อนใช้โปรโมต
