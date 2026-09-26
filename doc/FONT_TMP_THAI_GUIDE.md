# FONT_TMP_THAI_GUIDE — ทำ Thai บน TextMeshPro ให้วางสระ/วรรณยุกต์ถูก (reusable)

**สถานะ:** NEW (2026-09-23) — สรุปความรู้จริงจาก cluster overhaul ของ FFThaiTranslation2
(v2); ใช้ได้กับโปรเจกต์อื่นที่ต้องแสดงไทยบน TMP/TextCore เวอร์ชันที่ไม่มี shaping
**หลักการ:** อย่าจูนตำแหน่ง mark ด้วยตา — ให้ HarfBuzz คำนวณจากฟอนต์จริง แล้ว bake เป็น artifact ที่พิสูจน์ได้

---

## 1. ปัญหา: TMP ไม่มี shaping

- TMP (Unity TextCore, ทดสอบ 2022.3) เรนเดอร์ **ทีละ codepoint**: อ่าน cmap → glyph → advance → วาด ไม่รัน GPOS/GSUB
- ไทยต้องอาศัย GPOS (`MarkBasePos`, `MarkMarkPos`) ในการวางวรรณยุกต์/สระบน-ล่าง โดยเฉพาะ
  - ฐาน ascender (ป ฝ ฟ) → mark ต้อง `.narrow`/`.small` ต่างจากฐานปกติ
  - ฐานมีหาง (ญ ฐ ฎ ฏ) → ต้องใช้ glyph `.less` + เลื่อน mark
  - `ำ` (SARA AM) + วรรณยุกต์ → ลำดับและ glyph ประกบพิเศษ `ํ+้`
- ผลถ้าไม่ทำอะไร: mark จม/ซ้อน/ลอยผิดที่; faux-bold ของ TMP ซ้ำเติมความหนา
- ข้อดีของข้อจำกัดนี้: ถ้า precompose ถูก **TMP ก็วางเป๊ะเท่า HarfBuzz** และข้อความสั้นลง (1 cluster = 1 glyph)

## 2. ทางเลือก (และเหตุผลที่เลือกแบบ precompose)

| ทางเลือก | ข้อดี | ข้อเสีย | ใช้เมื่อ |
|---|---|---|---|
| **ก. PUA ต่อ mark + rule engine** (mod #1/v2 เดิม 27 glyphs) | ฟอนต์เล็ก, ข้อมูลน้อย | rule เปราะตามอักขรวิธี, ค่าจูนด้วยตา, พลาดเคสหายากง่าย | ฟอนต์/เวลาจำกัดจริงๆ |
| **ข. Precompose cluster จาก HarfBuzz → PUA composite** (ทางที่เลือก) | ตำแหน่ง mark จากฟอนต์จริงเป๊ะทุก cluster; runtime เหลือ longest-match; พิสูจน์ด้วย gate ได้ | ฟอนต์โต (~3168 composite ≈ +143KB/น้ำหนัก), ต้องมี tooling Python ตอน build | ต้องการคุณภาพระดับ release |
| ค. Runtime shaping (HarfBuzzSharp/ICU + วาดเอง/AtlasText) | ครอบทุกภาษา | native lib ต่อ platform; แย่งงาน TMP atlas/ตัดคำ; risk สูง | โปรเจกต์ใหม่ที่คุม renderer เอง |
| ง. เปลี่ยนฟอนต์ที่มี mark แยกแบบ TMP-compatible สำเร็จรูป | ง่ายสุด | ไม่มีฟอนต์ไทยดีๆ ที่ทำแบบนั้นครบ | ไม่แนะนำสำหรับงานจริงจัง |

## 3. วิธี bake cluster (pipeline ที่พิสูจน์แล้ว)

```text
1) กำหนดชุด cluster
   - corpus: สกัดจากข้อความจริงด้วย regex ไทย `[ก-ฮ][mark]*` (นับ variant ลำดับ ำ/ํ ด้วย)
   - exhaustive: สร้างตามอักขรวิธี base×upper×tone, base×lower×tone, base×tone×ำ/ํ, base×ำ/ํ×tone
   - ประกาศ excluded (รูปที่ไม่เกิด) ให้ coverage gate แยก "ไม่มีคีย์โดยเจตนา" ออกจาก "หลุด"
   - ตัวเลขจริงโปรเจกต์นี้: corpus 456 + exhaustive 3168 → clusters 3168, max_len 3
2) Shape ด้วย uharfbuzz (features เต็ม: kern+liga) ทุก cluster × ทุกน้ำหนัก
   - เก็บต่อ glyph: ชื่อ glyph (fontTools order), dx/dy/x_advance
   - ระวัง: HB script inference ต่อ buffer — ตั้ง script="Thai" ถ้าข้อความขึ้นต้นด้วย tag/อังกฤษ
3) Build composite ต่อ cluster ด้วย fontTools
   - component แรก = base ที่ (0,0); ตัวถัดไป = (pen + dx, dy) โดย pen = ผลรวม advance ก่อนหน้า
   - PUA codepoint เดียวกันทุกน้ำหนัก (map ใช้ร่วมกัน): E000 + index (เรียงตาม codepoint)
   - ตั้งชื่อ glyph `cluster_XXXX`; กำหนด flags ของ GlyphComponent ให้ชัด (0)
   - strip GSUB/GPOS/GDEF/DSIG ออก (TMP ไม่ใช้; ทำให้ deterministic)
   - `head` epoch คงที่ + `recalcTimestamp=False` → build ซ้ำ sha256 ตรง
   - self-check: PUA ครบ cmap, จำนวน glyph = เดิม + len(clusters)
4) Runtime encoder (C#)
   - longest-match จาก max_len → แทนด้วย PUA char; ตัวที่ไม่ตรง = copy ผ่าน (ไม่ทำข้อความพัง)
   - `HasThai` = 0E00–0E7F; `IsEncoded` = มี PUA (E000–F8FF) → กัน encode ซ้ำ (PUA ไม่อยู่ใน map)
   - นับ encoded/unmapped เพื่อให้ log เป็น gate ได้
```

**ข้อควรรู้เรื่อง render/ตรวจ:**
- PIL/FreeType เข้าถึง glyph ได้ทาง cmap เท่านั้น; glyph ผลลัพธ์จาก HB (ligature/`.narrow`) ไม่มี codepoint → `tools/font/render_reference.py` สร้างสำเนาฟอนต์ที่ map ทุก glyph เป็น PUA `F000+gid` (ต้อง **extend** cmap เดิม ไม่ใช่แทน — เปลี่ยน rasterization ของ gid เดิม)
- วัด collision: render ฟอนต์ที่ bake แล้วแบบ TMP (ทีละ glyph ตาม advance) เทียบ reference HB ต่อ glyph; เกณฑ์จริงของโปรเจกต์นี้: intra-cluster ต้องไม่มี ink เกิน ±3px ของ HB เอง (HB ซ้อน mark เอง 18–29 clusters/น้ำหนัก เช่น ปั) และ cross-cluster ยอมรับไม่เกิน px ที่ HB ทำที่คู่/index เดียวกัน + raster envelope 2px

## 4. ตัวหนาแท้ผ่าน `m_FontWeightTable` (TMP trick)

- TMP เลือกฟอนต์ตามน้ำหนักจาก `TMP_FontAsset.m_FontWeightTable` (array ของ `TMP_FontWeightPair`; **index 1–9** = FontWeight 100–900 — Regular=4, Bold=7; index 0 ไม่ใช้; slot italic อยู่ index 4/7 — ดู §6 กับดัก off-by-one)
- เมื่อเจอ `<b>` source จะตั้ง `m_FontWeightInternal = Bold` แล้ว `GetCharacterFromFontAsset` หยิบจากตาราง → ถ้าเติมตารางด้วย Sarabun-Bold จริง = ตัวหนาแท้ ไม่ใช่ faux-bold ทับ
- เติมผ่าน reflection (`m_FontWeightTable` เป็น private field) จากนั้นเซ็ต `regularTypeface`/`italicTypeface`
- **ต้องเติม italic slots ด้วย**: TMP กระตุ้นการอ่าน italic pair เมื่อ `isItalic`; ถ้าไม่เติม อาจได้ faux-italic
- ระวัง late fonts: TMP สร้าง asset ใหม่ระหว่างเล่น → ต้องมี Tick (ทุก ~5s) เติมตาราง/fallback ให้ด้วย
- Sarabun: น้ำหนัก 100–900 มีครบ 8 + Italic/BoldItalic → slot 900 (Black) ไม่มีใน Sarabun ใช้ ExtraBold แทน (ยอมรับได้)

## 5. Gates ที่ควรมี (ถ้าทำแบบเดียวกัน)

| Gate | ตรวจอะไร | เกณฑ์ |
|---|---|---|
| geometric parity | แตก composite ที่ bake ↔ HarfBuzz ต่อ cluster ต่อน้ำหนัก | ชื่อ glyph + (x,y) + advance ตรงเป๊ะ; corpus encodable 100% |
| encoder parity | C# ↔ Python บน corpus + edge cases | byte-for-byte 100% |
| collision budget | ink ที่ TMP จะวาดจริง ↔ reference HB | 0 unexpected ตามเกณฑ์ §3 |
| runtime log | log จริงจากเกม | asset ครบ, weight table ครบ, `unmapped: 0`, ไม่มี error/flood |
| visual sheets | ภาพรายน้ำหนัก (มนุษย์) | คำเสี่ยง/คำจริง/ประโยคยาว อ่านถูกทุกตัว |

## 6. บทเรียน/กับดัก

- **Faux-bold ทับ**: ถ้าไม่เติมตาราง TMP จะหนาแบบวาดซ้ำ — ภาพเสียหายเฉพาะช่วง `<b>`; วัดด้วยภาพก่อน/หลัง
- **อย่าแก้ generated artifact มือ**: map/ฟอนต์เป็นผลจาก generator; แก้ที่ corpus/อักขรวิธี/font source แล้ว regenerate เท่านั้น (และ commit artifact เพื่อ clean build)
- **PUA ซ้ำ/ทับช่วง**: เลือกช่วงแล้วตรวจจำนวน; โปรเจกต์นี้ E000–EC5F (3168) เหลือที่ว่างก่อนช่วง `F000+gid` ของ renderer
- **ลำดับ ำ/วรรณยุกต์**: ข้อความไทยจริงมีการสะกดต่างกัน → มีคีย์คนละตัวได้ (artefact ของ HB) อย่าบังคับเป็น PUA เดียวโดยไม่พิสูจน์
- **tag TMP ปนข้อความ**: encoder สแกนเชิงเส้น; `<b>`, `<color=…>` ผ่านไปเฉยๆ — แต่ควรมี test ยืนยันว่า tag ไม่ถูก encode
- **ขนาด DLL**: 3168 composites × 10 น้ำหนัก ≈ 2.3MB ฝัง DLL (จริง 3.07MB รวมข้อมูลคำแปล) — ประเมินผิดพลาดได้ง่าย; วัดตอน build จริง
- **Determinism**: ตั้ง head epoch + ไม่แตะ timestamp + build ซ้ำเทียบ sha256 — ไม่งั้น diff ทุกครั้งที่ regenerate
- **Deps**: tooling (uharfbuzz/fontTools/PIL) เป็น dev เท่านั้น; runtime ไม่เพิ่ม dependency (แจก DLL ไฟล์เดียว + resource ฝัง)
