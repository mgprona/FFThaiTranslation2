# BEHAVIOR_SPEC — FFThaiTranslation2

**สถานะ:** APPROVED (2026-09-19)
**ขอบเขต:** feature parity กับ mod #1 — ไม่มีฟีเจอร์ใหม่ใน v1
**แหล่งที่มา:** requirements archaeology จาก `C:\Users\MennzKTR\repo\FFThaiTranslation` (src/Main.cs + doc/KNOWLEDGE.md + doc/THAI_MOD_PLAYBOOK.md + doc/AUDIT_2026-08-29.md + git history) — ไม่คัดลอกโค้ด, เป็นข้อกำหนดพฤติกรรมเท่านั้น
**วิธีใช้:** ทุกข้อมีรหัส `B-xx` ใช้อ้างอิงใน ARCHITECTURE / QA_GATES / tests ได้โดยตรง

> หมายเหตุความน่าเชื่อถือ: ข้อที่มาจากการสังเกตในเกมจริง (behaviour ของ mod #1) ถือเป็นข้อกำหนด; ข้อที่มาจากเอกสาร upstream (MelonLoader/I2/TMP) อยู่ใน `RESEARCH_NOTES.md` และใช้ประกอบการออกแบบเท่านั้น

---

## 1. Injection เข้า I2 และการโหลดแบบ async

- **B-01** ลำดับ init ต้องตายตัว: log version (session marker สำหรับ G5′) → เตรียมฟอนต์ + โหลด cluster map → โหลดข้อมูลคำแปล (ถ้า by-key ว่างให้ bail) → ตั้งค่า preferences (ห้าม throw) → ลง Harmony patches
- **B-02** runtime data 2 ชั้น: by-key (I2 term→ไทย) และ legacy EN→ไทย สำหรับข้อความ non-I2 เท่านั้น — ห้ามป้อนข้อความ I2 เข้า legacy (บั๊ก v3.6.0→v3.7.0)
- **B-03** ทุก scene load ต้อง re-inject เสมอ; injection ต้อง idempotent
- **B-04** มี coroutine injection ได้ทีละ 1 ตัว (`_injectRunning` guard)
- **B-05** readiness probe: reflect `I2.Loc.LocalizationManager.Sources` (static field, IList) → ต้องไม่ null, Count>0, `sources[0]!=null` และ `LanguageSourceData.mLanguages` (public instance field) Count>0; exception = not ready
- **B-06** poll readiness ทุก 0.5s สูงสุด 60 ครั้ง (30s) แล้ว log `[I2] LocalizationManager not ready after 30s — skipping injection (will retry on next scene load / term growth)` + yield break
- **B-07** หลังพร้อม รอ term count นิ่ง: poll 0.5s สูงสุด 120 ครั้ง (~60s), total ต้อง >0 และเท่าเดิม 4 รอบติด (`stable >= 4`) ก่อนเริ่ม inject (กัน 1.1.2a async loader ชน "collection modified")
- **B-08** log `[I2] sources ready — {last} terms across {n} source(s)`
- **B-09** งานทั้งหมดใน coroutine ต้อง try/finally; exception ต้องไม่ฆ่า coroutine แบบเงียบ
- **B-10** `finally` ต้องรีเซ็ต `_injectRunning` เสมอ (timeout/exception) — audit 2026-08-29 major: flag ค้าง = injection ตายทั้ง session
- **B-11** watcher ใน `OnUpdate`: ทุก 5s (`Time.unscaledTime`), ข้ามถ้า `_injectRunning` หรือ `_currentLangProp == null`; ถ้า total เปลี่ยน (`>0 && != _injectedTermTotal`) → log `[I2] term count changed ({old} → {new}) — re-injecting` + StartInjection
- **B-12** types ที่ต้อง reflect: `I2.Loc.LocalizationManager`, `I2.Loc.LanguageSourceData`, `I2.Loc.TermData`; หาย → `[I2] Required types not found` + abort
- **B-13** ไม่มี source → `[I2] No source available` + abort
- **B-14** reflected members: TermData fields `TermType`, `Languages`, `Term`; LanguageSourceData fields `mTerms`, `mLanguages`
- **B-15** ต้อง inject ทุก source ใน `Sources` (ไม่ใช่แค่ตัวแรก); source เสียหาย → log + ข้ามเฉพาะตัวนั้น
- **B-16** `AddThaiLanguage` idempotent: ถ้า `mLanguages[i].Name == "Thai"` คืน index เดิม
- **B-17** ไม่งั้น invoke `AddLanguage(string)` แบบ void — วัดสำเร็จจาก `mLanguages.Count` delta; throw → `[I2] AddLanguage threw: ...`
- **B-18** fallback manual: `Activator.CreateInstance` + ตั้ง `Name="Thai"`, `Code="th"` + `mLangs.Add`; ล้มเหลว → `[I2] Manual add failed` + คืน -1
- **B-19** เฉพาะ term ที่ `TermType == 0` (Text); อื่นๆ ข้าม
- **B-20** term ที่ `Languages` null/ว่าง ข้าม
- **B-21** ถ้า `langs.Length <= thaiIdx` ต้องขยายอาเรย์เป็น `thaiIdx+1` ด้วย `Array.Copy` ก่อนเขียน
- **B-22** ลำดับเลือกข้อความต่อ term: (1) by-key exact match (2) ถ้าช่องไทยว่างและ `langs[0]` ไม่ว่าง → คัด EN ใส่ช่องไทย (fallback) — ห้ามปล่อยว่าง
- **B-23** exception ต่อ term ต้องถูกจับ log `[I2] term error:` แค่ 5 ครั้งแรก แล้วไปต่อ
- **B-24** chunk 500 terms ต่อ 1 frame (`yield return null`) — กันเกมค้าง 8 วิ
- **B-25** snapshot `mTerms` ด้วย `CopyTo` ก่อนวนเสมอ (async mutate)
- **B-26** yield 1 ครั้งระหว่าง source
- **B-27** log ต่อ source: `[I2] source {s}: Thai @ {idx} | terms {n} | expanded {e} | by-key {k} | fallback {f}`
- **B-28** log รวม `[I2] TOTAL by-key {b} | fallback {f} | expanded {e} | errors {n}`; ถ้า by-key+fallback = 0 → warning `[I2] nothing injected — term data may have changed, check dump`
- **B-29** หลัง inject: เก็บ total ลง `_injectedTermTotal` → dump missing terms → cache `CurrentLanguage` property + flag `_currentLangIsThai` → apply saved language
- **B-30** ทุกการเข้าถึง type ของเกมใช้ reflection (`AccessTools.TypeByName`) — member หายต้อง degrade ด้วย log ไม่ใช่ crash

## 2. UI เลือกภาษา + persistence

- **B-31** MelonPreferences: category `FFThaiTranslation2`, entry `LastLanguage` (string) — ใช้ `HasEntry`/`CreateEntry` เท่านั้น (ML 0.7.0 `GetEntry<T>` คืน null ถ้าไม่มี; `CreateEntry` ซ้ำจะ throw)
- **B-32** setup preferences ต้อง try/catch ห้าม throw (ถ้า throw = Harmony ทั้งหมดไม่ถูกติดตั้ง = ม็อดพิการครึ่งตัว)
- **B-33** log `[PREF] Last language: ...` หรือ `(none)`
- **B-34** `ApplyLastLanguage` หลัง injection ทุกครั้ง: ข้ามถ้า prop/entry null, saved ว่าง, หรือตรงกับปัจจุบัน; ไม่งั้นตั้ง `CurrentLanguage = saved` + sync flag + `SyncGameLanguagePref`
- **B-35** `SaveLanguage`: ข้ามถ้า entry null/ว่าง/เดิม; ตั้งค่า + `MelonPreferences.Save()` + log + sync เกม
- **B-36** `SyncGameLanguagePref`: reflect `SettingsManager` → static property `Instance` (walk base types) → instance property `currentLanguage` (walk base types) → set; ขาดชิ้นไหน log เฉพาะทาง ไม่ throw
- **B-37** `SaveCurrentLanguage` lazily resolve property แล้ว save
- **B-38** Harmony patches (guard null ทุกจุด, Harmony ID แยกของ v2): (a) `TMP_Text.text` setter postfix (b) `UISettingsPanel.SetInitialState` postfix (c) `UISettingsPanel.SetLanguageToggles` postfix (d) `SetLanguageDropdown.OnValueChanged` postfix
- **B-39** dropdown หน้า start screen ต้อง sync flag + save (บั๊ก v3.5.0: อยู่บน English ไม่ได้)
- **B-40** toggle ต้องอ่าน instance fields `english` (Toggle) + `languageToggleGroup` (ToggleGroup); หาย → เงียบ
- **B-41** ถ้ามี toggle ไทยแล้ว (เปิด panel ซ้ำ) แค่ re-sync แล้ว return
- **B-42** clone GameObject ของ `english` ใต้ parent เดียวกัน, name `"Thai"`, ผูก group, `isOn=false`
- **B-43** ลบ `I2.Loc.Localize` ทุกตัวใน clone แล้วตั้ง `TMP_Text.text = "ไทย"` ทุก child
- **B-44** `RemoveAllListeners()` บน clone แล้วผูก listener ใหม่: ทำงานเฉพาะ `on==true`; เรียก method เกม `OnLanguageToggleValueChanged` (ถ้ามี) ไม่งั้น set `CurrentLanguage="Thai"` ตรงๆ; แล้ว sync + save
- **B-45** native toggle fields 15 ตัว: `english, german, french, italian, korean, spanish, chineseSimplified, chineseTraditional, russian, polish, swedish, czech, portuguese, japanese, ukrainian`
- **B-46** สัญญาลำดับ listener: listener ของม็อดรันก่อนของเกมตอนคลิก (ถูกผูกใน SetInitialState postfix ก่อน AddListeners) → ต้องเซฟจาก `toggle.gameObject.name` เท่านั้น ห้ามอ่าน `CurrentLanguage` ณ จุดนั้น (บั๊ก v3.5.1)
- **B-47** ม็อดห้ามสลับเป็นไทยเองโดยไม่มีการเลือกจากผู้เล่น
- **B-48** log `[LANG] Thai toggle added`; ทั้ง method มี try/catch
- **B-49** `SyncThaiToggleToCurrentLanguage`: set flag, `SetIsOnWithoutNotify`, ถ้าไทย → ปิดติ๊ก native ทั้ง 15
- **B-50** hot path: แคช `_currentLangIsThai`/property — ห้าม reflect ต่อ text set

## 3. ฟอนต์และ TMP fallback

- **B-51** แตกฟอนต์ embedded 10 น้ำหนัก (`Sarabun-{Style}-thai.ttf`) ทุก launch ไปที่ `Mods/_FFThai2Cache/` (อิง `Assembly.Location`) — เขียนทับเสมอ; *(mod #1 ใช้ `_FFThaiCache` — v2 ต้องแยกเพื่อ coexistence)*
- **B-52** resource หาย/แตกพลาด = log + ไม่ fatal
- **B-53** cache อยู่กับ DLL (ไม่ใช่ UserData) เพื่อกันผู้ใช้แก้และให้ Workshop update มีผลทันที
- **B-54** coroutine ฟอนต์เริ่มครั้งเดียวต่อ session (guard ก่อน spawn) รอ 2s แล้วสแกน + สแกนซ้ำเมื่อโหลด scene (`OnSceneWasLoaded`) / เปิดหน้า Settings (`SetInitialState`) พร้อม fallback ทุก 30s ใน `OnUpdate` (`FontService.Tick`) เพื่อจับฟอนต์ที่สร้างภายหลัง
- **B-55** ไม่มี system font fallback (ใช้ 10 น้ำหนักที่ฝังใน DLL เท่านั้น); ถ้าไม่มี Regular → `[FONT] No Thai font available`
- **B-56** สร้าง asset: `new Font(path)` → `TMP_FontAsset.CreateFontAsset(f, 90, 9, SDFAA, 1024, 1024, Dynamic)`; sampling 90 เป็นค่าวิกฤต (สูงกว่า = เบลอ)
- **B-57** ตั้งชื่อ `FFThai-{Style}` + `DontDestroyOnLoad`
- **B-58** ลงทะเบียน fallback กับ `Resources.FindObjectsOfTypeAll<TMP_FontAsset>()` ทุกตัว (ไม่ใช่ `TMP_Settings.fallbackFontAssets`) + log จำนวน

## 4. PUA Shaper *(SUPERSEDED — ถูกแทนด้วย HarfBuzz cluster pipeline ใน `doc/history/2026-09-21-font-cluster-overhaul-design.md` และ `doc/FONT_PIPELINE.md`; คงข้อด้านล่างไว้เป็นประวัติอ้างอิงเทียบ mod #1)*

- **B-59** `ContainsThai` = U+0E00–0E7F; `AlreadyAdjusted` = U+F700–F71A
- **B-60** ไม่มีไทย = คืนเดิม; ไม่งั้น single-pass StringBuilder
- **B-61** class ตัวอักษร: `IsBase`=0E01–0E2F/0E30/0E40/0E41; `IsBaseDesc`=0E0E/0E0F/0E0D/0E10; `IsBaseAsc`=0E1B/0E1D/0E1F/0E2C; `IsTop`=0E48–0E4C; `IsLower`=0E38–0E3A; `IsUpper`=0E31/0E34/0E35/0E36/0E37/0E47/0E4D
- **B-62** วรรณยุกต์บนฐานปกติ: ถ้าถูก ำ(0E33)/ํ(0E4D) ตาม → คงรูปยก default (น้ำ ห้ามจม); ไม่งั้น `+ (F70A−0E48)`
- **B-63** วรรณยุกต์บนฐานมีหาง: ถ้ามี ำ/ํ ตาม → `+ (F713−0E48)` + append F711 + วรรณยุกต์ + ถ้าเป็น ำ ให้ append `า`(0E32) **และบริโภค ำทิ้ง** (C# `i += 1` ใน for = ข้าม 2 ตัว؛ port ต้องเทียบเท่า); ไม่งั้น `+ (F705−0E48)`
- **B-64** วรรณยุกต์ตามหลังสระบนที่อยู่บนฐานมีหาง → `+ (F713−0E48)`
- **B-65** สระบนบนฐานมีหาง: 0E31→F710, 0E34→F701, 0E35→F702, 0E36→F703, 0E37→F704, 0E4D→F711, 0E47→F712
- **B-66** สระล่างหลังฐานมีหางล่าง → `+ (F718−0E38)`
- **B-67** 0E0D+สระล่าง → F70F; 0E10+สระล่าง → F700
- **B-68** หาฐานของวรรณยุกต์ให้ถอยข้ามสระล่าง 1 ตัว (i−1, ไม่งั้น i−2)
- **B-69** PUA มี 27 glyphs U+F700–F71A ตาม KNOWLEDGE.md §216-226
- **B-70** ค่า tune ต่อฟอนต์ (Sarabun `default_shift_up=303`, F710=-240 ฯลฯ) ห้าม "optimize" โดยไม่มีหลักฐานระดับพิกเซล

## 5. ข้อความ non-I2 + diagnostics

- **B-71** patch `TMP_Text.text` property setter (postfix) — ต้องหาผ่าน `AccessTools.PropertySetter`
- **B-72** text null/ว่าง = return ทันที
- **B-73** ทาง non-I2: เฉพาะตอนภาษาไทย + มี dict + ไม่มีไทยในข้อความ + len<64 + exact match → set `AdjustThaiText(translated)`
- **B-74** diagnostic `[EN?]`: ภาษาไทย + ไม่มีไทย + 3≤len<64 + ไม่มี `{`/`<`/`\n` + มีตัวอักษร + chars อยู่ในชุดที่อนุญาต → log ครั้งเดียวต่อข้อความ (HashSet)
- **B-75** ถ้ามีไทยและยังไม่ adjusted → adjust + เขียนกลับเฉพาะเมื่อเปลี่ยน
- **B-76** PUA guard กัน postfix วนซ้ำ
- **B-77** hot path: ห้าม reflection, exact match เท่านั้น, แคช flag
- **B-78** legacy dict ใน v2 ถูกสร้างใหม่ (blind translation) — โครงสร้างเดิมมี 568 entries, ซ้ำ 13 keys, ชนกับ glossary ~67 จุด; v2 ต้องมี schema ที่กันปัญหานี้ (ดู TRANSLATION_SYSTEM)

## 6. Missing-terms dump

- **B-79** หลัง inject ทุกครั้ง: วนทุก source, เฉพาะ `TermType==0`, key ไม่ว่าง, ไม่อยู่ใน by-key
- **B-80** ตัด keys ที่ขึ้นต้น `VillagerNames`, `SettlementNames`, `MilitaryCompanyNames` (ห้ามตั้ง filter ตาม prefix อื่น — เคยทำแล้วตัด event จริงหาย)
- **B-81** value = `langs[0]` หรือ `""`; sorted, indented JSON; เขียนทับทุกครั้ง
- **B-82** path `{BaseDirectory}/UserData/ffthai2_missing_terms.json` + log จำนวน; *(mod #1 ใช้ `ffthai_missing_terms.json` — v2 ต้องแยกไฟล์)*

## 7. Distribution / packaging

- **B-83** single-DLL: ฝังฟอนต์ + ข้อมูลคำแปลทั้งสองชั้นเป็น embedded resources
- **B-84** resource หาย → load ว่าง + ถ้า by-key ว่างให้ bail ก่อน preferences/Harmony
- **B-85** (v2 ต้องแก้) build ฝั่ง mod #1 มี conditional embed + clean checkout เสี่ยง DLL ไม่มีคำแปล — v2 ต้อง fail build ถ้าข้อมูลหาย
- **B-86** (v2 ต้องแก้) OutputPath/deploy ของเดิม fix เป็น bin\Release เสมอรวม Debug — v2 แยก config ให้ถูก
- **B-87** ชื่อ deploy (sideload) = ชื่อ assembly ตรงๆ (`FFThaiTranslation2.dll`); **ชื่อไฟล์ upload Workshop = `FFThaiTranslation.dll`** (ชื่อเดิมของ mod #1 เพื่อทับไฟล์ผู้ใช้เดิม — ดู RELEASE_PLAN §1); ชื่อที่มี suffix แปลกๆ ใน Mods คือของ Workshop ไม่ใช่ deploy name (หมายเหตุ: ที่มาของ `_FF` ไม่ยืนยัน — ดู RESEARCH_NOTES)
- **B-88** version string มี 3 จุด (csproj, MelonInfo, log) — v2 คงหลักการเดิม
- **B-89** `MelonGame("Crate Entertainment", "Farthest Frontier")`; Harmony ID ของ v2 ต้องไม่ชนกับ mod #1 (`com.mennz.ffthai` เดิม)
- **B-90** Workshop: **อัปทับ item เดิม `3721110458`** (in-place replacement, v4.0.1+); อัปโหลด manual ผ่าน Mod Uploader (select existing mod); metadata คงเดิม; rollback = อัป DLL mod #1 v3.7.1 กลับ
- **B-91** coverage claim ต้อง derive จากเครื่องมือใน `tools/` เสมอ ห้าม hardcode ในเอกสารหลายที่โดยไม่มี source
- **B-92** runtime ต้อง self-sufficient จาก DLL เท่านั้น (ผู้เล่นไม่จัดการไฟล์)

## 8. ข้อจำกัดจากเวอร์ชันเกม / แพลตฟอร์ม

- **B-93** 1.1.2a โหลด I2 async + มี source ที่ 2 โผล่หลัง boot → inject ทุก source + snapshot
- **B-94** I2 resolve term ต่อ source ของตัวเอง → ภาษาไทยต้องอยู่ใน `mLanguages` ของทุก source
- **B-95** runtime term total มากกว่าที่แงะจาก binary ~23 keys → ต้องมี dump path ชดเชย
- **B-96** UI window ใหม่ spawn source/term กลางเซสชันได้ → ต้องมี watcher re-inject
- **B-97** ML 0.7.0: `GetEntry<T>` คืน null เมื่อไม่มี; `CreateEntry` ซ้ำ throw (ยืนยันจาก source แล้ว)
- **B-98** `UISettingsPanel` เป็น hardcoded 15 toggle + switch ใน `SetLanguageToggles` fallback เป็นอังกฤษเมื่อเจอภาษาที่ไม่รู้จัก → postfix จำเป็น
- **B-99** เกม persist ภาษาผ่าน `SettingsManager.currentLanguage` (PlayerPrefs) และ restore ทุก boot → ต้อง sync ตลอด
- **B-100** I2 types อยู่ใน `Assembly-CSharp.dll` ไม่มี reference assembly → reflection เป็นทางเลือกเชิง resilience; member หาย = degrade
- **B-101** TMP 2022.3 ไม่มี GPOS/shaping → PUA substitution เป็นสิ่งจำเป็น
- **B-102** injection idempotent ภายใต้ scene load ซ้ำและ apply ซ้ำ
- **B-103** (v2 ต้องแก้) mod #1 ยัง inject ต่อได้แม้ `LoadTranslations` ล้มเหลว → v2 ต้อง gate
- **B-104** (v2 ต้องแก้) liveness: ห้าม flag ค้าง; font fallback ต้องครอบฟอนต์ที่เกิดทีหลัง (audit §5.1)

---

## Acceptance criteria (parity กับ mod #1)

1. **Coverage:** 100% ของ keys ทั้งหมดที่ runtime เห็น (baseline = จำนวน by-key ใน `README.md` + runtime-only keys) — นับจาก progress tool ของ v2 เท่านั้น
2. **Typography:** shaper ผ่าน parity test C#↔Python บน corpus 100% และฟอนต์ผ่าน collision test ครบทุกเคสที่กำหนด
3. **UI:** toggle "ไทย" ปรากฏ/ติ๊กถูก/สลับได้ทั้งจาก Settings และ start screen; ค่าคงอยู่หลัง restart; สลับกลับอังกฤษได้ (บั๊ก v3.5.0/3.5.1 ห้ามกลับมา)
4. **Logs:** ต้องเห็น `[I2] TOTAL by-key` ตามจำนวนจริง, `[LANG]`, `[FONT]` ครบ; ไม่มี "LOCALIZATION TAG NOT FOUND"
5. **Runtime:** ไม่มี flag ค้าง, ไม่มี exception หลุด, ไม่มี freeze (chunk ทำงาน)
6. **Distribution:** DLL เดียว, resource ครบ, deploy hash ตรง, ติดตั้งกับ mod #1 แยกกันเท่านั้น

## ช่องว่างที่ v2 ต้องแก้ (เพิ่มจาก parity — ยืนยันในรีวิวนี้)

- **G-01** gate injection บนผลโหลดข้อมูล (B-103)
- **G-02** font fallback สำหรับฟอนต์ที่ถูกสร้างหลังรอบสแกน (B-104)
- **G-03** build ต้อง fail ถ้าข้อมูลคำแปล/ฟอนต์ฝังไม่ครบ (B-85) และแยก config output ให้ถูก (B-86)
- **G-04** coverage ต้องมีนิยามเดียว: runtime universe vs binary-extracted universe (B-91/B-95) — เอกสารห้ามมีตัวเลขตายตัวหลายชุด
- **G-05** legacy dict schema ใหม่กัน duplicate/conflict (B-78) — รายละเอียดใน TRANSLATION_SYSTEM
- **G-06** `pua_adjust.py` drift: ลำดับ [ฐานมีหาง][วรรณยุกต์][ำ] — ต้องมี parity gate ตั้งแต่ commit แรกของ shaper
