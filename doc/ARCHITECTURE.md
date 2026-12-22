# ARCHITECTURE — FFThaiTranslation2

**สถานะ:** UPDATED (2026-12-22) — Typography เป็น cluster pipeline (2026-09-23); ซิงก์กับโค้ด v4.0.3 + PerfProbe
(ดีไซน์: `doc/history/2026-09-21-font-cluster-overhaul-design.md`; pipeline: `FONT_PIPELINE.md`)
**อ้างอิง:** `BEHAVIOR_SPEC.md` (B-01..B-104, G-01..G-06) — B-59..B-70 (PUA-27 rule engine) ถูกแทนด้วย cluster encoder
**หลักการ:** modules ชัดเจน + เจ้าของ state คนเดียว + reflection จำกัดจุด + QA รวมในโครงสร้าง — **ไม่มี DI container / interface เพื่อความสวย** (interface ใช้เฉพาะรอยต่อที่พิสูจน์ได้ว่าจำเป็น)

---

## 1. Identity & ค่าคงที่ของ v2

| ค่า | v2 | หมายเหตุ |
|---|---|---|
| Assembly / deploy name | `FFThaiTranslation2` | ห้ามใช้ชื่อ assembly ของ mod #1 (กัน MelonLoader de-dup) |
| Workshop item | `3721110458` (item เดิมของ mod #1) | อัปทับ payload ชื่อ `FFThaiTranslation.dll` (ชื่อเดิม เพื่อทับไฟล์ผู้ใช้) |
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
├── Plugin.cs                     [Entry] MelonMod lifecycle + composition root + conflict guard กับ mod #1 (`HasConflictingMod1` → log `[CONFLICT]` แล้ว bail)
├── Core/
│   ├── ModLog.cs                 จุดเดียวที่ถือ MelonLogger.Instance + prefix helpers
│   ├── PerfProbe.cs              วัดเวลา tick/hook — คอมไพล์เฉพาะ `-p:PerfProbe=true` (release ไม่มี; ดู AGENTS.md)
│   ├── GameBridge.cs             reflection ทั้งหมด (I2 + เกม) — API null-safe
│   ├── PreferencesStore.cs       MelonPreferences + sync SettingsManager (ห้าม throw, B-32)
│   ├── TranslationStore.cs       โหลด/ถือข้อมูล 2 ชั้น + lookup (B-02, B-22, B-78)
│   └── LanguageState.cs          เจ้าของ CurrentLanguage handle + cache IsThai (B-29/B-50)
├── Typography/
│   ├── ThaiClusterEncoder.cs     PURE longest-match ไทย → PUA (ห้ามอ้าง Unity/ML) — แทน ThaiTextShaper (B-59..B-70)
│   ├── TmpFontWeights.cs         PURE map CSS weight → m_FontWeightTable index 1..9 (ห้ามอ้าง Unity/ML)
│   ├── ClusterMap.cs             โหลด `cluster_map.json` (embedded, generated) → Map + MaxKeyLength
│   └── FontService.cs            แตก 10 ฟอนต์ + TMP fallback + weight tables + late-font guard (B-51..B-58, G-02)
├── Localization/
│   ├── I2Injector.cs             coroutine: readiness → stability → inject → watcher (B-03..B-30)
│   └── MissingTermDumper.cs      dump missing keys + exclusions (B-79..B-82)
├── Ui/
│   └── LanguageToggle.cs         สร้าง/ซิงก์ toggle ไทย + dropdown handling (B-38..B-49)
└── Patches/
    ├── PatchRegistrar.cs         resolve target ผ่าน GameBridge + ติดตั้งแบบ guard (B-38)
    ├── TmpTextPatch.cs           postfix: non-I2 + [EN?] + cluster encoder (B-71..B-77)
    ├── TmpMaterialPatch.cs       postfix: GetFallbackMaterial — คง SDF sharpness/dilate + ชดเชย outline ไทย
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
Typography/ClusterMap ──> Core (ModLog) + Newtonsoft.Json (MelonLoader มีให้) + System.Reflection
ThaiClusterEncoder ──> System.Text เท่านั้น (portable — ใช้ร่วมกับ parity harness)
Core/GameBridge ──> (ไม่มี dependency ในโปรเจกต์ — reflection ล้วน)
```

**กฎเหล็ก:**
- Module ห้ามอ้าง `Plugin` (ห้าม callback กลับ)
- `ThaiClusterEncoder` ห้ามอ้าง Unity/MelonLoader/Harmony/Newtonsoft — เพื่อให้คอมไพล์เข้า net10 harness ได้ตรงๆ (parity gate G2′ ข)
- `ClusterMap` เป็นจุดเดียวที่อ่าน `cluster_map.json` (generated — ห้ามแก้มือ) + แปลง "E000" hex → char จริงก่อนส่งเข้า encoder
- `GameBridge` เป็นจุดเดียวที่ใช้ `AccessTools.TypeByName`/reflection กับ type ของเกม (ยกเว้น `PatchRegistrar` ที่ขอ target จาก GameBridge) — patch target ที่หาไม่เจอ = log แล้วข้าม (degrade ไม่ crash, B-30/B-38)

## 4. State ownership (แก้ปัญหา static กระจายของ mod #1)

| State | เจ้าของ | ใครอ่าน |
|---|---|---|
| by-key dict, non-I2 dict, counts | `TranslationStore` | Patches, I2Injector, Dumper |
| CurrentLanguage PropertyInfo + `IsThai` cache | `LanguageState` | TmpTextPatch (hot path), Toggle, Prefs, Injector |
| MelonPreferences entry + SettingsManager sync | `PreferencesStore` | Injector (apply), Toggle (save) |
| `_injectRunning`, `_injectedTermTotal`, timers, stability loop | `I2Injector` | Plugin (ผ่าน API เท่านั้น) |
| toggle ไทย + native field list | `LanguageToggle` | SettingsPanelPatch |
| `_assets` (10 TMP asset), `_regular`, `_cacheDir`, late-font scan | `FontService` | Plugin |
| `Map` (string→PUA char), `MaxKeyLength` | `ClusterMap` | TmpTextPatch |
| `_encodedGroups`, `_unmapped`, `[EN?]` seen-set | `TmpTextPatch` (private) | Plugin (อ่านผ่าน property สำหรับ log) |

**ห้าม:** มี static flag ซ้ำซ้อนระหว่าง module; ทุก state ที่แชร์ต้องมีเจ้าของเดียวตามตารางนี้

## 5. Reflection policy

- `GameBridge` เปิด API แบบเจตนา (semantic) เช่น `IsI2Ready()`, `GetSources()`, `TotalTerms()`, `EnsureThaiLanguage(source)`, `CurrentLanguage { get; set; }`, `GetSettingsManagerLanguageProperty()`, `GetPanelToggleFields()` — ไม่ปล่อย FieldInfo ดิบออกไปนอก module (ต่างจากร่างเดิมที่เปิด public FieldInfo)
- จุดที่ต้อง FieldInfo ดิบ (injection per-term) ให้ `GameBridge` เปิด method ที่ทำงานให้เสร็จ (`ApplyTermTranslation(...)`) หรือ value-object ขนาดเล็ก — ตัดสินใจตอน implement โดยยึดกฎ: reflection ไม่ออกนอก Core
- ทุก API ต้องไม่ throw: คืน null/false + log ผ่าน `ModLog`
- **ข้อยกเว้นที่ยังไม่ตรงนโยบาย (ติดตามใน #11):** `LanguageState.Prop` ยังคืน `PropertyInfo` ดิบ และ `FontService` reflect `m_FontWeightTable` เอง; `GameBridge.DestroyI2Localize` ยังไม่มี guard

## 6. Harmony patch policy

- **Manual registration เท่านั้น** (ไม่มี `[HarmonyPatch]` attribute, ไม่เรียก `PatchAll`) — เพราะ MelonLoader 0.7.0 auto-patch ทุก attribute ใน assembly; การติดตั้งแบบ manual ทำให้ resolve target ทีละตัวและข้ามตัวที่หาไม่เจอได้ (degrade ไม่ crash) — **assembly ต้องมี `[HarmonyPatch]` 0 ตัว** เพื่อให้ auto-PatchAll เป็น no-op
- `PatchRegistrar.ApplyAll()` เรียกจาก `Plugin.OnInitializeMelon` หลัง resources/prefs โหลดสำเร็จ (ยกเว้น preference setup ที่ต้อง try/catch เสมอ)
- patch method ทุกตัวต้อง wrap `try/catch` และ log ครั้งเดียวต่อชนิด error (กัน log flood จาก hot path)
  - **ยังไม่ตรง:** `TmpTextPatch.Postfix` จับ exception เงียบ ๆ (ไม่ log) เพื่อไม่ให้ UI พัง
- Harmony ID: `com.mennz.ffthai2`

## 7. Data flow (runtime)

```text
OnInitializeMelon:
  ModLog.Init → log version (G5′ session marker) → HasConflictingMod1 (พบ = [CONFLICT] แล้ว bail) → FontService.ExtractBundledFonts (10 ไฟล์) → ClusterMap.Load
  → TranslationStore.Load (ว่าง → bail ก่อน prefs/patches — B-01/B-84/B-103)
  → PreferencesStore.Init (try/catch) → PatchRegistrar.ApplyAll

OnSceneWasLoaded:
  I2Injector.Start()  +  FontService.EnsureFallbackOnce (guard ภายใน)  +  FontService.ScanNow()

I2Injector coroutine:
  poll ready → wait stable(4×0.5s) → ensure "Thai" in every source
  → snapshot terms → per term: TranslationStore.TryGetByKey | EN fallback
  → chunk 500/frame → totals log → MissingTermDumper.Dump
  → LanguageState.Refresh → PreferencesStore.ApplyLastLanguage

OnUpdate:
  I2Injector.Tick (5s): term growth → re-inject
  FontService.Tick (fallback 30s; สแกนหลักเมื่อโหลด scene / เปิด Settings): ลงทะเบียน fallback + weight table ให้ฟอนต์ที่เกิดใหม่หลังรอบแรก (G-02)
  หลัง 30s ครั้งเดียว: [CMP] encoded groups | unmapped (G5′)

TMP text set (patch postfix):
  LanguageState.IsThai? → TranslationStore.TryGetNonI2 → ThaiClusterEncoder.Encode → set
  ไม่มีไทย → [EN?] diagnostic (ครั้งเดียวต่อข้อความ)
  มีไทยแต่ยังไม่ encoded → encoder เขียนกลับ (PUA แล้ว = IsEncoded → ข้าม)
```

## 8. QA ที่ฝังในสถาปัตยกรรม

| Gate | ที่อยู่ | บังคับใช้ |
|---|---|---|
| Cluster geometric parity (G2′ ก) | `tools/check_cluster_parity.py` — composite ↔ HarfBuzz ทุก cluster × 10 น้ำหนัก | ทุก commit ที่แตะฟอนต์/cluster pipeline |
| Encoder parity (G2′ ข) | `tools/parity_check/` (C# harness — compile `ThaiClusterEncoder.cs` เข้า net10) + `tools/check_encoder_parity.py` (Python ref) | ทุก commit ที่แตะ encoder/map/corpus |
| Build completeness (G-03) | csproj target ตรวจ 13 resource (10 ฟอนต์ + cluster_map + by-key + non-I2) ก่อน embed | ทุก build |
| Translation QA | `tools/check_translations.py` (blockers=0) + coverage tool | ทุก batch แปล / ก่อน commit translations |
| Font pixel collision (G4′) | `tools/check_font_collisions.py --weight all` (intra ±3px / cross HB-cap + 2px) | ทุกครั้งที่แก้ฟอนต์/cluster pipeline |
| Runtime smoke (G5′) | checklist ใน `QA_GATES.md` + `tools/check_runtime_log.py` อ่าน `MelonLoader\Latest.log` (รวม `[CMP] … unmapped: 0`) | ทุก milestone |
| Release gate (G6) | `tools/release_check.py` รวมทั้งหมด + hash deployed DLL | ก่อน tag/Workshop |

## 9. ADR (decisions)

1. **Static modules ไม่ใช้ DI** — ขนาดโปรเจกต์ ~1,000 บรรทัด + Unity/Mono; DI เพิ่มต้นทุนไม่คืนทุน (จุดที่ต้องการทดสอบนอกเกมมีจุดเดียว: encoder ซึ่ง portable อยู่แล้ว)
2. **Reflection กับ type เกม** — resilience ข้าม patch ของเกม (B-30/B-100) แม้ csproj reference `Assembly-CSharp.dll` ได้
3. **Manual patch registration** — เลือก degrade ไม่ crash (B-38) และกัน auto-PatchAll ซ้ำ
4. **Single-DLL + embedded resources** — ข้อกำหนด Workshop (B-83)
5. **net472 + `MelonLoader\net35` reference** — ตาม mod #1 ที่รันจริง; ห้ามเดา net runtime ใหม่
6. **ห้ามแก้ `ThaiClusterEncoder.cs` ให้พึ่ง Unity** — จะทำ parity harness พัง (G-06/G2′ ข)
7. **Version 3 จุดเท่านั้น** (csproj / MelonInfo / log) — ตาม B-88
8. **ชื่อ log prefix คงเดิม** `[I2] [PREF] [LANG] [FONT] [DUMP] [EN?]` + `[CMP]` (encoder) — เพื่อเทียบ log กับ mod #1 ได้ตรงๆ ตอน smoke/switchover
9. **Bake cluster ที่ build time ไม่มี rule engine ใน runtime** — TMP ไม่มี shaping; composite ที่ HB คำนวณถูก bake ต่อน้ำหนัก + encoder longest-match; แลกกับ DLL ~3.07MB (ยอมรับ) เพื่อให้ตำแหน่ง mark แม่นตามเจตนาฟอนต์และพิสูจน์ด้วย G2′/G4′

## 10. Traceability (B → module)

| กลุ่ม B | Module หลัก |
|---|---|
| B-01..B-30 | I2Injector, GameBridge, TranslationStore, LanguageState |
| B-31..B-50 | PreferencesStore, LanguageToggle, SettingsPanelPatch, LanguageDropdownPatch, GameBridge |
| B-51..B-58 | FontService |
| B-59..B-70 | **แทนที่**ด้วย cluster pipeline: ThaiClusterEncoder + ClusterMap (B-59/B-60 semantics = `HasThai`/`IsEncoded`/`Encode`; B-62..B-70 rule engine ลบทั้งชุด — ดีไซน์ `history/2026-09-21-font-cluster-overhaul-design.md`) |
| B-71..B-78 | TmpTextPatch, TranslationStore, LanguageState |
| B-79..B-82 | MissingTermDumper |
| B-83..B-92 | csproj + RELEASE_PLAN + QA_GATES |
| B-93..B-104 | พฤติกรรมข้ามโมดูล (ตามหัวข้อด้านบน) |
| G-01 | I2Injector (gate บน Load สำเร็จ) |
| G-02 | FontService.Tick (late-font registry) |
| G-03 | csproj build target |
| G-04 | QA tools (นิยาม coverage เดียว) |
| G-05 | TranslationStore + TRANSLATION_SYSTEM |
| G-06 | ThaiClusterEncoder + encoder parity harness (G2′ ข) + cluster parity (G2′ ก) |
