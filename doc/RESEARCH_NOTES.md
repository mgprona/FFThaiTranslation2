# RESEARCH_NOTES — Phase 0 (external docs)

บันทึกผลวิจัยจากเอกสาร upstream ใช้ประกอบการออกแบบเท่านั้น — ข้อที่ขัดกับพฤติกรรมที่สังเกตจริงในเกม ให้ยึดพฤติกรรมจริงเป็นหลักและบันทึกส่วนต่างไว้

## MelonLoader 0.7.0

- **Harmony patch อัตโนมัติ: ใช่** — `MelonMod.RegisterInternal` ผูก `HarmonyInit` แล้วเรียก `HarmonyInstance.PatchAll(MelonAssembly.Assembly)` ให้เอง เว้นแต่มี `[assembly: HarmonyDontPatchAll]`; **ห้ามเรียก `PatchAll()` เอง** (จะซ้ำ) — [MelonMod.cs v0.7.0](https://github.com/LavaGang/MelonLoader/blob/v0.7.0/MelonLoader/Melons/MelonMod.cs)
- **MelonPreferences:**
  - `CreateCategory(id)` คืน instance เดิมถ้ามีอยู่ (ไม่สร้างซ้ำ)
  - `CreateEntry<T>(id, default)` **throw** ถ้า entry มีอยู่แล้ว
  - `GetEntry<T>(id)` = cast ตรงๆ → **คืน null เมื่อไม่มี** (ยืนยัน quirk ที่ mod #1 เจอ); ใช้ `HasEntry` ก่อนเสมอ
  - `Save()` เป็น lazy + auto-save ตอนปิดเกม; ไฟล์อยู่ `MelonLoader/UserData/MelonPreferences.cfg`
- **Coroutines:** `MelonCoroutines.Start` throw `NotSupportedException` ถ้า support module ยังไม่ init → เริ่ม coroutine จาก `OnInitializeMelon` เป็นต้นไป (mod #1 เริ่มจาก lifecycle เดียวกัน — ปลอดภัย)
- **Lifecycle order:** `OnEarlyInitializeMelon` → `OnInitializeMelon` → `OnLateInitializeMelon` → per-frame → scene events → `OnDeinitializeMelon`
- **Identity:** MelonLoader de-dup ด้วย `Assembly.FullName` และปฏิเสธ Melon ที่ `MelonInfo` name+author ซ้ำ → mod คนละชื่อจะรันพร้อมกันได้ (จึงต้องมี hard rule ห้ามติดตั้ง mod #1 + #2 พร้อมกัน)
- **`_FF` suffix:** ไม่พบ logic นี้ใน MelonLoader source — หลักฐานชี้ว่าเป็นพฤติกรรมของ Steam Workshop sync ของเกม (rebuild `Mods/` จาก workshop folders) หรือ convention ของผู้โพสต์; **สถานะ: ยังไม่ยืนยัน** — v2 ห้ามออกแบบใดๆ ให้พึ่งพา suffix นี้ (v4.0.0 ลดความเสี่ยงด้วยการอัป payload ชื่อเดิม `FFThaiTranslation.dll`; ยังต้องยืนยันกับผู้ใช้จริงหลังอัป)
- **net35 vs net472:** 0.7.0 มี runtime ทั้ง net35/net472; มี log ชุมชนของ FF แสดง `Runtime Type: net35` แม้ Unity 2022.3 → mod ยังคง target `net472` และ reference `MelonLoader\net35\MelonLoader.dll` ตาม mod #1 ที่ใช้งานจริง (parity)
- **Breaking 0.7.0:** obsolete members กลายเป็น compile error; console encoding เป็น UTF8 (ดีต่อ log ไทย)

## I2 Localization (อ้างจาก source 2.8.x — เวอร์ชันเกมจริงยังไม่ยืนยัน)

- `LanguageSourceData.AddLanguage(name, code)`: no-op ถ้ามีชื่ออยู่แล้ว; append แล้ว `Array.Resize` ให้ `TermData.Languages/Flags` ทุกตัว → **ช่องใหม่เป็น null ทุก term**; ไม่แตะ dictionary/ไม่ localize
- `AddTerm`: สร้าง `TermData` ขนาดตามจำนวนภาษา และเพิ่มทั้ง `mTerms`+`mDictionary`
- `TermData.SetTranslation(idx, text, spec)`: เขียน `Languages[idx]` ตรงๆ ไม่ trigger UI → ต้อง `LocalizeAll` เอง
- `LocalizationManager.CurrentLanguage` setter: ถ้าไม่มี source ไหนรองรับภาษา → **เงียบ ไม่ throw** (ต้องมี Thai ใน source ก่อนเสมอ)
- `TryGetTranslation` หยุดที่ **source แรกที่คืน true** → source ที่มีไทยแต่ไม่มีคำแปลแล้ว fallback อังกฤษ จะบัง source ถัดไป — **เหตุผลเชิงโครงสร้างที่ต้อง inject ไทยทุก source** (ตรงกับ B-15/B-94)
- `LocalizationManager.AddSource` เป็น `internal` — source ใหม่ register ผ่าน `LanguageSourceData.Awake()`/scene sources; `Sources` เป็น live list
- `UpdateDictionary(force:true)` อาจ trigger `SaveLanguages(true)` (เขียน/ถอนภาษาที่ไม่ใช้) — ห้ามเรียกพร่ำเพรื่อ
- **"LOCALIZATION TAG NOT FOUND"** ไม่มีใน I2 upstream — เป็นข้อความของเกม (ยังไม่ยืนยันที่มา)
- **async loading:** ไม่พบ API async ใน I2 upstream รุ่นที่ตรวจ — พฤติกรรม "source ที่ 2 โผล่หลัง boot" ของ 1.1.2a น่าจะมาจากการ register source ตามเวลา (ยังไม่ยืนยัน)

## Unity 2022.3 / TextMeshPro 3.0.6

- `TMP_FontAsset.CreateFontAsset` มี overload `(Font)` และแบบระบุ `samplingPointSize, atlasPadding, renderMode, width, height, AtlasPopulationMode` — [API docs](https://docs.unity3d.com/Packages/com.unity.textmeshpro@3.0/api/TMPro.TMP_FontAsset.html)
- **ยืนยันสาเหตุที่ dynamic OS font ใช้ไม่ได้:** `CreateFontAsset` ข้างในเรียก `FontEngine.LoadFontFace(Font, int)` ซึ่งต้องการฟอนต์ Unity แบบ Dynamic + Include Font Data; `Font.CreateDynamicFontFromOSFont` ไม่มีข้อมูลฟอนต์ → fail — ทางแก้ที่ใช้ได้จริงคือ patch ให้โหลดจาก file path (วิธีของ mod #1) หรือ `LoadFontFace(path/bytes)` แล้วประกอบ asset เอง (มีรายงานว่าวิธีประกอบเองเปราะในบาง Unity → ให้ mod #1 เป็น parity)
- Fallbacks: `TMP_FontAsset.fallbackFontAssetTable` (mutate ได้) vs `TMP_Settings.fallbackFontAssets` (global, read-only property) — runtime asset ต้องถูกเพิ่มเข้า list เอง (mod #1 เลือก per-asset ทุกตัว)
- **ไม่มี GPOS/shaping:** TMP 3.0.6 มีแค่ `glyphPairAdjustmentRecords` (kerning) — ยืนยันความจำเป็นของ PUA substitution ([SaladLab ThaiFontAdjuster](https://github.com/SaladLab/Unity3D.ThaiFontAdjuster))

## รายการที่ยังไม่ยืนยัน (ห้ามใช้ตัดสินใจแบบเด็ดขาด)

1. ที่มาของ `_FF` suffix
2. เวอร์ชัน I2 ในเกมจริง และกลไก async ของ 1.1.2a
3. ที่มาของข้อความ "LOCALIZATION TAG NOT FOUND"
4. วิธี `LoadFontFace(byte[])` + ประกอบ `TMP_FontAsset` เองบน Unity 2022.3 โดยเฉพาะ
