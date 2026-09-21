# SPIKE S1 — Thai bold via TMP weight table

**สถานะ:** ✅ PASS (S1 core) — controller re-ran in-game แล้ว; visual heaviness (Bold vs SemiBold) **DEFERRED** ไป post-Task-8 smoke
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

โค้ดเดิม `int idx = (int)TMPro.FontWeight.Bold;` → 700 → `table.GetValue(700)` โยน `IndexOutOfRangeException`, ถูก `catch { }` กลืน → 0 updates. TMP เอง (`TMP_FontAssetUtilities.GetCharacterFromFontAsset`) map enum → index 0..8 ด้วย switch (Thin→0 … Black→8).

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
