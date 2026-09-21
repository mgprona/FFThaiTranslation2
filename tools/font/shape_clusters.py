"""Shape Thai clusters with HarfBuzz + build PUA cluster map for the font pipeline.

Usage:
  python -X utf8 tools/font/shape_clusters.py --self-test
  python -X utf8 tools/font/shape_clusters.py --write-map
  python -X utf8 tools/font/shape_clusters.py --all
"""

import argparse
import json
import sys
from pathlib import Path

import uharfbuzz as hb
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parents[2]
FONT_DIR = ROOT / "assets" / "sarabun"
HERE = Path(__file__).resolve().parent
INVENTORY = HERE / "inventory.json"
MAP_OUT = HERE / "cluster_map.json"
SHAPES_OUT = HERE / "cluster_shapes.json"

CODEPOINT_BASE = 0xE000
MAX_CODEPOINTS = 6400
WEIGHT_ORDER = [
    "Thin",
    "ExtraLight",
    "Light",
    "Regular",
    "Medium",
    "SemiBold",
    "Bold",
    "ExtraBold",
    "Italic",
    "BoldItalic",
]

KNOWN = {
    "\u0e19\u0e49\u0e33": ["uni0E19", "uni0E4D0E49", "uni0E32"],  # น้ำ
    "\u0e1b\u0e49\u0e33": ["uni0E1B", "uni0E4D0E49.narrow", "uni0E32"],  # ป้ำ
    "\u0e0d\u0e38": ["yoYingthai.less", "uni0E38"],  # ญุ
    "\u0e10\u0e38": ["thoThanthai.less", "uni0E38"],  # ฐุ
    "\u0e1b\u0e34\u0e48": ["uni0E1B", "uni0E34.narrow", "uni0E48.small"],  # ปิ่
}


def load_font(path):
    blob = hb.Blob.from_file_path(str(path))
    font = hb.Font(hb.Face(blob))
    order = TTFont(str(path)).getGlyphOrder()
    return font, order


def shape(text, font):
    hbfont, order = font
    buf = hb.Buffer()
    buf.add_str(text)
    buf.guess_segment_properties()
    hb.shape(hbfont, buf, {"kern": True, "liga": True})
    infos, positions = buf.glyph_infos, buf.glyph_positions
    assert len(infos) == len(positions), f"glyph/position count mismatch for {text!r}"
    glyphs = []
    for info, pos in zip(infos, positions):
        assert 0 <= info.codepoint < len(order), f"gid {info.codepoint} out of range"
        glyphs.append(
            {
                "name": order[info.codepoint],
                "dx": pos.x_offset,
                "dy": pos.y_offset,
                "adv": pos.x_advance,
            }
        )
    return glyphs


def self_test(font):
    ok = True
    for text, want in KNOWN.items():
        got = [g["name"] for g in shape(text, font)]
        ok &= got == want
        if got != want:
            print(f"[shape-selftest] FAIL {[hex(ord(c)) for c in text]}: {got}")
    print("[shape-selftest]", "PASS" if ok else "FAIL")
    return ok


def load_inventory():
    inv = json.loads(INVENTORY.read_text(encoding="utf-8"))
    clusters = inv["clusters"]
    assert len(clusters) == len(set(clusters)), "inventory has duplicate clusters"
    return inv


def write_json(path, obj):
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(obj, f, ensure_ascii=False, indent=2)
        f.write("\n")


def write_map():
    inv = load_inventory()
    clusters = inv["clusters"]
    assert len(clusters) < MAX_CODEPOINTS, f"{len(clusters)} clusters exceeds PUA BMP"
    entries = {c: f"{CODEPOINT_BASE + i:04X}" for i, c in enumerate(clusters)}
    out = {
        "version": 1,
        "codepoint_base": f"{CODEPOINT_BASE:04X}",
        "max_len": inv["max_len"],
        "entries": entries,
    }
    write_json(MAP_OUT, out)
    print(f"[OK] map {len(clusters)} clusters | max_len {inv['max_len']}")
    return 0


def discover_weights():
    found = {}
    for path in FONT_DIR.glob("Sarabun-*.ttf"):
        weight = path.stem[len("Sarabun-") :]
        if weight in WEIGHT_ORDER:
            found[weight] = path
    return [w for w in WEIGHT_ORDER if w in found]


def shape_all(weights=None):
    inv = load_inventory()
    clusters = inv["clusters"]
    names = weights or discover_weights()
    bad = [w for w in names if w not in WEIGHT_ORDER]
    if bad:
        print(f"[ERROR] unknown weights: {bad}", file=sys.stderr)
        return 1
    if not names:
        print("[ERROR] no Sarabun fonts in assets/sarabun/", file=sys.stderr)
        return 1
    shapes = {}
    for weight in names:
        font = load_font(FONT_DIR / f"Sarabun-{weight}.ttf")
        order_set = set(font[1])
        per = {}
        for cluster in clusters:
            glyphs = shape(cluster, font)
            assert glyphs, f"empty shaping for {cluster!r} in {weight}"
            for g in glyphs:
                assert g["name"] in order_set, f"unknown glyph {g['name']} in {weight}"
            per[cluster] = glyphs
        shapes[weight] = per
    write_json(SHAPES_OUT, shapes)
    rel = SHAPES_OUT.relative_to(ROOT).as_posix()
    print(
        f"[OK] shaped {len(clusters)} clusters \u00d7 {len(names)} weights \u2192 {rel}"
    )
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--write-map", action="store_true")
    ap.add_argument("--all", action="store_true")
    ap.add_argument(
        "--weight", action="append", help="limit --all to this weight (repeatable)"
    )
    a = ap.parse_args()
    if not (a.self_test or a.write_map or a.all or a.weight):
        ap.error("nothing to do: pass --self-test, --write-map and/or --all")
    rc = 0
    if a.self_test:
        font = load_font(FONT_DIR / "Sarabun-Regular.ttf")
        rc |= 0 if self_test(font) else 1
    if a.write_map:
        rc |= write_map()
    if a.all or a.weight:
        rc |= shape_all(a.weight)
    sys.exit(rc)


if __name__ == "__main__":
    main()
