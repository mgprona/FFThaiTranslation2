# QA_GATES — FFThaiTranslation2

**สถานะ:** UPDATED (2026-09-23) — นิยาม G2′/G4′/G5′ ตาม cluster overhaul
(ดีไซน์: `doc/history/2026-09-21-font-cluster-overhaul-design.md` §6, pipeline: `FONT_PIPELINE.md`)
**หลักการ:** gate ต้องรันด้วยคำสั่งเดียวและตัดสินแบบ deterministic; คนตรวจเฉพาะ visual (ระบุชัด); **gate แดง = หยุด** — ห้าม commit/release จนกว่าจะเขียว; หลักฐานทุกครั้งถูกเก็บ

---

## 1. Gates

| ID | ชื่อ | คำสั่ง | เกณฑ์ผ่าน | ใช้เมื่อ |
|---|---|---|---|---|
| **G1** | Build + completeness | `dotnet build -c Release` | 0 errors/warnings; G-03 ตรวจ **13 resource** (10 ฟอนต์ + cluster_map + by-key + non-I2) ไม่ว่าง/ไม่เสีย (sfnt magic + JSON parse) | ทุก build |
| **G2′ (ก)** | Cluster geometric parity | `python -X utf8 tools/check_cluster_parity.py --all` | ทุก composite แตก components แล้ว `(name, x, y)` + advance == HarfBuzz ต้นทางเป๊ะ; corpus/inventory encodable 100% (ทุกน้ำหนัก) | commit ที่แตะฟอนต์/cluster_map/inventory |
| **G2′ (ข)** | Encoder parity + runtime guards | `python -X utf8 tools/check_encoder_parity.py` | C# `ThaiClusterEncoder` ↔ Python byte-for-byte 100% บน corpus + EDGE_CASES; guard self-test ผ่าน (IsEncoded/HasThai + TMP weight index mapping 9 น้ำหนัก) | commit ที่แตะ encoder/map/ข้อมูล by-key หรือ pure runtime guards |
| **G3** | Translation QA | `python -X utf8 tools/check_translations.py`, `glossary_check.py`, `ingest_non_i2.py --check` | blockers = 0; glossary flags triaged; non-I2 sweep ผ่าน | commit ที่แตะ `translations/` |
| **G4′** | Font collision | `python -X utf8 tools/check_font_collisions.py --weight all` | intra-cluster: 0 composite ที่มี ink เกิน **±3px envelope** ของ HB เอง (HB ซ้อน mark เองได้ 18–29 clusters/น้ำหนัก เช่น ปั — นับเป็น hb-designed ไม่ใช่ fail); cross-cluster: ไม่เกิน px ที่ HB ทำที่ index pair เดียวกัน + **raster envelope 2px**; reference วัดไม่ได้ = strict (ทุก hit = แดง) | commit ที่แตะฟอนต์/cluster pipeline |
| **G5′** | Runtime smoke | checklist §4 + `python -X utf8 tools/check_runtime_log.py` | log ครบ/จำนวนตรง (fonts = จำนวน embedded, by-key/non-I2 เทียบ artifact) + `[CMP] … unmapped: 0` + ไม่มีข้อความต้องห้าม + ไม่มี flood; ภาพ UI ถูกต้อง (รวมตัวหนาแท้) | ทุก milestone (Phase 2+) และก่อน release |
| **G6** | Release | `python -X utf8 tools/release_check.py` | G1–G4′ + deploy hash ตรง + version 3 จุดตรง + workshop assets ครบ (G-03 count derive จาก csproj) | ก่อน tag/อัปโหลด |

## 2. Trigger matrix (เปลี่ยนอะไร → รันอะไร)

| สิ่งที่แก้ | G1 | G2′(ก) | G2′(ข) | G3 | G4′ | G5′ | G6 |
|---|---|---|---|---|---|---|---|
| โค้ด runtime (patch/prefs/UI — ไม่แตะ encoder) | ✔ | — | — | — | — | milestone | — |
| `ThaiClusterEncoder.cs` / `cluster_map.json` / ข้อมูล by-key | ✔ | — | ✔ | — | — | milestone | — |
| `inventory.json` / `cluster_shapes.json` / ฟอนต์ build | ✔ | ✔ | ✔ (corpus ที่ขยาย) | — | ✔ | milestone | — |
| `translations/**`, `_non_i2.json`, glossary | ✔ | — | ✔ (corpus) | ✔ | — | — | — |
| เอกสารเท่านั้น | — | — | — | — | — | — | — |
| ก่อน tag/อัปโหลด | ✔ | ✔ | ✔ | ✔ | ✔ | ✔ | ✔ |

> `tools/render_sheets.py` (visual) รันเมื่อแตะฟอนต์ — ไม่นับเป็น blocking gate แต่เป็นหลักฐาน human review ก่อน release

## 3. Runtime log assertions (`check_runtime_log.py`)

อ่าน `MelonLoader\Latest.log` ของรอบ smoke (ตัดตั้งแต่บรรทัด version ของ session ล่าสุด):

**ต้องมี (บังคับ):**
- `[FONT] Thai assets ready: {n}` — n ต้องเท่ากับจำนวน `assets/fonts/Sarabun-*-thai.ttf` ที่ฝังจริง (tool เทียบให้เอง ไม่ hardcode)
- `[FONT] Thai fallback added to {n} TMP fonts` (n > 0)
- `[FONT] weight tables updated on {n} TMP fonts` (n > 0) — ยืนยันว่าตัวหนาแท้ผูกแล้ว
- `[CMP] encoded groups: {x} | unmapped: 0` — **unmapped ต้องเป็น 0** (กลุ่มไทยที่ไม่ match map = ข้อความจริงหลุด coverage)
- `[I2] TOTAL by-key {N} | … | errors 0` — N ต้องเท่ากับจำนวน key ที่ฝังจริง
- `[LANG] Thai toggle added`
- `[PREF] Applied saved language` (เมื่อมีค่า saved) หรือ `[PREF] Last language: (none)`
- `[OK] {N} by-key + {M} non-I2 translations` — เทียบ artifact จริง

**ต้องไม่มี (forbidden):**
- `Exception`/`[ERROR]`/stack trace — **นับเฉพาะบรรทัดของม็อด** (prefix `[I2] [PREF] [LANG] [FONT] [CMP] [DUMP] [EN?]` และ stack trace ที่ระบุ `FFThaiTranslation2`); log ของเกม/MelonLoader ไม่นับ; `[PERF]` มาจาก PerfProbe build เท่านั้น (`-p:PerfProbe=true`) — ห้ามใช้ build นั้นกับ G5′/release
- `LOCALIZATION TAG NOT FOUND`
- `not ready after 30s`
- `[I2] Required types not found`, `[I2] No source available`
- `[FONT] No Thai font available`
- `[CMP] cluster_map.json not found` / `invalid`

**Flood guard (เพิ่ม 2026-09-20):** บรรทัด (normalize ตัด timestamp) ที่ซ้ำ ≥ 100 ครั้งใน session = แดง — regression test ของ crash 2026-09-20 (TMP setter เรียกซ้ำไม่จำกัด)

> เกณฑ์จำนวนเป็นค่าที่ tool เทียบกับ data จริง ไม่ใช่ตัวเลขตายตัวในเอกสาร (บทเรียน G-04)

## 4. In-game smoke checklist (มนุษย์ + AI ช่วยดูภาพ)

ทำเมื่อ: ทุก milestone ของ Phase 2+ และก่อน release

1. **ติดตั้ง:** ถอน mod #1 ออกจาก `Mods\` ก่อน (hard rule) → วาง DLL v2 → เข้าเกมผ่าน Steam
2. **Language UI:** Settings → Language → เห็น "ไทย"; คลิกแล้วติ๊กถูกย้ายมา; native toggle ถูกปิดติ๊ก
3. **Start screen:** สลับภาษาจาก dropdown ได้; ค่า persist หลัง restart
4. **Typography (cluster):** ไล่ดูคำเสี่ยง (ระบุ codepoint กันสับสน): `น้ำ` (U+0E33 ก่อน U+0E49) / `น้ำ` (U+0E49 ก่อน U+0E33 — คนละ PUA, ต้องวางถูกทั้งคู่), `ป้ำ`, `ป่ำ`, `ญุ`, `ฐุ`, `ฎุ`, `ฝ็`, คำยาว, tooltip สร้างเมือง, ชื่อไอเทม (non-I2)
5. **ตัวหนาแท้:** ข้อความไทยช่วง `<b>` (เช่น ค่าความบันเทิง/tooltip) ต้องหนากว่าปกติจริง ไม่ใช่ faux-bold ทับ; ข้อความน้ำหนักปกติต้องไม่เปลี่ยนหน้าตา
6. **เนื้อหา:** สุ่ม 5-10 หน้าจอ (เมนู, ตั้งค่า, สร้างเมือง, บทเรียน) — ไม่มีข้อความอังกฤษหลุดในจุดที่แปลแล้ว, ไม่มีช่องว่าง/แท็กแสดงเป็นข้อความ
7. **Log:** G5′ assertions ผ่านทั้งหมด (รวม `unmapped: 0`)
8. **บันทึกหลักฐาน:** ภาพหน้าจอ + log excerpt → `doc/releases/vX.Y.Z.md` (release, committed) และ `dump/gates/<timestamp>/` (หลักฐานดิบ, gitignored)

## 5. หลักฐาน (evidence)

- Auto gates: เขียนผลลง `dump/gates/<timestamp>/` (gitignored) — G4′ เขียน report + ภาพเคส fail, G5′ เขียน g5_result.json
- Release: สรุปผล + hash + log excerpts เก็บใน `doc/releases/vX.Y.Z.md` (committed)
- ทุก commit message ที่อ้าง gate เขียว ให้ระบุ gate + ผล (เช่น `G3 blockers=0`)

## 6. นโยบาย waiver

- gate ไหนไม่ผ่านแล้วจำเป็นต้อง commit/release: **ต้องได้รับอนุมัติจากผู้ใช้** และบันทึกเหตุผลใน commit message (`waiver: G4′ pending font regen`) — ห้ามยกเว้นเงียบๆ
- ข้อยกเว้นที่รู้อยู่แล้ว (known-legit) ต้องอยู่ในรายการที่ tool ประกาศอย่างชัดเจนเท่านั้น (เช่น declared excluded `base+็+วรรณยุกต์` ที่ G2′ รายงานเป็น `[WARN] excluded spelling, raw fallback` — ไม่ใช่ fail)
