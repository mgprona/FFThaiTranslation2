# 2026-12-22 — Keep Clarity แพ็กภาษาไทยอัปสตรีม (ประสานงาน sagedragoon79)

## เหตุการณ์

ส่ง PR แพ็กแปลไทยเข้าโปรเจกต์ต้นฉบับอย่างเป็นทางการ: **sagedragoon79/KeepClarity#1**
<https://github.com/sagedragoon79/KeepClarity/pull/1> (fork `mgprona/KeepClarity`, branch `feat/thai-localization`, commit `f1fd4bb`)

เป้าหมาย: คนที่ติดตั้งคอลเลกชัน Full Frontier (Workshop `3735123018`) ร่วมกับโมดนี้ (`3721110458`) ใช้ทั้งสองโปรเจกต์ด้วยกันได้สมบูรณ์ — เกมเป็นไทย แผงตั้งค่ากลางและ UI ของ Keep Clarity เป็นไทย ไม่ต้องรอแก้โค้ดฝั่งใคร

## PR มีอะไร (2 ไฟล์, +375/−3)

1. `src/Localization/KcLoc.cs` — เพิ่ม `"Thai"` ใน `LanguageNames` (เดิม 15 ภาษาของเกม) + ปรับข้อความเตือนที่ hardcode "15"
2. `src/Localization/packs/thai.txt` (ใหม่, 362 เทอม) — ฝัง DLL อัตโนมัติด้วย glob เดิม `Localization\packs\*.txt` ไม่แตะ csproj

## ทำไมเข้ากันได้โดยไม่แก้พฤติกรรมใคร

- โมดเราลงทะเบียน `"Thai"` ใน I2 และซิงก์ `SettingsManager.currentLanguage = "Thai"` อยู่แล้ว (`GameBridge.SyncSettingsManagerLanguage`, B-36)
- `KcLoc.ResolveGameLanguage()` คืน `"Thai"` จาก SettingsManager (เมื่ออยู่ในลิสต์) หรือ I2 fallback — แปลว่าแพ็กไทยถูกหยิบใช้เองเมื่อเกมเป็นไทย ส่วนดรอปดาวน์ Mod Panel Language และ `KcLocalizationApi.SupportedLanguages()` อ่านจาก `LanguageNames` โดยตรง ไม่ต้องแก้เพิ่ม
- ข้อความไทยที่ Keep Clarity เซ็ตบน `TMP_Text` ถูก `TmpTextPatch` (postfix `TMP_Text.text`) encode เป็น cluster PUA และเรนเดอร์ด้วยฟอนต์ไทย fallback จาก `FontService` — ไม่ขึ้นกล่อง เมื่อไม่มีโมดเรา ไทยเข้าได้เฉพาะ override เอง และฟอนต์ vanilla อาจไม่มี glyph ไทย (opt-in ผู้ใช้เลือกเอง; หมายเหตุนี้เขียนไว้ในหัวไฟล์แพ็กแล้ว)
- คีย์ที่ยังไม่แปล fallback เป็นอังกฤษตามดีไซน์ของเขาเอง แพ็กบางส่วนจึงปลอดภัย

## ที่มาของคำแปล (blind ตามกฎข้อ 2)

EN ต้นฉบับดึงจากโค้ดต้นฉบับปัจจุบัน: `RegisterOwnSettings()` (helper K/R/RF/RI/RE/RBK/RU, tip fallback = `CreateEntry` description ตามตรรกะ template ของเขา) + fallback ของ `KcLoc.Tr`/`Format` ทุกจุด + meta จาก `RegisterMod` — ไม่ได้อ่านคำแปลไทยของ mod #1 และไม่ได้แปลจากแพ็กภาษาอื่น ศัพท์ยึด `_glossary.json` (ปุ่มลัด, สิ่งก่อสร้าง, ค่ายป่าไม้, ที่ทำการเมือง, แต้มความรู้ ฯลฯ) ยกเว้น Blueprints (ฟีเจอร์) = แบบผังอาคาร เพื่อไม่ให้ชนกับไอเทม Academy แบบแปลนผัง

ตรวจแล้ว: 362/362 คีย์, placeholder `{0}`/`{1}` ตรง EN ทุกเทอม, ไม่มีค่าว่าง, เหมือน EN เฉพาะชื่อเฉพาะ (Keep Clarity, ป้าย SALV/EXC) · `dotnet build -c Release` ผ่าน (0 error) และยืนยัน `FFUIOverhaul.pack.thai.txt` ฝังใน DLL จริง

## ค้างอยู่

- **รอคำตอบ/merge จาก sagedragoon79** — ข้อความใน PR เสนอเฟส 2 ไว้แล้ว
- **เฟส 2 ทั้ง fleet (~1,463 เทอม**: SovereignBoons 548, DivineHands 236, WardenOfTheWilds 229, RiversRestored 220, EssentialProvisions 112, ManifestDelivery 48, TheDockmastersDingyBoathouse 30, TendedWilds 28, LootScaling 9, Setup 3) — EN ต้นฉบับแบบทางการต้อง export template จากเกมที่ลงครบทั้งชุด (Ctrl+Alt+F10 ในเกม) หรือดึงจากโค้ดตั้งค่าของแต่ละ repo; ระหว่างนี้ fallback อังกฤษ
- **Smoke test ในเกม** — เปิดเกมผ่าน Steam Play (ห้ามรัน exe ตรง ตาม AGENTS.md) เลือกภาษาไทย เปิดแผงตั้งค่า Keep Clarity เช็กตัว ไทยไม่ขึ้นกล่องและเลย์เอาต์ไม่ล้น แล้วมาอัปเดต PR #1

## อัปเดตวันเดียวกัน — เฟส 2 แปลทั้งเครือแล้ว พักไว้รอผู้ทำยินดี

ตัดสินใจกับเจ้าของโปรเจกต์: แปลทั้งชุดให้ครบเป็นแพ็กเดียวสอดคล้องกัน แต่**พักไว้ก่อน ยังไม่ดันเข้า PR** จนกว่า sagedragoon79 จะตอบรับเฟสแรก (PR #1 ยังเป็นแพ็ก Keep Clarity 362 เทอมเหมือนเดิม)

ไฟล์ต้นฉบับ canonical อยู่ใน repo นี้:

- `translations/upstream/keepclarity/thai.txt` — แพ็กไทยรวม 9 ม็อด **1,845 เทอม** (DivineHands 247, SovereignBoons 554, WardenOfTheWilds 221, RiversRestored 126, EssentialProvisions 120, LiveStockMarket 90, ManifestDelivery 64, TendedWilds 31, TheDockmastersDingyBoathouse 30, KeepClarity 362)
- `translations/upstream/keepclarity/en.txt` — snapshot EN ต้นฉบับ (อ้างอิงอย่างเดียว ห้าม deploy) ดึงจากโค้ดลงทะเบียนของแต่ละ repo (Reg/NewMeta + fallback CreateEntry ตามตรรกะ template ของเขา) รวมสูตร dynamic ของ SovereignBoons (พืช 20×7 + อาคาร 52×1 สร้างจากตารางในโค้ด ไม่เดา)
- ข้ามโดยบันทึกเหตุผล: `LootScaling` (9) + `Setup` (3) ไม่มีซอร์สสาธารณะหา EN ไม่ได้ · pref เก่า 4 ตัวของ WardenOfTheWilds (`CatRatHuntRadius`, `HunterPathKey`, `HuntingBlindGoldUpkeep`, `HuntingBlindRangeBonus`) ถูกลบออกจากซอร์สปัจจุบันแล้ว (handoff ของผู้ทำยืนยัน) จึงตัดออกจากแพ็ก คีย์ที่ขาด fallback อังกฤษตามดีไซน์ของเขา

### รีวิวคุณภาพ (เกณฑ์ S-01–S-10 + glossary)

ตรวจอัตโนมัติครบ 1,845 คีย์: placeholder ตรง EN ทุกเทอม, rich-tag ตรง, ชุดตัวเลขตรง, ไม่มี PUA/ค่าว่าง, ไม่มีคำต้องห้ามใน glossary, ไม่มีคำลงท้ายสุภาพ (S-01) — เจอและแก้แล้ว 9 จุด (เศษอังกฤษหลุด `resolve`/`qualify`/`WaterType`, ตัวเลขเกินจากคำขยาย, `<this key>` ต้องคงรูปเดิม) เหมือน EN เหลือ 13 คีย์เป็นชื่อเฉพาะล็อกไว้ (ชื่อม็อด meta/name, ป้าย SALV/EXC, label ภายใน PersistOwnerFolder) ป้ายยาวเกิน 1.6× EN มี 55 อัน ส่วนใหญ่ชื่อพืช/อาคารไทยยาวโดยธรรมชาติ แผงของเขาห่อข้อความได้จึงรับไว้ (S-08 เป็นแนวทางรีวิว ไม่ใช่ตัวบล็อก) ศัพท์ใหม่ที่ยังไม่อยู่ใน glossary หลัก (เช่น แบบผังอาคาร, ความชำนาญ, ปั๊มวาง) รวบรวมไว้พิจารณาเพิ่มตอนส่งเฟส 2 จริง

### อนาคตแก้คำแปลยังไง

1. แก้ค่าใน `translations/upstream/keepclarity/thai.txt` โดยตรง (ห้ามแตะ key และ `{0}`/`{1}`) — นี่คือที่เดียวที่เป็นความจริง
2. ตรวจ: `python -X utf8 tools/sync_upstream_thai.py --check` (เช็ก key ครบ/placeholder ตรง/ไม่มี PUA)
3. พอผู้ทำยินดี: `python -X utf8 tools/sync_upstream_thai.py --target <KeepClarityClone>/src/Localization/packs` แล้วบิลด์ตรวจฝังแพ็ก + commit เข้า branch ของ PR (หรือ PR ใหม่ถ้า PR #1 merge ไปแล้ว)
4. งานด่วนไม่รออัปสตรีม: ผู้ใช้วางไฟล์เดียวกันที่ `Mods/KCLocalization/thai.txt` ได้เลย disk pack ทับ embedded เสมอ — แต่ต้องรอ `"Thai"` อยู่ใน `LanguageNames` ของบิลด์นั้นก่อน (PR #1) ไม่งั้นตัวโหลดปฏิเสธทั้งไฟล์
