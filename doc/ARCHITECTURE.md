# ARCHITECTURE — FFThaiTranslation2

**สถานะ:** APPROVED (2026-09-19)
**อ้างอิง:** `BEHAVIOR_SPEC.md` (B-01..B-104, G-01..G-06)
**หลักการ:** modules ชัดเจน + เจ้าของ state คนเดียว + reflection จำกัดจุด + QA รวมในโครงสร้าง — **ไม่มี DI container / interface เพื่อความสวย** (interface ใช้เฉพาะรอยต่อที่พิสูจน์ได้ว่าจำเป็น)

---

## 1. Identity & ค่าคงที่ของ v2

| ค่า | v2 | หมายเหตุ |
|---|---|---|
| Assembly / deploy name | `FFThaiTranslation2` | ห้ามใช้ชื่อ mod #1 (กัน MelonLoader de-dup + Workshop ชน) |
| MelonInfo name | `FF Thai Translation 2` | แสดงผลใน console |
| Harmony ID | `com.mennz.ffthai2` | คนละตัวกับ mod #1 |
| Pref category | `FFThaiTranslation2` | entry `LastLanguage` |
| Font cache dir | `Mods/_FFThai2Cache/` | แยกจาก `_FFThaiCache` ของ mod #1 |
| Missing-terms dump | `UserData/ffthai2_missing_terms.json` | แยกไฟล์ |
| ภาษาใน I2 | `"Thai"` (เหมือนเดิม) | ต้องมีในทุก source |

> **Hard rule:** ห้ามติดตั้ง mod #1 + #2 พร้อมกันใน `Mods\` (ชน I2/TMP/toggle) — ดู AGENTS.md

## 2. Module map

```text
src/
├── Plugin.cs                     [Entry] MelonMod lifecycle + composition root (ไม่มี business logic)
├── Core/
│   ├── ModLog.cs                 จุดเดียวที่ถือ MelonLogger.Instance + prefix helpers
│   ├── GameBridge.cs             reflection ทั้งหมด (I2 + เกม) — API null-safe
│   ├── PreferencesStore.cs       MelonPreferences + sync SettingsManager (ห้าม throw, B-32)
│   ├── TranslationStore.cs       โหลด/ถือข้อมูล 2 ชั้น + lookup (B-02, B-22, B-78)
│   └── LanguageState.cs          เจ้าของ CurrentLanguage handle + cache IsThai (B-29/B-50)
├── Typography/
│   ├── ThaiTextShaper.cs         PURE PUA shaper — portable C# (ห้ามอ้าง Unity/ML) (B-59..B-70)
│   └── FontService.cs            แตกฟอนต์ + TMP fallback + late-font guard (B-51..B-58, G-02)
├── Localization/
│   ├── I2Injector.cs             coroutine: readiness → stability → inject → watcher (B-03..B-30)
│   └── MissingTermDumper.cs      dump missing keys + exclusions (B-79..B-82)
├── Ui/
│   └── LanguageToggle.cs         สร้าง/ซิงก์ toggle ไทย + dropdown handling (B-38..B-49)
└── Patches/
    ├── PatchRegistrar.cs         resolve target ผ่าน GameBridge + ติดตั้งแบบ guard (B-38)
    ├── TmpTextPatch.cs           postfix: non-I2 + [EN?] + shaper (B-71..B-77)
    ├── SettingsPanelPatch.cs     postfix: SetInitialState / SetLanguageToggles (B-40..B-43, B-49)
    └── LanguageDropdownPatch.cs  postfix: SetLanguageDropdown.OnValueChanged (B-39)
```

## 3. Dependency direction (บังคับ)

```text
Plugin ──> Localization, Ui, Typography, Core, Patches
Patches ──> Typography, Core (รวม TranslationStore), Ui (LanguageToggle เท่านั้น)
Ui ──> Core
Localization ──> Core
Typography/FontService ──> Core (ModLog) + Unity
Core/GameBridge ──> (ไม่มี dependency ในโปรเจกต์ — reflection ล้วน)
ThaiTextShaper ──> System.Text เท่านั้น (portable — ใช้ร่วมกับ parity harness)
```

**กฎเหล็ก:**
- Module ห้ามอ้าง `Plugin` (ห้าม callback กลับ)
- `ThaiTextShaper` ห้ามอ้าง Unity/MelonLoader/Harmony — เพื่อให้คอมไพล์เข้า net10 harness ได้ตรงๆ
- `GameBridge` เป็นจุดเดียวที่ใช้ `AccessTools.TypeByName`/reflection กับ type ของเกม (ยกเว้น `PatchRegistrar` ที่ขอ target จาก GameBridge) — patch target ที่หาไม่เจอ = log แล้วข้าม (degrade ไม่ crash, B-30/B-38)

## 4. State ownership (แก้ปัญหา static กระจายของ mod #1)

| State | เจ้าของ | ใครอ่าน |
|---|---|---|
| by-key dict, non-I2 dict, counts | `TranslationStore` | Patches, I2Injector, Dumper |
| CurrentLanguage PropertyInfo + `IsThai` cache | `LanguageState` | TmpTextPatch (hot path), Toggle, Prefs, Injector |
| MelonPreferences entry + SettingsManager sync | `PreferencesStore` | Injector (apply), Toggle (save) |
| `_injectRunning`, `_injectedTermTotal`, timers, stability loop | `I2Injector` | Plugin (ผ่าน API เท่านั้น) |
| toggle ไทย + native field list | `LanguageToggle` | SettingsPanelPatch |
| cached font path, late-font registry | `FontService` | Plugin |
| `[EN?]` seen-set | `TmpTextPatch` (private) | — |

**ห้าม:** มี static flag ซ้ำซ้อนระหว่าง module; ทุก state ที่แชร์ต้องมีเจ้าของเดียวตามตารางนี้

## 5. Reflection policy

- `GameBridge` เปิด API แบบเจตนา (semantic) เช่น `IsI2Ready()`, `GetSources()`, `TotalTerms()`, `EnsureThaiLanguage(source)`, `CurrentLanguage { get; set; }`, `GetSettingsManagerLanguageProperty()`, `GetPanelToggleFields()` — ไม่ปล่อย FieldInfo ดิบออกไปนอก module (ต่างจากร่างเดิมที่เปิด public FieldInfo)
- จุดที่ต้อง FieldInfo ดิบ (injection per-term) ให้ `GameBridge` เปิด method ที่ทำงานให้เสร็จ (`ApplyTermTranslation(...)`) หรือ value-object ขนาดเล็ก — ตัดสินใจตอน implement โดยยึดกฎ: reflection ไม่ออกนอก Core
- ทุก API ต้องไม่ throw: คืน null/false + log ผ่าน `ModLog`

## 6. Harmony patch policy

- **Manual registration เท่านั้น** (ไม่มี `[HarmonyPatch]` attribute, ไม่เรียก `PatchAll`) — เพราะ MelonLoader 0.7.0 auto-patch ทุก attribute ใน assembly; การติดตั้งแบบ manual ทำให้ resolve target ทีละตัวและข้ามตัวที่หาไม่เจอได้ (degrade ไม่ crash) — **assembly ต้องมี `[HarmonyPatch]` 0 ตัว** เพื่อให้ auto-PatchAll เป็น no-op
- `PatchRegistrar.ApplyAll()` เรียกจาก `Plugin.OnInitializeMelon` หลัง resources/prefs โหลดสำเร็จ (ยกเว้น preference setup ที่ต้อง try/catch เสมอ)
- patch method ทุกตัวต้อง wrap `try/catch` และ log ครั้งเดียวต่อชนิด error (กัน log flood จาก hot path)
- Harmony ID: `com.mennz.ffthai2`

## 7. Data flow (runtime)

```text
OnInitializeMelon:
  ModLog.Init → FontService.ExtractBundledFont → log version → TranslationStore.Load (ว่าง → bail ก่อน prefs/patches — B-01/B-84/B-103)
  → PreferencesStore.Setup (try/catch) → PatchRegistrar.ApplyAll

OnSceneWasLoaded:
  I2Injector.Start()  +  FontService.EnsureFallback (guard ภายใน)

I2Injector coroutine:
  poll ready → wait stable(4×0.5s) → ensure "Thai" in every source
  → snapshot terms → per term: TranslationStore.TryGetByKey | EN fallback
  → chunk 500/frame → totals log → MissingTermDumper.Dump
  → LanguageState.Refresh → PreferencesStore.ApplyLastLanguage

OnUpdate:
  I2Injector.Tick (5s): term growth → re-inject
  FontService.Tick: ลงทะเบียน fallback ให้ฟอนต์ที่เกิดใหม่หลังรอบแรก (G-02)

TMP text set (patch postfix):
  LanguageState.IsThai? → TranslationStore.TryGetNonI2 → ThaiTextShaper.Adjust → set
  ไม่มีไทย → [EN?] diagnostic (ครั้งเดียวต่อข้อความ)
  มีไทยแต่ยังไม่ adjusted → shaper เขียนกลับ
```

## 8. QA ที่ฝังในสถาปัตยกรรม

| Gate | ที่อยู่ | บังคับใช้ |
|---|---|---|
| Shaper parity (C#↔Python) | `tools/parity_check/` (C# harness — compile `ThaiTextShaper.cs` เข้า net10) + `tools/shaper_ref.py` (Python ref) + `tools/check_shaper_parity.py` (gate) | ทุก commit ที่แตะ shaper/font |
| Build completeness (G-03) | csproj target ตรวจว่า `translations_by_key.json` + non-I2 + font มีจริง/ไม่ว่าง ก่อน embed | ทุก build |
| Translation QA | `tools/check_translations.py` (blockers=0) + coverage tool | ทุก batch แปล / ก่อน commit translations |
| Font pixel collision | `tools/check_font_collisions.py` (all-clean) | ทุกครั้งที่แก้ฟอนต์/profile |
| Runtime smoke | checklist ใน `QA_GATES.md` + `tools/check_runtime_log.py` อ่าน `MelonLoader\Latest.log` ตรวจ log/จำนวน/ข้อความต้องห้าม | ทุก milestone |
| Release gate | `tools/release_check.py` รวมทั้งหมด + hash deployed DLL | ก่อน tag/Workshop |

## 9. ADR (decisions)

1. **Static modules ไม่ใช้ DI** — ขนาดโปรเจกต์ ~1,000 บรรทัด + Unity/Mono; DI เพิ่มต้นทุนไม่คืนทุน (จุดที่ต้องการทดสอบนอกเกมมีจุดเดียว: shaper ซึ่ง portable อยู่แล้ว)
2. **Reflection กับ type เกม** — resilience ข้าม patch ของเกม (B-30/B-100) แม้ csproj reference `Assembly-CSharp.dll` ได้
3. **Manual patch registration** — เลือก degrade ไม่ crash (B-38) และกัน auto-PatchAll ซ้ำ
4. **Single-DLL + embedded resources** — ข้อกำหนด Workshop (B-83)
5. **net472 + `MelonLoader\net35` reference** — ตาม mod #1 ที่รันจริง; ห้ามเดา net runtime ใหม่
6. **ห้ามแก้ `ThaiTextShaper.cs` ให้พึ่ง Unity** — จะทำ parity harness พัง (G-06)
7. **Version 3 จุดเท่านั้น** (csproj / MelonInfo / log) — ตาม B-88
8. **ชื่อ log prefix คงเดิม** `[I2] [PREF] [LANG] [FONT] [DUMP] [EN?]` — เพื่อเทียบ log กับ mod #1 ได้ตรงๆ ตอน smoke/switchover

## 10. Traceability (B → module)

| กลุ่ม B | Module หลัก |
|---|---|
| B-01..B-30 | I2Injector, GameBridge, TranslationStore, LanguageState |
| B-31..B-50 | PreferencesStore, LanguageToggle, SettingsPanelPatch, LanguageDropdownPatch, GameBridge |
| B-51..B-58 | FontService |
| B-59..B-70 | ThaiTextShaper |
| B-71..B-78 | TmpTextPatch, TranslationStore, LanguageState |
| B-79..B-82 | MissingTermDumper |
| B-83..B-92 | csproj + RELEASE_PLAN + QA_GATES |
| B-93..B-104 | พฤติกรรมข้ามโมดูล (ตามหัวข้อด้านบน) |
| G-01 | I2Injector (gate บน Load สำเร็จ) |
| G-02 | FontService.Tick (late-font registry) |
| G-03 | csproj build target |
| G-04 | QA tools (นิยาม coverage เดียว) |
| G-05 | TranslationStore + TRANSLATION_SYSTEM |
| G-06 | ThaiTextShaper + parity harness |
