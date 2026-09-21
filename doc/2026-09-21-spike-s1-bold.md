# SPIKE S1 — Thai bold via TMP weight table

**สถานะ:** fix round — controller กำลัง re-run in-game (ยังไม่สรุปผล S1)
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

## Fix (`src/Typography/FontService.cs`)

- เพิ่ม `WeightTableIndex(TMPro.FontWeight w) => Math.Min(8, Math.Max(0, (int)w / 100 - 1))` (Bold → 6)
- ใช้ mapping นี้กับ Bold slot; resize table เป็น 10 ช่องเมื่อสั้นกว่า (เหมือนเดิม)
- เปลี่ยน `catch { }` → log ข้อความ exception ครั้งแรกครั้งเดียว (`ModLog.Error("[FONT] weight-table update failed: ...")`) กัน log flood
- คง SPIKE call ไว้ (ยังรอหลักฐาน in-game สำเร็จ)

Diff summary: `src/Typography/FontService.cs | 14 insertions(+), 2 deletions(-)`

## Build / deploy

- `dotnet build -c Release` → Build succeeded, **0 Warning(s), 0 Error(s)**; G-03 build completeness OK (3 resources)
- Deploy: `Mods\FFThaiTranslation2.dll` (mod #1 ไม่มีใน Mods — hard rule 1 ผ่าน)
- SHA256 (bin\Release == deployed): `17B9C6A1571A9C59C0B743F236CBE97BCDAF013BF8DEC7033E6EC87ED811F396`

## รอผลจาก controller

Expected หลัง fix: `[FONT] weight-table spike: Bold slot on {n>0} TMP fonts` และไม่มี `weight-table update failed` ใน log
