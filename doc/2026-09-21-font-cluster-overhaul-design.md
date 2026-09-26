# Font Cluster Overhaul — Design Spec (v1.0.0)

**สถานะ:** APPROVED (2026-09-21, รอ user review ฉบับเขียน)
**Branch:** `feat/font-cluster-overhaul` (แตกจาก `feat/phase6-release` @ `853b5e5`)
**เป้าหมาย:** ยกเครื่องระบบวางสระ/วรรณยุกต์ไทยทั้งหมด — แม่นตามเจตนานักออกแบบฟอนต์ (GPOS), ครอบคลุมทุกความเป็นไปได้, ตัวหนา/น้ำหนักจริง, ศูนย์ collision ที่เราสร้างเอง — และรวมเข้า release v1.0.0
**แทน:** แนวทาง PUA-27 + rule engine (`ThaiTextShaper`) ของ v2 เดิม และ cluster precomposition แบบ naive ที่ mod #1 เคยลองแล้วแพ้

---

## 1. หลักการออกแบบ

1. **ข้อมูลจริง ไม่ใช่การจูนด้วยตา** — ตำแหน่ง mark ทุกจุดมาจาก HarfBuzz (GPOS/GSUB ของ Sarabun เอง) ไม่ใช่ค่าคงที่ที่คนปรับ
2. **ไม่มี rule engine ใน runtime** — เปลี่ยนข้อความไทย → รหัส PUA ผ่านตารางที่ generate; โค้ดจัดตำแหน่งหายไปทั้งหมด
3. **หนึ่งความจริงต่อเรื่อง** — ชุด cluster เป็น artifact ที่ generate จาก (corpus + generator) ห้ามแก้มือ; คำแปลยังเป็นไทยดิบ (PUA เกิดตอนวาดเท่านั้น)
4. **พิสูจน์ได้** — ทุก cluster ต้องผ่าน gate เทียบ HarfBuzz แบบพิกัดต่อพิกัด และ collision ต้องไม่เกินเจตนาฟอนต์
5. **แยกแกนความรู้ออกจากเกม** — pipeline ฝั่ง Python รับพารามิเตอร์ (ฟอนต์/ชุดคลัสเตอร์) ไม่มีชื่อเกมในแกน; encoder ฝั่ง C# เป็น pure portable; คู่มือ reuse เขียนลง `doc/`

## 2. หลักฐาน feasibility (วัดจริง 2026-09-21)

- Sarabun-Regular.ttf: มี GPOS `MarkBasePos` (lookup 3: 50 ฐานไทย × 44 mark), `MarkMarkPos` (stacking), GSUB `ccmp`/`locl` (variant `.narrow`, `.small`, `.less`, `.short` + glyph ประกบ `uni0E4D0E49`)
- HarfBuzz (uharfbuzz 0.56.1) ให้ผลถูกต้อง เช่น
  - `น้ำ` → `น` + `ํ+้`(glyph ประกบ, advance 0) + `า`
  - `ป้ำ` → `ป` + `ํ+้.narrow` + `า`; `ปิ่` → `ป` + `ิ.narrow` + `่.small(-140,-46)`
  - `ญุ`/`ฐุ` → base `.less` + สระล่าง shifted; ไม่มี kerning ไทย (PairPos ไทย = 0 คู่)
- TMP ในเกม (`Unity.TextMeshPro.dll`): มี `m_FontWeightTable` + `TMP_FontWeightPair{regularTypeface, italicTypeface}`; source TMP ตั้ง `m_FontWeightInternal = Bold` เมื่อเจอ `<b>` และ `GetCharacterFromFontAsset` หยิบฟอนต์จากตารางนี้ → **ตัวหนาแท้ทำได้ผ่านการเติมตาราง**
- ขนาดจริง (วัดจาก artifact): 3168 cluster composites → ฟอนต์ละ ≈233KB (ต้นทาง ≈90KB → +~143KB/น้ำหนัก)
- Corpus: 456 กลุ่ม base+mark จากคำแปลจริง, 44 ฐานที่รับ mark, กลุ่มยาวสุด 3 ตัวอักษร (exhaustive 3168)

## 3. สถาปัตยกรรม

### 3.1 Build pipeline (`tools/font/`)

```text
cluster_inventory.py  ──> inventory.json   (corpus 456 + exhaustive 3168 = clusters 3168, max_len 3, มีที่มา+เหตุผล)
        │
Sarabun 10 สไตล์ ──> shape_clusters.py ──> cluster_shapes.json (ต่อน้ำหนัก: glyph+offset จาก HarfBuzz)
        │
build_cluster_font.py ──> assets/fonts/Sarabun-<Weight>[-Italic]-thai.ttf ×10
        │                   • PUA E000+ = composite cluster glyph (ตำแหน่งจาก HB)
        │                   • strip GSUB/GPOS/GDEF/DSIG, deterministic (head=1970)
        │
cluster_map.json  ── "ข้อความไทย → รหัส PUA" (เหมือนกันทุกน้ำหนัก)
render_reference.py ── ภาพ/พิกัดอ้างอิง HB สำหรับ gate
```

### 3.2 Runtime flow (C#)

```text
I2Injector เก็บคำแปลไทยดิบใน I2 (ไม่เปลี่ยน)
TmpTextPatch postfix → ThaiClusterEncoder.Encode(text)
   • สแกนกลุ่ม ฐาน+mark → เทียบ map → แทนรหัส PUA (กลุ่ม 2-3 ตัวยุบเป็น 1)
   • นอกนั้นผ่าน (อังกฤษ/ตัวเลข/tag) — กลุ่มไม่มีใน map = ปล่อยไทยดิบ (ไม่พัง)
   • encoded text มี PUA → ContainsThai=false → ไม่วนซ้ำเอง
FontService:
   • แตก 10 ฟอนต์ → สร้าง TMP asset ต่อน้ำหนัก
   • ผูก Thai-Regular เป็น fallback ให้ทุก TMP font ของเกม (พฤติกรรมเดิม)
   • เติม m_FontWeightTable ของทุกเกม asset: 400→Regular, 600→SemiBold, 700→(Bold/SemiBold ตามผล S1), 800→ExtraBold, 500→Medium, 300→Light, 200→ExtraLight, 100→Thin
   • italicTypeface: slot 400→Regular Italic (จำเป็นเพราะ isItalic กระตุ้นการอ่านตาราง), slot 700→Bold Italic, น้ำหนักอื่นชี้ Regular/Bold Italic ที่ใกล้สุด
```

**โมดูลที่ถูกแทน/ลบ:** `Typography/ThaiTextShaper.cs`, `assets/thai_font.ttf`, `tools/font/profile_sarabun.json`, `tools/shaper_ref.py`, `check_shaper_parity.py` — ลบหลัง gate ใหม่เขียว

## 4. โมเดล cluster

| เรื่อง | ข้อกำหนด |
|---|---|
| หน่วย | ฐาน + mark ที่ตามหลัง (สระนำ/ตัวสะกดไม่กระทบตำแหน่ง mark — พิสูจน์ด้วย HB) |
| ชั้น coverage | Corpus 456 (บังคับ 100%) + exhaustive generator ตามอักขรวิธี 3168 (clusters รวม 3168, max_len 3) |
| การสะกดต่างแบบ | "น้ำ" (วรรณยุกต์ก่อน ำ) และ "น้ำ" (ำ ก่อนวรรณยุกต์) มีคีย์ **คนละตัว** (PUA E6F7 / E6C9) เพราะลำดับ glyph ที่ HB ให้ไม่เหมือนกัน |
| รหัส | PUA U+E000 เพิ่มทีละ 1, ชื่อ glyph `cluster_XXXX`, คงที่ทุกน้ำหนัก |
| tag/ข้อความผสม | สแกนเชิงเส้น; อังกฤษ/ตัวเลข/tag (`<b>`, `<color=…>`) ไม่มีอักษรไทยจึงผ่านไปเฉยๆ; PUA ไม่ใช่ช่วงไทย → ไม่ถูก encode ซ้ำ |
| fallback | กลุ่มไม่รู้จัก → ปล่อยไทยดิบ; runtime log นับ = 0 ใน corpus (gate) |
| กำไรแถม | ข้อความสั้นลง → layout/ตัดคำ TMP ดีขึ้น |

## 5. ฟอนต์และน้ำหนัก

- 10 ไฟล์: 8 น้ำหนัก (Thin→ExtraBold) + Italic (Regular, Bold) — Sarabun, OFL, commit binary ตาม precedent (clean build ไม่ต้องมี fontTools)
- **ตัวหนาแท้:** เติม `m_FontWeightTable` ผ่าน reflection — จูนน้ำหนักจริงจากผล spike S1 (ปัญหา faux-bold ของ TMP ทับซ้อน); fallback ถ้าภาพไม่ดี: rewrite `<b>` → `<font=…>` เฉพาะช่วงที่มีไทย (ระบุในแผน)
- **ขนาดจริง (วัด 2026-09-23):** DLL 3.07 MB (3,218,944 B; ฟอนต์ 10 ไฟล์ ≈2.3 MB) — สูงกว่าประเมินแรกในสเปก (~1.5 MB) แต่ยอมรับได้สำหรับ single-DLL Workshop
- **atlas:** คง dynamic 1024² ก่อน; ปรับ 2048² เฉพาะถ้า S2/smoke พบ clipping

## 6. Gates

| Gate | นิยามใหม่ |
|---|---|
| **G1** | build 0 error/warning; embed completeness ตรวจ **13 resource** (10 ฟอนต์ + cluster_map + by-key + non-I2) ไม่ว่าง |
| **G2′ cluster parity** | (ก) geometric: แตก composite → เทียบพิกัด HarfBuzz เป๊ะ ทุก cluster × ทุกน้ำหนัก (ข) encoder C# ↔ Python ตรงกันบน corpus + edge cases |
| **G3** | เดิม (check_translations, glossary, non-I2) |
| **G4′ collision** | รายน้ำหนัก: intra-cluster ต้องไม่มี composite ที่เพิ่ม ink เกิน ±3px envelope ของ HB เอง (HB ซ้อน mark เองได้ 18–29 clusters/น้ำหนัก เช่น ปั — นับเป็น hb-designed); cross-cluster ต้อง ≤ เพดาน px ที่ HB เองทำที่ index pair เดียวกัน + raster envelope 2px; reference วัดไม่ได้ = strict (ไม่มี allowlist) |
| **G5′ runtime log** | encode unmapped=0, asset ลงทะเบียน 10, weight table ครบ, ไม่มี error/flood |
| **G6** | เดิม + asset ครบตามนิยามใหม่ |
| หลักฐานมนุษย์ | render sheet รายน้ำหนัก + smoke (ตัวหนาแท้, คำเสี่ยง, คำยาว) + ภาพ workshop |

## 7. Spike (ทำก่อนสร้าง pipeline เต็ม)

- **S1 — weight table routing:** Sarabun-Bold จริง → เติมช่อง 700 → ดู `<b>` ในเกม + วัด faux-bold ที่ทับ; ผลตัดสินน้ำหนักที่จะใช้ในช่อง 700 และยืนยันว่า Latin bold ไม่เปลี่ยน
- **S2 — composite บน TMP:** ฟอนต์ทดลอง 2-3 composite bbox ใหญ่ → ตรวจ clipping/atlas ในเกม

## 8. ผลกระทบ release & แผนงาน

- M1 (bump 1.0.0), M2 (descriptions), M3 (preview) คงเดิม
- ลำดับ: branch ใหม่ → สเปกนี้ + แผน → spike S1/S2 → pipeline/tools → runtime → gates → merge กลับ `feat/phase6-release` → **M4 smoke ใหม่** (รวมทดสอบตัวหนา) → **M5 G6 + tag** → M6 handoff
- ถ้าผลในเกมไม่ถึงเกณฑ์: ทิ้ง branch (release branch ไม่สะเทือน)

## 9. Artifacts

**เพิ่ม:** `tools/font/{cluster_inventory,shape_clusters,build_cluster_font,render_reference}.py`, `tools/check_cluster_parity.py`, `assets/fonts/*.ttf` ×10, `cluster_map.json`, `doc/FONT_TMP_THAI_GUIDE.md` (reusable)
**Commit policy:** commit `inventory.json` + `cluster_map.json` (generate แล้ว) + TTF ×10 เพื่อให้ clean build ไม่ต้องมี Python deps; `cluster_shapes.json` และ intermediate เป็น gitignored (regenerate ต้องมี `uharfbuzz`+`fontTools` — dev/tooling เท่านั้น ไม่ใช่ runtime deps)
**แก้:** `FontService.cs`, `TmpTextPatch.cs`, `Plugin.cs`, csproj, `FONT_PIPELINE.md`, `QA_GATES.md`, `ARCHITECTURE.md`, `check_font_collisions.py`, `render_sheets.py`, `check_runtime_log.py`, phase6 plan/release evidence
**ลบ:** PUA-27: `ThaiTextShaper.cs`, `assets/thai_font.ttf`, `profile_sarabun.json`, `shaper_ref.py`, `check_shaper_parity.py`

## 10. ความเสี่ยง

| ความเสี่ยง | รับมือ |
|---|---|
| faux-bold ทับจนหนาเกิน | S1 วัด + เลือกน้ำหนัก; fallback rewrite `<b>` |
| จำนวน exhaustive พุ่ง | รายงานจำนวน/ขนาด; ผลจริง 3168 clusters (เกิน ~3,000 ที่ตั้งไว้) — ผ่าน G2′/G4′ ทุกน้ำหนัก จึงไปต่อ |
| DLL โต | ประเมินแรก ~1.5MB; วัดจริง 3.07MB — ยอมรับ (single DLL); วัดจริงตอน build |
| atlas memory 10 assets | dynamic อยู่แล้ว; G5′ log asset ที่ถูกใช้จริง |
| cluster map พลาดกลุ่มหายาก | G2′ coverage จาก corpus 100% + fallback ไทยดิบ |

## 11. Out of scope

- อิตาลิกครบ 8 น้ำหนัก (เพิ่มเฉพาะ Regular+Bold Italic)
- เปลี่ยนฟอนต์ฐาน / เปลี่ยนวิธีเรนเดอร์นอก TMP
- งาน release อื่นของ Phase 6 (M4/M5/M6) — แค่ต้องรันใหม่หลัง merge
