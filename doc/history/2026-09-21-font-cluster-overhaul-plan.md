# Font Cluster Overhaul — Implementation Plan (v1.0.0 scope)

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** เปลี่ยนระบบวางสระ/วรรณยุกต์ไทยจาก PUA-27 + rule engine เป็น cluster glyph ที่ bake จาก HarfBuzz (แม่นตามเจตนาฟอนต์) ครบ 10 น้ำหนัก พร้อม gate พิสูจน์พิกัดและ collision แล้วรวมเข้า release v1.0.0

**Architecture:** Build-time ใช้ HarfBuzz shape ทุก cluster → bake เป็น composite glyph ใน PUA (E000+) ต่อน้ำหนัก → runtime เหลือ `ThaiClusterEncoder` (pure C#, longest-match) แทน `ThaiTextShaper`; `FontService` โหลด 10 asset + เติม `m_FontWeightTable` ให้ตัวหนาแท้

**Tech Stack:** Python 3.14 (`fontTools` 4.63, `uharfbuzz` 0.56.1, PIL), .NET SDK 10 (net472 mod + net10 parity harness), TMP 2022.3 (Mono), MelonLoader 0.7.0

**Spec:** `doc/history/2026-09-21-font-cluster-overhaul-design.md`

## Global Constraints

- รัน Python เป็น `python -X utf8 ...` เสมอ; **ห้าม inline Thai ใน `python -c`/`\x`/`\u`** — เขียนไฟล์ temp แทน
- ทำงานบน branch `feat/font-cluster-overhaul` เท่านั้น; commit ทีละ task หลัง gate ของ task นั้นเขียว
- **ก่อนทดสอบในเกมทุกครั้ง:** ต้องไม่มี `FFThaiTranslation.dll` (mod #1) ใน `Mods\` (hard rule 1); เปิดเกมด้วย **Play ใน Steam client** เท่านั้น
- Generated data ที่ runtime ใช้ (`cluster_map.json`, `assets/fonts/*.ttf`, `tools/font/inventory.json`) commit ไว้ — ห้ามแก้มือ (AGENTS hard rule 3)
- Dev deps ฝั่ง tooling เท่านั้น (`fontTools`, `uharfbuzz`, PIL); runtime ห้ามเพิ่ม dependency (AGENTS hard rule 6)
- Gate ทุกตัวต้อง deterministic และมี `--self-test` ถ้าเป็นไปได้; แดง = หยุด
- Path ในแผนเป็น path จาก root repo

---

### Task 1: Sarabun sources + S1 spike — ตัวหนาแท้ผ่าน weight table

**Files:**
- Create: `tools/font/fetch_sarabun.py`
- Create: `tools/font/sarabun.lock.json` (generate แล้ว commit)
- Create: `assets/sarabun/*.ttf` (10 ไฟล์, gitignored)
- Modify: `src/Typography/FontService.cs`
- Modify: `.gitignore`
- Create: `doc/history/2026-09-21-spike-s1-bold.md` (หลักฐาน)

**Interfaces:**
- Produces: `assets/sarabun/Sarabun-{Thin,ExtraLight,Light,Regular,Medium,SemiBold,Bold,ExtraBold,Italic,BoldItalic}.ttf` + sha256 ใน `sarabun.lock.json`
- Produces: `FontService.EnsureWeightTables()` — reflection เติม `m_FontWeightTable` ของทุก TMP font asset (ใช้ต่อ Task 8)

- [ ] **Step 1: เขียน fetch script**

```python
# tools/font/fetch_sarabun.py
"""ดาวน์โหลด Sarabun 10 สไตล์จาก google/fonts (OFL) + pin sha256.

Usage: python -X utf8 tools/font/fetch_sarabun.py [--write-lock]
"""
import argparse, hashlib, json, sys, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "assets" / "sarabun"
LOCK = Path(__file__).resolve().parent / "sarabun.lock.json"
STYLES = ["Thin","ExtraLight","Light","Regular","Medium","SemiBold","Bold","ExtraBold","Italic","BoldItalic"]
BASE = "https://raw.githubusercontent.com/google/fonts/main/ofl/sarabun"

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--write-lock", action="store_true"); a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    lock = json.loads(LOCK.read_text()) if LOCK.exists() else {}
    for style in STYLES:
        name = f"Sarabun-{style}.ttf"; dest = OUT / name
        if not dest.exists():
            url = f"{BASE}/{name}"; print(f"[fetch] {url}")
            urllib.request.urlretrieve(url, dest)
        sha = hashlib.sha256(dest.read_bytes()).hexdigest()
        if not a.write_lock and name in lock and lock[name] != sha:
            sys.exit(f"[FAIL] {name} sha256 mismatch: {sha}")
        lock[name] = sha
    if a.write_lock:
        LOCK.write_text(json.dumps(lock, indent=2, sort_keys=True) + "\n")
    print(f"[OK] {len(STYLES)} styles | lock {'updated' if a.write_lock else 'verified'}")

if __name__ == "__main__":
    main()
```

- [ ] **Step 2: รัน + commit lock**

Run: `python -X utf8 tools/font/fetch_sarabun.py --write-lock`
Expected: `[OK] 10 styles | lock updated`

- [ ] **Step 3: gitignore sources**

เพิ่มท้าย `.gitignore`:
```text
assets/sarabun/
```

- [ ] **Step 4: เติม weight table แบบชั่วคราว (spike) ใน FontService**

เพิ่มใน `FixFontCoroutine()` หลัง `RegisterOnAllFonts(font)`:

```csharp
// SPIKE S1 (throwaway): สร้าง asset จาก Sarabun-Bold ดิบ แล้วเติมช่อง 700 ให้ทุกฟอนต์เกม
var boldPath = Path.Combine(modDir, "_FFThai2Cache", "spike_bold.ttf"); // คัดลอกจาก assets/sarabun
var boldAsset = CreateFontFromFile(boldPath);
if (boldAsset != null) { boldAsset.name = "ThaiSpikeBold"; EnsureWeightTables(boldAsset); }
```

และ method (เก็บไว้ใช้จริง Task 8):

```csharp
// ARCHITECTURE: TMP เจอ <b> → FontWeight.Bold → อ่าน m_FontWeightTable ช่อง 700
public static void EnsureWeightTables(TMP_FontAsset boldAsset)
{
    int updated = 0;
    foreach (var f in Resources.FindObjectsOfTypeAll<TMP_FontAsset>())
    {
        if (f == null || f == boldAsset) continue;
        try
        {
            var fi = typeof(TMP_FontAsset).GetField("m_FontWeightTable",
                BindingFlags.NonPublic | BindingFlags.Instance);
            var table = fi?.GetValue(f) as Array ?? Array.CreateInstance(typeof(TMP_FontWeightPair), 10);
            if (table.Length < 10)
            {
                var resized = Array.CreateInstance(typeof(TMP_FontWeightPair), 10);
                Array.Copy(table, resized, table.Length); table = resized; fi?.SetValue(f, table);
            }
            int idx = (int)TMPro.FontWeight.Bold;
            var pair = (TMP_FontWeightPair)table.GetValue(idx);
            pair.regularTypeface = boldAsset;
            pair.italicTypeface = boldAsset;
            table.SetValue(pair, idx);
            updated++;
        }
        catch { }
    }
    ModLog.Font($"weight-table spike: Bold slot on {updated} TMP fonts");
}
```

- [ ] **Step 5: build + deploy + smoke spike**

Run:
```powershell
dotnet build -c Release; if ($?) { Copy-Item bin\Release\FFThaiTranslation2.dll "C:\Program Files (x86)\Steam\steamapps\common\Farthest Frontier\Farthest Frontier (Mono)\Mods\" -Force }
```
เปิดเกมผ่าน Steam Play → ไปหน้า Settings / tooltip ที่มี `<b>` (เช่น ค่าความบันเทิง) → ถ่ายภาพ → ปิดเกม
Expected log: `[FONT] weight-table spike: Bold slot on {n>0} TMP fonts` และข้อความไทยช่วง `<b>` ใช้ Sarabun Bold (หนากว่าปกติชัด)

- [ ] **Step 6: บันทึกผล S1**

สร้าง `doc/history/2026-09-21-spike-s1-bold.md` บันทึก: log excerpt, ภาพ, ข้อสรุปว่าน้ำหนักที่จะใช้ในช่อง 700 ควรเป็น Bold หรือ SemiBold (ถ้าตัวหนาจำลองทับแล้วหนาเกิน) และ Latin bold เปลี่ยนหรือไม่

- [ ] **Step 7: revert spike code (label throwaway) + commit ของที่เก็บ**

```powershell
git add tools/font/fetch_sarabun.py tools/font/sarabun.lock.json .gitignore doc/history/2026-09-21-spike-s1-bold.md
git commit -m "feat(tools): fetch Sarabun 10 styles + S1 weight-table spike evidence"
```
คง `EnsureWeightTables` ไว้ (Task 8 ใช้จริง) แต่ลบ 3 บรรทัด SPIKE ที่เรียกด้วย boldPath ออก

---

### Task 2: Cluster inventory (corpus + exhaustive)

**Files:**
- Create: `tools/font/cluster_inventory.py`
- Create: `tools/font/inventory.json` (generate แล้ว commit)
- Test: self-test ในตัว (`--self-test`)

**Interfaces:**
- Produces: `inventory.json` schema
```json
{"version": 1, "corpus": ["ก", "กั", "..."], "exhaustive": ["..."], "clusters": ["..."],
 "max_len": 3, "excluded": [{"pattern": "base+็+วรรณยุกต์", "why": "ไม่สร้างใน exhaustive และไม่พบใน corpus (รูปไม่เกิดในอักขรวิธีไทย)"}]}
```
- `clusters` = union เรียงตามลำดับ codepoint (ใช้กำหนด PUA index)

- [ ] **Step 1: เขียน self-test ที่ยังไม่ผ่าน (TDD)**

```python
# ท้าย tools/font/cluster_inventory.py
def self_test():
    cases = {"\u0e01": True, "\u0e01\u0e31": True, "\u0e01\u0e31\u0e49": True,
             "\u0e01\u0e38": True, "\u0e01\u0e49\u0e33": True, "\u0e40\u0e01": False,
             "\u0e01\u0e07": False, "A": False}
    ok = all(is_cluster(c) == want for c, want in cases.items())
    print("[inventory-selftest]", "PASS" if ok else "FAIL")
    return 0 if ok else 1
```

- [ ] **Step 2: รันให้เห็น fail**

Run: `python -X utf8 tools/font/cluster_inventory.py --self-test`
Expected: FAIL (is_cluster ยังไม่มี)

- [ ] **Step 3: implement**

```python
BASES = [chr(c) for c in range(0x0E01, 0x0E30) if c not in (0x0E24, 0x0E26, 0x0E2F)]
UPPERS = ["\u0e31","\u0e34","\u0e35","\u0e36","\u0e37","\u0e47","\u0e4d"]
STACKABLE = ["\u0e31","\u0e34","\u0e35","\u0e36","\u0e37"]     # ั ิ ี ึ ื
TONES = ["\u0e48","\u0e49","\u0e4a","\u0e4b","\u0e4c"]
LOWERS = ["\u0e38","\u0e39","\u0e3a"]
TONE_LOWERS = ["\u0e38","\u0e39"]
AM, NIK = "\u0e33", "\u0e4d"
EXCLUDED = [{"pattern": "base+็+วรรณยุกต์",
             "why": "ไม่สร้างใน exhaustive และไม่พบใน corpus (รูปไม่เกิดในอักขรวิธีไทย)"}]

def exhaustive():
    out = []
    for b in BASES:
        out.append(b)
        out += [b+m for m in UPPERS] + [b+m for m in TONES] + [b+m for m in LOWERS]
        out += [b+u+t for u in STACKABLE for t in TONES]
        out += [b+l+t for l in TONE_LOWERS for t in TONES]
        out += [b+t+AM for t in TONES] + [b+t+NIK for t in TONES]
        out += [b+AM+t for t in TONES] + [b+NIK+t for t in TONES]
        out += [b+AM, b+NIK]
    return sorted(set(out), key=lambda s: tuple(ord(c) for c in s))
```
(หมายเหตุ: ทั้ง "วรรณยุกต์+ำ/ํ" และ "ำ/ํ+วรรณยุกต์" ถูกสร้างใน exhaustive โดยตรง — corpus variant แยกไม่จำเป็น)

`is_cluster(s)`: ยาว 1-3, ตัวแรกเป็น base, ที่เหลือเป็น mark ที่ถูกต้องตามลำดับ (upper→tone, lower→tone, tone→ำ/ํ และ ำ/ํ→tone)

- [ ] **Step 4: corpus loader + เขียนไฟล์**

อ่าน `translations/*.json` (th) + `_non_i2.json` → สกัดกลุ่มด้วย regex `[\u0E01-\u0E2E][\u0E31\u0E34-\u0E3A\u0E47-\u0E4E]*` + เพิ่ม variant "ำ ก่อนวรรณยุกต์" (`b+AM+t`) จากคำจริง (เช่น `\u0e19\u0e33\u0e49`); merge กับ exhaustive → เขียน `inventory.json` (`ensure_ascii=False`, sorted `clusters`)

Run: `python -X utf8 tools/font/cluster_inventory.py --write`
Expected: `[OK] corpus 456 | exhaustive 3168 | clusters 3168 | max_len 3` (บันทึกตัวเลขจริงลง commit message)

- [ ] **Step 5: self-test ผ่าน + commit**

```powershell
python -X utf8 tools/font/cluster_inventory.py --self-test
git add tools/font/cluster_inventory.py tools/font/inventory.json
git commit -m "feat(font): cluster inventory generator (corpus+exhaustive) + tests"
```

---

### Task 3: HarfBuzz shaping + cluster map

**Files:**
- Create: `tools/font/shape_clusters.py`
- Create: `tools/font/cluster_map.json` (generate แล้ว commit)
- Create (gitignored): `tools/font/cluster_shapes.json`
- Test: `--self-test`

**Interfaces:**
- `shape_clusters.py --weight Regular --write-map` → generate map จาก inventory + shapes ต่อทุกน้ำหนักที่พบใน `assets/sarabun/`
- Produces `cluster_map.json`
```json
{"version": 1, "codepoint_base": "E000", "max_len": 3,
 "entries": {"ก": "E000", "กั": "E001", "…": "E…"}}
```
- Produces `cluster_shapes.json` (gitignored) `{weight: {cluster: [{"name": "uni0E49", "dx": -10, "dy": 0, "adv": 0}, …]}}`

- [ ] **Step 1: self-test ค่าที่พิสูจน์แล้ว (จาก probe 2026-09-21)**

```python
KNOWN = {
  "\u0e19\u0e49\u0e33": ["uni0E19", "uni0E4D0E49", "uni0E32"],   # น้ำ
  "\u0e1b\u0e49\u0e33": ["uni0E1B", "uni0E4D0E49.narrow", "uni0E32"],
  "\u0e0d\u0e38": ["yoYingthai.less", "uni0E38"],
  "\u0e10\u0e38": ["thoThanthai.less", "uni0E38"],
  "\u0e1b\u0e34\u0e48": ["uni0E1B", "uni0E34.narrow", "uni0E48.small"],
}
def self_test(font):
    ok = True
    for text, want in KNOWN.items():
        got = [g["name"] for g in shape(text, font)]
        ok &= got == want
        if got != want: print(f"[shape-selftest] FAIL {[hex(ord(c)) for c in text]}: {got}")
    print("[shape-selftest]", "PASS" if ok else "FAIL")
    return ok
```

- [ ] **Step 2: implement `shape(text, font)` ด้วย uharfbuzz + fontTools**

โหลด fontTools TTFont เพื่อ map glyph id → glyph name; `hb.shape` ด้วย `{"kern": True, "liga": True}`; เก็บ `x_offset/y_offset/x_advance` ต่อ glyph; assert `len(hb_glyphs) == len(fonttools_glyph_names)`; self-test รันกับ `assets/sarabun/Sarabun-Regular.ttf`

- [ ] **Step 3: generate map (deterministic)**

อ่าน `inventory.json` → เรียงตาม `clusters` (มีลำดับแล้ว) → `E000 + i`; เขียน `cluster_map.json`; assert จำนวน < 6400 (PUA BMP)

Run: `python -X utf8 tools/font/shape_clusters.py --self-test --write-map`
Expected: `[shape-selftest] PASS` + `[OK] map {M} clusters | max_len {L}`

- [ ] **Step 4: shape ทุกน้ำหนัก**

Run: `python -X utf8 tools/font/shape_clusters.py --all`
Expected: `[OK] shaped {M} clusters × 10 weights → tools/font/cluster_shapes.json`

- [ ] **Step 5: commit**

```powershell
git add tools/font/shape_clusters.py tools/font/cluster_map.json
git commit -m "feat(font): HarfBuzz cluster shaping + PUA map (10 weights)"
```

---

### Task 4: Font builder (Regular) + geometric parity gate G2′

**Files:**
- Create: `tools/font/build_cluster_font.py`
- Create: `tools/check_cluster_parity.py`
- Create: `assets/fonts/Sarabun-Regular-thai.ttf` (generate แล้ว commit)
- Test: `--self-test` ทั้งสองไฟล์

**Interfaces:**
- `build_cluster_font.py --style Regular` → `assets/fonts/Sarabun-Regular-thai.ttf`
- `check_cluster_parity.py --weight Regular` ตรวจ:
  1. **geometric**: ทุกข้อความ corpus + ทุก cluster: flat glyph sequence + absolute (x,y) จากฟอนต์ที่สร้าง == HarfBuzz
  2. **coverage**: corpus/inventory encodable 100% และ cmap มี PUA ครบ
- Produces (Task 8 ใช้): `FontService.FindAsset(string styleName)` — ไม่ใช่ใน task นี้

- [ ] **Step 1: negative test ก่อน (TDD)**

รัน `python -X utf8 tools/check_cluster_parity.py --weight Regular` ตอนที่ยังไม่มีฟอนต์
Expected: exit 2 `[FAIL] font not found: assets/fonts/Sarabun-Regular-thai.ttf`

- [ ] **Step 2: implement builder (composite + deterministic + self-check)**

```python
# composite ต่อ cluster: component แรก = base ที่ (0,0); mark ที่ (pen_i + dx, dy)
# pen_i = ผลรวม advance ของ glyph ก่อนหน้าใน cluster
# flags ของ GlyphComponent ต้องกำหนด (0) ไม่งั้น compile error (พิสูจน์แล้วจาก probe)
# strip GSUB/GPOS/GDEF/DSIG ฯลฯ + head epoch 1970 + recalcTimestamp=False (ตาม build_pua_font.py)
# self-check: เปิดไฟล์ที่เซฟ → PUA ครบ cmap, จำนวน glyph = เดิม + len(clusters), sha256
```

Run: `python -X utf8 tools/font/build_cluster_font.py --style Regular`
Expected: `[OK] Saved assets/fonts/Sarabun-Regular-thai.ttf (~{size} B) | sha256 …` + `[OK] self-check: {M}/{M} PUA`

- [ ] **Step 3: implement geometric comparator**

```python
def flatten_composite(font, cp):  # คืน [(name, x, y)] absolute
def hb_reference(font_path, text): # [(name, x, y)] absolute จาก uharfbuzz
# encode ด้วย cluster_map (Python) → ต่อ PUA glyph: encode(cluster) เป็น 1 composite
# เทียบ list ต่อ list: name ต้องตรง, |dx|,|dy| ต้องเท่ากันเป๊ะ (int)
# ครอบ: inventory clusters ทุกตัว + corpus ทุกข้อความ + EDGE_CASES เดิม
```
เพิ่ม `--self-test`: ใช้ corpus 5 ข้อความ (`น้ำ`, `ป้ำ`, `ปิ่`, `ญุ`, `เก่ง`) ต้อง PASS; และทดสอบ negative (แก้ composite 1 glyph ให้ dx เพี้ยน → ต้อง FAIL)

- [ ] **Step 4: รัน gate เต็ม**

Run: `python -X utf8 tools/check_cluster_parity.py --weight Regular`
Expected: `[PASS] geometric parity: {N} texts | coverage 100% ({M} clusters)`

- [ ] **Step 5: commit**

```powershell
git add tools/font/build_cluster_font.py tools/check_cluster_parity.py assets/fonts/Sarabun-Regular-thai.ttf
git commit -m "feat(font): cluster font builder (Regular) + geometric parity gate G2'"
```

---

### Task 5: S2 spike — composite glyph บน TMP ในเกม

**Files:**
- Modify: `src/Typography/FontService.cs` (ชั่วคราว)
- Create: `doc/history/2026-09-21-spike-s2-composite.md`

**Interfaces:**
- Consumes: `assets/fonts/Sarabun-Regular-thai.ttf` + `cluster_map.json` (Task 3/4)

- [ ] **Step 1: ต่อชั่วคราว (throwaway)**

ใน `FontService.FixFontCoroutine()`: ใช้ `CreateFontFromFile` กับ `assets/fonts/Sarabun-Regular-thai.ttf` (คัดลอกไป `_FFThai2Cache`) แทนฟอนต์ PUA เดิม → `RegisterOnAllFonts`

- [ ] **Step 2: ทดสอบในเกมแบบ raw-encoded**

ก่อนเปิดเกม: เขียน `dump/capture.py` (ตาม phase6 M4 Step 4) เตรียมทดสอบคำที่มี cluster
เปิดเกม → ตรวจเมนู/ข้อความไทยที่ต้องมีสระ-วรรณยุกต์ → ถ่ายภาพ
Expected: ไม่มี tofu, ไม่มี clipping ของ mark, glyph cluster แสดงถูก

- [ ] **Step 3: บันทึกผล S2**

`doc/history/2026-09-21-spike-s2-composite.md`: log, ภาพ, ข้อสรุป atlas (1024² พอหรือต้อง 2048²), ข้อสังเกต clipping ขอบ glyph

- [ ] **Step 4: revert + commit**

```powershell
git add doc/history/2026-09-21-spike-s2-composite.md
git commit -m "docs(font): S2 composite-on-TMP spike evidence"
```

---

### Task 6: สร้างครบ 10 น้ำหนัก + coverage/collision gate ใหม่

**Files:**
- Modify: `tools/font/build_cluster_font.py` (`--all`)
- Create: `tools/font/render_reference.py`
- Create: `tools/font/edge_cases.py` (ย้าย `EDGE_CASES` มาจาก `check_shaper_parity.py` ก่อนถูกลบใน Task 7)
- Modify: `tools/check_font_collisions.py`
- Create: `assets/fonts/*.ttf` ×10 (generate แล้ว commit)
- Test: `--self-test` ของทั้งสองไฟล์

**Interfaces:**
- `build_cluster_font.py --all` → สร้าง 10 ไฟล์ (Regular, Italic, BoldItalic + 7 น้ำหนัก)
- `render_reference.py --font <src.ttf> --text <hex>` (debug tool) ใช้ patched-cmap เพื่อ render glyph ใดๆ ด้วย PIL
- `check_font_collisions.py --weight Regular|…|all` — ใช้ encoded corpus + นโยบาย:
  - intra-cluster hit = unexpected เสมอ
  - cross-cluster hit: cap = px ที่ HB reference ทำ (คำนวณต่อคู่ต่อข้อความ); เกิน = unexpected

- [ ] **Step 1: `--all` + self-check ทุกไฟล์**

Run: `python -X utf8 tools/font/build_cluster_font.py --all`
Expected: 10 บรรทัด `[OK] Saved …` + `[OK] self-check`; ถ้ามีไฟล์ใด PUA ไม่ครบ = exit 1

- [ ] **Step 2: implement `render_reference.py` (patched cmap)**

```python
"""Render HB-shaped text ด้วย PIL โดยไม่ต้องพึ่ง deps ใหม่:
สร้างสำเนาฟอนต์ชั่วคราวที่ map glyph name ทุกตัวที่ใช้ → PUA F000+i แล้วใช้ font.getmask2"""
```
เพิ่ม self-test: render `น้ำ` จาก Regular reference → ink bbox ต้องไม่ว่าง และมี mark ลอยเหนือ base (assert bbox height > base-only)

- [ ] **Step 3: upgrade collision gate**

- corpus ใหม่: `encoded = encode(text, cluster_map)` แทน `shaper_ref.adjust`
- เปลี่ยน import `EDGE_CASES` เป็น `from edge_cases import EDGE_CASES`
- เพิ่มโหมดคำนวณ reference budget: สำหรับแต่ละ hit `(cp_a, cp_b)` ในข้อความ ให้ map กลับเป็น cluster index → หา glyph pair ที่ตรงกันใน HB output → วัด px ด้วย `render_reference` → cap
- เก็บ allowlist เดิมเป็น fallback สำหรับกรณี reference วัดไม่ได้ (log `[WARN]`)

Run: `python -X utf8 tools/check_font_collisions.py --weight Regular`
Expected: `[PASS] 0 unexpected collisions in {N} clusters ({H} hb-intended hits within cap)`

- [ ] **Step 4: รัน all weights + self-test**

Run: `python -X utf8 tools/check_font_collisions.py --weight all --self-test`
Expected: self-test PASS 4/4 + PASS ทุกน้ำหนัก (หรือรายงานคู่ที่ต้อง triage พร้อมภาพ)

- [ ] **Step 5: commit**

```powershell
git add tools/font/build_cluster_font.py tools/font/render_reference.py tools/check_font_collisions.py assets/fonts
git commit -m "feat(font): all 10 cluster fonts + HB-budget collision gate (G4')"
```

---

### Task 7: C# ThaiClusterEncoder + encoder parity gate

**Files:**
- Create: `src/Typography/ThaiClusterEncoder.cs`
- Modify: `tools/parity_check/ParityCheck.csproj`
- Modify: `tools/parity_check/Program.cs`
- Create: `tools/check_encoder_parity.py`
- Delete: `tools/shaper_ref.py`, `tools/check_shaper_parity.py`
- Note: `src/Typography/ThaiTextShaper.cs` ถูกลบใน Task 8 (หลัง `TmpTextPatch` เลิกอ้าง)
- Test: `--self-test` + parity บน corpus

**Interfaces:**
- Produces:
```csharp
namespace FFThaiTranslation2.Typography
{
    public static class ThaiClusterEncoder
    {
        public static string Encode(string text, IReadOnlyDictionary<string,string> map, int maxKeyLength);
        public static bool IsEncoded(string s);       // มี PUA E000–F8FF
        public static bool HasThai(string s);          // 0E00–0E7F
    }
}
```
- `ParityCheck` CLI เปลี่ยนเป็น `ParityCheck <map.json> <input.json> <output.json>` (encode)

- [ ] **Step 1: เขียน parity test ก่อน (TDD) + corpus**

`tools/check_encoder_parity.py`:
- corpus = translations ทั้งหมด + `_non_i2.json` + EDGE_CASES (จาก `check_shaper_parity.py` เดิม ย้ายมา)
- รัน `dotnet run --project tools/parity_check -- cluster_map.json input.json output.json`
- เทียบกับ Python encoder (`encode_ref` ในไฟล์นี้ ใช้ logic เดียวกับที่ Task 3 ใช้)
- Expected 100% byte-for-byte

รันตอนยังไม่มี encoder → FAIL ชัดเจน

- [ ] **Step 2: implement C# encoder**

```csharp
public static string Encode(string text, IReadOnlyDictionary<string,string> map, int maxKeyLength)
{
    if (string.IsNullOrEmpty(text) || map == null || map.Count == 0) return text;
    var sb = new StringBuilder(text.Length);
    for (int i = 0; i < text.Length; )
    {
        int max = Math.Min(maxKeyLength, text.Length - i);
        bool matched = false;
        for (int len = max; len >= 1; len--)   // longest-match
        {
            if (map.TryGetValue(text.Substring(i, len), out var pua))
            { sb.Append(pua); i += len; matched = true; break; }
        }
        if (!matched) { sb.Append(text[i]); i++; }
    }
    return sb.ToString();
}
```
หมายเหตุ: ต้องไม่แตะอักษรที่ไม่ใช่ base ไทย (loop จับคู่แล้วไม่เจอ = copy ผ่าน) และห้ามแตะ PUA (ไม่อยู่ใน map)

- [ ] **Step 3: รัน parity ให้ผ่าน**

Run: `python -X utf8 tools/check_encoder_parity.py`
Expected: `[PASS] 100% encoder parity: {N} strings`

- [ ] **Step 4: ลบ tooling เก่าของ PUA-27 + แก้ parity_check project**

`ParityCheck.csproj` เปลี่ยน Compile เป็น `..\..\src\Typography\ThaiClusterEncoder.cs`; ลบ `tools/shaper_ref.py` + `tools/check_shaper_parity.py`; `check_font_collisions.py` import `edge_cases` แล้ว (Task 6)
(`src/Typography/ThaiTextShaper.cs` ยังอยู่ชั่วคราว — ลบใน Task 8)

Run: `dotnet build -c Release`
Expected: ผ่าน (mod ยังใช้ ThaiTextShaper อยู่จนถึง Task 8)

- [ ] **Step 5: commit**

```powershell
git add src/Typography/ThaiClusterEncoder.cs tools/parity_check tools/check_encoder_parity.py tools/shaper_ref.py tools/check_shaper_parity.py
git commit -m "feat(runtime): ThaiClusterEncoder (pure) + C#/Python parity gate"
```

---

### Task 8: FontService 10 assets + weight tables + runtime wiring

**Files:**
- Modify: `src/Typography/FontService.cs`
- Modify: `src/Typography/ClusterMap.cs` (create)
- Modify: `src/Patches/TmpTextPatch.cs`
- Modify: `src/Plugin.cs`
- Modify: `FFThaiTranslation2.csproj`
- Delete: `assets/thai_font.ttf` (PUA-27), `src/Typography/ThaiTextShaper.cs`, `tools/font/profile_sarabun.json`, `tools/build_pua_font.py`

**Interfaces:**
- `ClusterMap.Load(Assembly asm) → bool`, `ClusterMap.Map` (`IReadOnlyDictionary<string,string>`), `ClusterMap.MaxKeyLength`
- `FontService.ExtractBundledFonts()`, `FontService.EnsureFallbackOnce()`, `FontService.Tick()` (มีอยู่เดิม)
- log lines (G5′ ตรวจ):
  - `[FONT] Thai assets ready: 10`
  - `[FONT] Thai fallback added to {n} TMP fonts`
  - `[FONT] weight tables updated on {n} TMP fonts`
  - `[CMP] encoded groups: {x} | unmapped: {y}` (y ต้อง 0)

- [ ] **Step 1: ClusterMap + csproj**

`ClusterMap.Load` ใช้ Newtonsoft (`MelonLoader` มีให้): อ่าน embedded `FFThaiTranslation2.cluster_map.json` → `entries` เป็น `Dictionary<string,string>` + `max_len`; log `[CMP] cluster map: {n} entries (max {len})`
csproj: embed 10 ฟอนต์ (`assets/fonts/*.ttf` → `FFThaiTranslation2.fonts.{filename}`) + `cluster_map.json`; `VerifyEmbeddedResources` ระบุไฟล์ทั้ง 13

- [ ] **Step 2: FontService**

- `ExtractBundledFonts()`: loop 10 resource names → `_FFThai2Cache/{name}`; log `Thai assets ready: 10`
- `CreateThaiAssets()`: `CreateFontFromFile` ต่อไฟล์; ตั้งชื่อ `FFThai-{Style}` (เช่น `FFThai-BoldItalic`); `DontDestroyOnLoad`
- `ApplyToAllFonts()`: ทุก TMP font asset → (ก) เติม `FFThai-Regular` เข้า fallback list (ข) เติม weight table ตาม Task 1 `EnsureWeightTables` (ทุก slot 1-9 + italic slots 4/7) — log `weight tables updated on {n} TMP fonts`
- `Tick()` เรียก `ApplyToAllFonts()` เหมือนเดิม (late fonts)

- [ ] **Step 3: TmpTextPatch + Plugin**

`TmpTextPatch.Postfix`: แทน 27-PUA adjuster ด้วย
```csharp
if (LanguageState.IsThai && TranslationStore.NonI2Count > 0 && !ThaiClusterEncoder.HasThai(text)
    && text.Length < 64 && TranslationStore.TryGetNonI2(text, out string translated))
{
    string replaced = ThaiClusterEncoder.Encode(translated, ClusterMap.Map, ClusterMap.MaxKeyLength);
    if (replaced != text) __instance.text = replaced;
    return;
}
// [EN?] diagnostic เดิมคงไว้
if (!ThaiClusterEncoder.HasThai(text) || ThaiClusterEncoder.IsEncoded(text)) return;
string encoded = ThaiClusterEncoder.Encode(text, ClusterMap.Map, ClusterMap.MaxKeyLength);
if (encoded != text) { __instance.text = encoded; Interlocked.Increment(ref _encodedGroups); }
else Interlocked.Increment(ref _unmapped);
```
Plugin: `FontService.ExtractBundledFonts()` → `ClusterMap.Load(...)` → `TranslationStore.Load` → `PreferencesStore.Init` → `PatchRegistrar.ApplyAll`; `OnUpdate` คงเดิม + log สรุป `[CMP] encoded groups: … | unmapped: …` ครั้งเดียวหลัง 30s (timer แบบเดียวกับ I2Injector)

- [ ] **Step 4: build + gate เบื้องต้น**

Run: `dotnet build -c Release`
Expected: `Build succeeded`, `0 Warning(s)`, `[G-03] build completeness OK (13 resource(s))`

- [ ] **Step 5: commit**

```powershell
git add src FFThaiTranslation2.csproj assets/thai_font.ttf tools/build_pua_font.py tools/font/profile_sarabun.json
git commit -m "feat(runtime): 10-weight cluster fonts + weight tables + encoder wiring"
```

---

### Task 9: G5′ log checker + render sheets + docs + release_check

**Files:**
- Modify: `tools/check_runtime_log.py`
- Modify: `tools/render_sheets.py`
- Modify: `tools/release_check.py` (เฉพาะข้อความ/asset list ถ้าจำเป็น)
- Modify: `doc/FONT_PIPELINE.md`, `doc/QA_GATES.md`, `doc/ARCHITECTURE.md`
- Create: `doc/FONT_TMP_THAI_GUIDE.md` (reusable)

**Interfaces:**
- G5 required เพิ่ม: `[FONT] Thai assets ready: 10`, `[FONT] weight tables updated on {n>0} TMP fonts`, `[CMP] encoded groups:` โดย `unmapped: 0`
- render sheets: `dump/font_test/{rules,words,long}_{style}.png` ต่อน้ำหนัก (อย่างน้อย Regular+Bold)

- [ ] **Step 1: แก้ check_runtime_log.py + self-test 3 fixtures เดิม**

Run: `python -X utf8 tools/check_runtime_log.py --self-test`
Expected: fixture A/B/C ผ่านตามความหมายใหม่

- [ ] **Step 2: render_sheets.py ใช้ encoded text + ต่อน้ำหนัก**

Run: `python -X utf8 tools/render_sheets.py --weights Regular,Bold`
Expected: ภาพใน `dump/font_test/` ครบ (ผู้ใช้ตรวจตา)

- [ ] **Step 3: อัปเดตเอกสาร**

- `FONT_PIPELINE.md`: เขียนใหม่ตาม spec §3-6 (HB pipeline, gates, artifacts)
- `QA_GATES.md`: G2′/G4′/G5′ นิยามใหม่ + trigger matrix
- `ARCHITECTURE.md`: module map (ThaiClusterEncoder/ClusterMap/FontService) + dependency rules
- `FONT_TMP_THAI_GUIDE.md`: ความรู้ reusable — TMP ไม่มี shaping, ทางเลือก, weight table trick, วิธี bake, gates

- [ ] **Step 4: commit**

```powershell
git add tools doc
git commit -m "docs(font): pipeline/gates/architecture + reusable TMP Thai guide"
```

---

### Task 10: Full gates + merge + ปรับ phase6 plan

**Files:**
- Modify: `doc/history/2026-09-21-phase6-release-plan.md` (M4 เพิ่ม bold/weight smoke + แก้จำนวน asset)
- Modify: `doc/releases/v1.0.0.md` (ถ้ามีแล้ว)

- [ ] **Step 1: รันชุด gate เต็ม (font)**

```powershell
dotnet build -c Release
python -X utf8 tools/check_encoder_parity.py
python -X utf8 tools/check_cluster_parity.py --all
python -X utf8 tools/check_font_collisions.py --weight all
python -X utf8 tools/check_translations.py
```
Expected: ทุกตัว PASS

- [ ] **Step 2: merge กลับเข้า `feat/phase6-release`**

```powershell
git checkout feat/phase6-release
git merge --no-ff feat/font-cluster-overhaul -m "feat(font): HB-exact cluster overhaul (v1.0.0 scope)"
```

- [ ] **Step 3: อัปเดต phase6 M4 (เพิ่มขั้นตอน)**

เพิ่มใน M4: ถ่ายภาพ `<b>` Thai (เทียบตัวหนาแท้), ตรวจ weight ปกติไม่เปลี่ยน, `[CMP] … unmapped: 0` ใน G5

- [ ] **Step 4: commit + รายงานสถานะ**

```powershell
git add doc/history/2026-09-21-phase6-release-plan.md
git commit -m "docs(phase6): M4 font checks for cluster overhaul"
```
จากนั้นรัน M4 (smoke) → M5 (G6 + tag) ตาม `doc/history/2026-09-21-phase6-release-plan.md` — **ไม่ใช่ส่วนของแผนนี้** แต่เป็น acceptance ปลายทาง

---

## Self-Review (เขียนเสร็จ ตรวจแล้ว)

- Spec §3.1 pipeline → Task 2/3/4/6; §3.2 runtime → Task 7/8; §4 model → Task 2/7; §5 weights/bold → Task 1/6/8; §6 gates → Task 4/6/7/9; §7 spikes → Task 1/5; §8 release → Task 10; §9 artifacts → ทุก task; §10 risks → Task 1 (bold), 4/6 (coverage/size), 8 (atlas/log)
- ไม่มี TBD/TODO; ทุกคำสั่งมี expected output
- ชื่อ type/signature ตรงกันระหว่าง task: `ThaiClusterEncoder.Encode`, `ClusterMap.Load/Map/MaxKeyLength`, `EnsureWeightTables`, `cluster_map.json` schema, log lines
