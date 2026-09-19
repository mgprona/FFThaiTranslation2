"""Build ฟอนต์ไทย PUA (U+F700–F71A) จาก profile — pipeline ของ v2 (FONT_PIPELINE.md §3)

หลักการ:
  1. PUA glyph = สำเนา glyph ต้นทาง + shift (dx, dy) **ก่อน** ยก default tones
     (ถ้ายกก่อน สำเนาจะถูกยกซ้อน — บทเรียนเดิม)
  2. default tones U+0E48..0E4C ถูกยกขึ้น (mark_x, default_shift_up) เพราะ TMP
     วาด mark ที่ตำแหน่งฟอนต์ตรงๆ ไม่มี GPOS
  3. strip ตาราง shaping ทั้งหมด (TMP เรนเดอร์ระดับ codepoint)
  4. deterministic: fix head.created/modified + recalcTimestamp=False → build ซ้ำ sha256 ตรง

Usage:
    python -X utf8 tools/build_pua_font.py --profile sarabun [--auto] [--write]
"""

import argparse
import hashlib
import json
import sys
from copy import deepcopy
from pathlib import Path

from fontTools import version as FONTTOOLS_VERSION
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parents[1]
PROFILES = ROOT / "tools" / "font"

PUA_RANGE = range(0xF700, 0xF71B)  # 27 glyphs (B-69)
STRIP_TABLES = (
    "GSUB",
    "GPOS",
    "GDEF",
    "kern",
    "fvar",
    "gvar",
    "avar",
    "cvar",
    "STAT",
    "MVAR",
    "HVAR",
    "VVAR",
    "DSIG",
    "meta",
)
HEAD_EPOCH = 2082844800  # 1970-01-01 ใน Mac epoch (fontTools เตือนถ้าต่ำกว่านี้)

# วรรณยุกต์/สระที่ต้องยก default (ค่าอ้าง B-62: ต้องไม่จมใต้ ำ)
TONE_CODES = range(0x0E48, 0x0E4D)
LOWER_CODES = range(0x0E38, 0x0E3B)


def resolve(value, shifts):
    """dx/dy ใน profile เป็น int หรือชื่อ preset ใน shifts"""
    return shifts[value] if isinstance(value, str) else value


def glyph_bbox(font, name):
    glyph = font["glyf"].get(name)
    if glyph is None or glyph.numberOfContours == 0:
        return None
    return (glyph.xMin, glyph.yMin, glyph.xMax, glyph.yMax)


def auto_default_shift_up(font, gap):
    """derive จาก upper vowel ที่สูงสุดที่ใช้จริง (ี/ื) + gap - tone yMin (ห้ามใช้ ิ ตัวเดียว)"""
    cmap = font.getBestCmap()
    tops = [glyph_bbox(font, cmap[cp]) for cp in (0x0E35, 0x0E37) if cp in cmap]  # ี, ื
    tone = glyph_bbox(font, cmap[0x0E48]) if 0x0E48 in cmap else None
    if not tops or tone is None:
        raise SystemExit("[FAIL] upper vowel / tone glyph missing from font")
    top = max(b[3] for b in tops if b)
    return max(0, top + gap - tone[1])


def shift_glyph(glyph, x_off, y_off, glyf):
    if glyph.numberOfContours == 0 and getattr(glyph, "components", None):
        for comp in glyph.components:
            comp.x += x_off
            comp.y += y_off
    elif getattr(glyph, "coordinates", None) is not None:
        coords = glyph.coordinates
        for i in range(len(coords)):
            coords[i] = (coords[i][0] + x_off, coords[i][1] + y_off)
    glyph.recalcBounds(glyf)


def load_profile(profile_path):
    profile = json.loads(profile_path.read_text(encoding="utf-8"))
    pua = sorted(int(entry[0], 16) for entry in profile["pua"])
    if pua != list(PUA_RANGE):
        raise SystemExit(
            f"[FAIL] profile must contain all 27 PUA U+F700..F71A (found {len(pua)})"
        )
    return profile


def build(profile_path, auto=False, write=False):
    profile = load_profile(profile_path)
    shifts = profile["shifts"]
    font_in = ROOT / profile["font_in"]
    font_out = ROOT / profile["font_out"]

    print(
        f"[OK] fontTools {FONTTOOLS_VERSION} | building '{profile['name']}' from {font_in.name}"
    )
    font = TTFont(font_in, recalcTimestamp=False)
    print(f"[OK] UPM={font['head'].unitsPerEm} glyphs={len(font.getGlyphOrder())}")

    if "fvar" in font:
        var = profile.get("variable") or {"wght": 400}
        from fontTools.varLib.instancer import instantiateVariableFont

        instantiateVariableFont(font, var, inplace=True)
        print(f"[OK] Instantiated variable font at {var}")

    if auto:
        derived = auto_default_shift_up(font, shifts["gap"])
        print(
            f"[AUTO] default_shift_up={derived} "
            f"(profile={shifts['default_shift_up']}, mark_x/left_x/desc_y kept from profile)"
        )
        shifts["default_shift_up"] = derived
        if write:
            profile_path.write_text(
                json.dumps(profile, indent=2, ensure_ascii=False) + "\n",
                encoding="utf-8",
            )
            print(f"[OK] Wrote tuned shifts back to {profile_path.name}")

    glyf = font["glyf"]
    hmtx = font["hmtx"]
    cmap = font.getBestCmap()

    # 1) PUA glyphs ก่อนยก default tones (glyf.__setitem__ ต่อชื่อเข้า glyphOrder ให้เอง)
    added = 0
    for pua_hex, src_hex, dx_ref, dy_ref in profile["pua"]:
        pua = int(pua_hex, 16)
        src = int(src_hex, 16)
        dx = resolve(dx_ref, shifts)
        dy = resolve(dy_ref, shifts)
        src_name = cmap.get(src)
        if not src_name or src_name not in glyf:
            raise SystemExit(f"[FAIL] source glyph U+{src:04X} ({src_name}) not found")
        pua_name = f"uni{pua:04X}"
        new_glyph = deepcopy(glyf[src_name])
        width, lsb = hmtx[src_name]
        shift_glyph(new_glyph, dx, dy, glyf)
        glyf[pua_name] = new_glyph
        hmtx[pua_name] = (width, lsb + dx)
        added += 1
    print(
        f"[OK] Added {added}/{len(profile['pua'])} PUA glyphs (pre-default-shift copies)"
    )

    # 2) ยก default tones + เลื่อนสระล่างตาม mark_x
    dsu, mx = shifts["default_shift_up"], shifts["mark_x"]
    for cp in TONE_CODES:
        name = cmap.get(cp)
        if name in glyf:
            shift_glyph(glyf[name], mx, dsu, glyf)
    for cp in LOWER_CODES:
        name = cmap.get(cp)
        if name in glyf:
            shift_glyph(glyf[name], mx, 0, glyf)
    print(
        f"[OK] Raised default tones U+0E48..4C by ({mx}, {dsu}); shifted U+0E38..3A by {mx}"
    )

    # 3) เพิ่ม PUA เข้า cmap format 4 ทุกตาราง Unicode แล้วตรวจว่าครบจริง
    unicode4 = [
        sub for sub in font["cmap"].tables if sub.isUnicode() and sub.format == 4
    ]
    if not unicode4:
        raise SystemExit("[FAIL] no Unicode format 4 cmap subtable")
    for sub in unicode4:
        for pua_hex, *_ in profile["pua"]:
            sub.cmap[int(pua_hex, 16)] = f"uni{int(pua_hex, 16):04X}"
    for sub in unicode4:
        missing = [
            pua_hex
            for pua_hex, *_ in profile["pua"]
            if int(pua_hex, 16) not in sub.cmap
        ]
        if missing:
            raise SystemExit(f"[FAIL] PUA missing from cmap format 4: {missing}")

    # 4) strip shaping tables + deterministic timestamp
    stripped = [tag for tag in STRIP_TABLES if tag in font]
    for tag in stripped:
        del font[tag]
    font["head"].created = HEAD_EPOCH
    font["head"].modified = HEAD_EPOCH
    print(f"[OK] Stripped: {stripped}")

    font_out.parent.mkdir(parents=True, exist_ok=True)
    font.save(font_out)

    # 5) self-check: เปิดไฟล์ที่เซฟ + ยืนยัน PUA ครบ cmap + timestamp คงที่
    check = TTFont(font_out)
    check_cmap = check.getBestCmap()
    missing = [hex(cp) for cp in PUA_RANGE if cp not in check_cmap]
    if missing:
        raise SystemExit(f"[FAIL] cmap ขาด PUA: {missing}")
    if check["head"].created != HEAD_EPOCH or check["head"].modified != HEAD_EPOCH:
        raise SystemExit("[FAIL] head timestamp ไม่คงที่ (determinism เสีย)")
    sha = hashlib.sha256(font_out.read_bytes()).hexdigest()
    shown = font_out.relative_to(ROOT) if font_out.is_relative_to(ROOT) else font_out
    print(f"[OK] Saved {shown} ({font_out.stat().st_size:,} bytes)")
    print(f"[OK] self-check: 27/27 PUA in cmap | sha256 {sha}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--profile", default="sarabun", help="profile name in tools/font/")
    ap.add_argument(
        "--auto", action="store_true", help="compute default_shift_up from glyph bboxes"
    )
    ap.add_argument(
        "--write", action="store_true", help="with --auto: persist shifts to profile"
    )
    args = ap.parse_args()
    build(PROFILES / f"profile_{args.profile}.json", auto=args.auto, write=args.write)
