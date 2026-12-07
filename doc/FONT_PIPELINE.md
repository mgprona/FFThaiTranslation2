# FONT_PIPELINE — FFThaiTranslation2

**สถานะ:** REWRITTEN (2026-09-23) — ใช้ cluster pipeline แทน PUA-27 + rule engine
(ดีไซน์: `doc/history/2026-09-21-font-cluster-overhaul-design.md`, แผน: `doc/history/2026-09-21-font-cluster-overhaul-plan.md`)
**หลักการ:** ตำแหน่ง mark ทุกจุดมาจาก HarfBuzz (GPOS/GSUB ของฟอนต์เอง) — ไม่มีค่าจูนด้วยตา ไม่มี rule engine ใน runtime; ทุก artifact พิสูจน์ได้ด้วย gate พิกัดและพิกเซล

---

## 1. เป้าหมาย

- ฟอนต์ไทย 10 ไฟล์ (8 น้ำหนัก Thin→ExtraBold + Italic/BoldItalic) ฝังใน DLL — TMP 2022.3 เรนเดอร์ระดับ codepoint ไม่มี shaping จึง **precompose cluster ไว้ตั้งแต่ build time** เป็น composite glyph ใน PUA
- Runtime เหลือ `ThaiClusterEncoder` (longest-match string → PUA) ไม่มีโค้ดจัดตำแหน่ง mark
- ตัวหนาแท้: เติม `m_FontWeightTable` ของทุก TMP font asset ให้ชี้ Sarabun น้ำหนักจริง (spike S1)
- Pipeline reproducible: ทุกค่ามาจาก (แหล่งฟอนต์ + corpus + generator); `inventory.json`, `cluster_map.json`, `assets/fonts/*.ttf` commit ไว้ → clean build ไม่ต้องมี Python deps

## 2. องค์ประกอบ

| ส่วน | ไฟล์ | หน้าที่ |
|---|---|---|
| Base fonts | `assets/sarabun/Sarabun-*.ttf` (gitignored) + `tools/font/fetch_sarabun.py` + `sarabun.lock.json` | ดาวน์โหลด 10 สไตล์จาก google/fonts (OFL) + pin sha256 — license แนบที่ต้นทาง Sarabun |
| Cluster inventory | `tools/font/cluster_inventory.py` → `tools/font/inventory.json` | corpus จากคำแปล + exhaustive ตามอักขรวิธี; commit-frozen |
| HB shaping | `tools/font/shape_clusters.py` → `tools/font/cluster_shapes.json` (gitignored) | shape ทุก cluster × 10 น้ำหนัก: glyph name + dx/dy/adv จาก uharfbuzz |
| PUA map | `tools/font/shape_clusters.py --write-map` → `tools/font/cluster_map.json` | "ข้อความไทย → รหัส PUA" (เหมือนกันทุกน้ำหนัก); commit-frozen |
| Font builder | `tools/font/build_cluster_font.py` | สร้าง composite glyph ต่อ cluster + strip GSUB/GPOS/GDEF/DSIG + deterministic save |
| Built fonts | `assets/fonts/Sarabun-{Style}-thai.ttf` ×10 | commit-frozen; ฝังใน DLL |
| Parity gate (ก) | `tools/check_cluster_parity.py` | G2′ geometric: composite ที่แตกแล้ว == HarfBuzz เป๊ะ ทุก cluster × ทุกน้ำหนัก |
| Parity gate (ข) | `tools/check_encoder_parity.py` | G2′ encoder: `ThaiClusterEncoder` (C# net10 harness) ↔ Python 100% |
| Collision gate | `tools/check_font_collisions.py` | G4′: เทียบ ink ที่ TMP จะวาดจริง กับ reference HB ต่อน้ำหนัก |
| Reference renderer | `tools/font/render_reference.py` | render HB-shaped ด้วย PIL (patched cmap) — ใช้โดย gate + debug |
| Render sheets | `tools/render_sheets.py` | ภาพตรวจตา `dump/font_test/{rules,words,long}_{style}.png` |
| Runtime | `src/Typography/{ThaiClusterEncoder,TmpFontWeights,ClusterMap,FontService}.cs`, `src/Patches/TmpMaterialPatch.cs` | encode + map weight index + โหลด asset + weight table + คง SDF sharpness/dilate และชดเชย `_OutlineWidth` บน fallback material |

## 3. Pipeline (build time)

```text
translations/*.json ─┐
                     ├─> cluster_inventory.py ──> inventory.json
อักขรวิธี/exhaustive ─┘         (corpus 456 | exhaustive 3168 | clusters 3168 | max_len 3)

Sarabun 10 สไตล์ ──> shape_clusters.py ──> cluster_shapes.json (ต่อน้ำหนัก: glyph+offset จาก HB)
                          │
                          └──> cluster_map.json  (3168 keys → PUA E000–EC5F, max_len 3,
                                                  เหมือนกันทุกน้ำหนัก)
build_cluster_font.py ──> assets/fonts/Sarabun-<Style>-thai.ttf ×10
                          • composite ต่อ cluster (component positions จาก HB)
                          • strip GSUB/GPOS/GDEF/DSIG, head=1970, deterministic
                          • self-check: PUA ครบ cmap + glyph count + sha256
check_cluster_parity.py ──> G2′ (ก) แตก composite เทียบ HB ทุก cluster × ทุกน้ำหนัก
check_encoder_parity.py ──> G2′ (ข) C# ↔ Python บน corpus + edge cases
check_font_collisions.py ─> G4′ ink collision ต่อน้ำหนัก
render_sheets.py ─────────> dump/font_test/ (มนุษย์ตรวจ)
```

**Runtime flow (C#):**

```text
Plugin.OnInitializeMelon:
  FontService.ExtractBundledFonts()  → แตก 10 ฟอนต์ไป Mods/_FFThai2Cache → log "Thai assets ready: 10"
  ClusterMap.Load(assembly)          → log "[CMP] cluster map: {n} entries (max 3)"
  TranslationStore.Load …
OnSceneWasLoaded → FontService.EnsureFallbackOnce → FixFontCoroutine:
  CreateThaiAssets (10 TMP_FontAsset ชื่อ FFThai-{Style})
  ApplyToAllFonts: จับคู่ fallback ตามสไตล์ฟอนต์เกม (`Bold`→`SemiBold`, `Regular`→`Regular`, `Italic`→`Italic` ฯลฯ) + เติม m_FontWeightTable ทุก slot (+italic 400/700)
    → log "Thai fallback added to {n}" / "weight tables updated on {n}"
TMP text set (TmpTextPatch postfix):
  IsThai → TryGetNonI2 → ThaiClusterEncoder.Encode(translated) …
  ข้อความอื่น: HasThai && !IsEncoded → Encode; เปลี่ยน = encodedGroups++, ไม่เปลี่ยน = unmapped++
  OnUpdate หลัง 30s → log "[CMP] encoded groups: {x} | unmapped: {y}" (y ต้อง 0)
```

## 4. โมเดล cluster

| เรื่อง | ข้อกำหนด (artifact จริง) |
|---|---|
| หน่วย | ฐาน + mark ที่ตามหลัง (สูงสุด 3 ตัวอักษร: base + mark + mark) — ตัวสะกด/สระนำไม่กระทบตำแหน่ง mark (พิสูจน์ด้วย HB) |
| ชั้น coverage | Corpus 456 (บังคับ 100%) + exhaustive generator 3168 → clusters 3168 |
| การสะกดต่างแบบ | "น้ำ" (วรรณยุกต์ก่อน ำ → PUA E6F7) และ "น้ำ" (ำ ก่อนวรรณยุกต์ → PUA E6C9) มีคีย์ **คนละตัว** เพราะลำดับ glyph ที่ HB ให้ไม่เหมือนกัน (`น + ํ้ + า` เทียบกับ `น + ํ + า + ้`) |
| รหัส | PUA U+E000–U+EC5F (3168 ตัว, ต่อเนื่อง), ชื่อ glyph `cluster_XXXX`, คงที่ทุกน้ำหนัก |
| declared excluded | `base+็+วรรณยุกต์` — ไม่มีรูปนี้ในอักขรวิธี/corpus/exhaustive; ถ้าเจอในข้อความจริง coverage gate จะแดง |
| tag/ข้อความผสม | สแกนเชิงเส้น; อังกฤษ/ตัวเลข/tag (`<b>`, `<color=…>`) ไม่มีอักษรไทยจึงผ่านไป; PUA (E000–F8FF) ไม่อยู่ใน map → ไม่ถูก encode ซ้ำ |
| fallback | กลุ่มไม่รู้จัก → ปล่อยไทยดิบ; runtime นับเป็น `unmapped` (G5′ บังคับ = 0) |
| กำไรแถม | ข้อความสั้นลง → layout/ตัดคำ TMP ดีขึ้น |

> **One canonical truth:** `inventory.json` + `cluster_map.json` + `assets/fonts/*.ttf` เป็น generated artifact — ห้ามแก้มือ; แก้ที่ generator (corpus/อักขรวิธี/source font) แล้ว regenerate (AGENTS hard rule 3)

## 5. ฟอนต์และน้ำหนัก

- **10 ไฟล์:** Thin, ExtraLight, Light, Regular, Medium, SemiBold, Bold, ExtraBold, Italic, BoldItalic — Sarabun (OFL), commit binary เพื่อ clean build
- **ขนาดจริง (วัด 2026-09-23):** ฟอนต์ละ ≈233 KB (จากต้นทาง ≈90 KB — composite 3168 ตัว) รวม ≈2.3 MB; **DLL ≈3.07 MB** (3,218,944 B) — สูงกว่าที่ดีไซน์ประเมิน (~1.5 MB) แต่รับได้เพราะแจกเป็น single DLL
- **ตัวหนาแท้:** `FontService.EnsureWeightTables` เติม `m_FontWeightTable` (index 1–9 = FontWeight 100–900; Regular=4, Bold=7) จาก Sarabun น้ำหนักจริง + italic slot 400→Italic / 700→BoldItalic (เหตุผล: TMP กระตุ้นการอ่านตารางเมื่อ `isItalic`; ดู spike S1)
- **atlas:** dynamic 1024² ต่อ asset + เปิด `isMultiAtlasTexturesEnabled = true` กัน atlas เต็มในเซสชันยาว; ปรับขนาดหน้าถ้า smoke พบ clipping

## 6. Gates และ visual review

- **G2′ (ก) geometric:** `tools/check_cluster_parity.py --all` — ทุก composite แตกเป็น components แล้วเทียบ `(glyph name, x, y)` กับ HarfBuzz ของ Sarabun ต้นทางเป๊ะ; advance รวมตรง; corpus/inventory encodable 100%
- **G2′ (ข) encoder:** `tools/check_encoder_parity.py` — C# ↔ Python byte-for-byte บน corpus + EDGE_CASES
- **G4′ collision:** `tools/check_font_collisions.py --weight all` — intra-cluster ต้องไม่มี ink เกิน ±3px envelope ของ HB เอง (HB ซ้อน mark เอง 18–29 clusters/น้ำหนัก เช่น ปั — นับเป็น hb-designed); cross-cluster ยอมรับได้ไม่เกิน px ที่ HB ทำที่คู่/index เดียวกัน + raster envelope 2px; วัดไม่ได้ = strict ไม่มี cap สำรอง (ไม่มี allowlist แล้ว)
- **Visual (มนุษย์):** `tools/render_sheets.py --weights Regular,Bold` → `dump/font_test/{rules,words,long}_{style}.png`; ตรวจคำเสี่ยง + คำจริงตัวอย่าง + ประโยคยาว
- Runtime: G5′ (`tools/check_runtime_log.py`) ตรวจ `[CMP] … unmapped: 0` + asset/weight-table lines — นิยามใน `QA_GATES.md`

## 7. Workflow

```text
1. python -X utf8 tools/font/fetch_sarabun.py                  # ครั้งแรก/เมื่อ lock เปลี่ยน
2. python -X utf8 tools/font/cluster_inventory.py --write      # เมื่อ corpus/อักขรวิธีเปลี่ยน
3. python -X utf8 tools/font/shape_clusters.py --self-test --write-map
   python -X utf8 tools/font/shape_clusters.py --all           # cluster_shapes.json
4. python -X utf8 tools/font/build_cluster_font.py --all       # → assets/fonts/*.ttf ×10
5. python -X utf8 tools/check_cluster_parity.py --all          # G2′ (ก)
6. python -X utf8 tools/check_encoder_parity.py                # G2′ (ข)
7. python -X utf8 tools/check_font_collisions.py --weight all  # G4′
8. python -X utf8 tools/render_sheets.py --weights Regular,Bold
9. dotnet build -c Release                                     # ฝัง 13 resources (G-03)
10. In-game smoke → python -X utf8 tools/check_runtime_log.py  # G5′
```

## 8. ข้อจำกัด / commit policy

- TMP เรนเดอร์แบบ codepoint-level: ฟอนต์ที่สร้างไม่มี GSUB/GPOS โดยเจตนา — mark ถูก bake ไว้ใน composite แล้ว
- PUA range ที่รองรับ: U+E000–U+F8FF; map ปัจจุบันใช้ E000–EC5F (เหลือที่ว่างอีกมากก่อนชน F000 reference range)
- **Commit:** `inventory.json`, `cluster_map.json`, `assets/fonts/*.ttf`; `assets/sarabun/` และ `cluster_shapes.json` gitignored (regenerate ต้องมี `uharfbuzz` + `fontTools` — dev/tooling เท่านั้น)
- ห้ามใช้ asset/ฟอนต์ของเกม; เฉพาะ OFL (Sarabun) หรือฟอนต์ที่แจกฟรีและแนบ license ได้
- Known ceiling: cross-cluster raster envelope 2px เป็นค่าที่วัดจาก FreeType subpixel แตกต่าง (composite 1/65536 vs Pillow `start` 1/64) — ถ้าเปลี่ยน renderer/tolerance ต้องมีหลักฐาน pixel ใหม่
