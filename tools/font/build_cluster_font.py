"""Build the Thai cluster font (PUA composites) for one Sarabun style.

Every inventory cluster becomes one composite glyph at its cluster_map
codepoint: components are the source glyphs HarfBuzz produced, positioned at
the shaping pen (`x = pen + dx`, `y = dy`; pen = sum of advances before the
component). Cluster advance = sum of component advances.

The font strips all shaping tables (TMP renders per codepoint) and is built
deterministically (head epoch + recalcTimestamp=False) so rebuilds hash equal.

Usage:
    python -X utf8 tools/font/build_cluster_font.py --style Regular
    python -X utf8 tools/font/build_cluster_font.py --self-test
"""

import argparse
import hashlib
import json
import sys
from io import BytesIO
from pathlib import Path

from fontTools import version as FONTTOOLS_VERSION
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables._g_l_y_f import Glyph, GlyphComponent

ROOT = Path(__file__).resolve().parents[2]
FONT_DIR = ROOT / "assets" / "sarabun"
OUT_DIR = ROOT / "assets" / "fonts"
HERE = Path(__file__).resolve().parent
INVENTORY = HERE / "inventory.json"
CLUSTER_MAP = HERE / "cluster_map.json"
CLUSTER_SHAPES = HERE / "cluster_shapes.json"

# mirror tools/build_pua_font.py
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
HEAD_EPOCH = 2082844800  # 1970-01-01 Mac epoch (fontTools warns below this)
WEIGHTS = (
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
)


def load_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def add_composite(glyf, hmtx, name, shaped):
    """One composite glyph from a shaped cluster; returns its advance."""
    if not shaped:
        raise SystemExit(f"[FAIL] empty shaping for {name}")
    glyph = Glyph()
    glyph.numberOfContours = -1
    glyph.components = []
    pen = 0
    for g in shaped:
        comp = GlyphComponent()
        comp.glyphName = g["name"]
        comp.x = pen + g["dx"]
        comp.y = g["dy"]
        comp.flags = 0  # compile() adds ARGS_ARE_XY_VALUES; attr must exist
        glyph.components.append(comp)
        pen += g["adv"]
    glyph.recalcBounds(glyf)
    glyf[name] = glyph  # appends to glyf.glyphOrder (shared with glyph order)
    hmtx[name] = (pen, glyph.xMin)
    return pen


def build(style, out_path=None, verbose=True):
    if not CLUSTER_SHAPES.exists():
        raise SystemExit(
            "[FAIL] tools/font/cluster_shapes.json not found — run: python -X utf8 tools/font/shape_clusters.py --all"
        )
    entries = load_json(CLUSTER_MAP)["entries"]
    clusters = load_json(INVENTORY)["clusters"]
    shapes = load_json(CLUSTER_SHAPES)[style]
    if list(entries) != clusters or list(shapes) != clusters:
        raise SystemExit(
            "[FAIL] cluster_map / cluster_shapes out of sync with inventory"
        )

    src = FONT_DIR / f"Sarabun-{style}.ttf"
    font = TTFont(src, recalcTimestamp=False)
    glyph_order = font.getGlyphOrder()
    glyf, hmtx = font["glyf"], font["hmtx"]
    original = len(glyph_order)
    if verbose:
        print(
            f"[OK] fontTools {FONTTOOLS_VERSION} | {src.name}: {original} glyphs + {len(clusters)} clusters"
        )

    for cluster, hex_cp in entries.items():
        name = f"cluster_{hex_cp}"
        for g in shapes[cluster]:
            if g["name"] not in glyph_order:
                raise SystemExit(f"[FAIL] {cluster!r}: unknown glyph {g['name']!r}")
        add_composite(glyf, hmtx, name, shapes[cluster])

    order = font.getGlyphOrder()
    if len(order) != original + len(clusters):
        raise SystemExit(
            f"[FAIL] glyph count {len(order)} != {original}+{len(clusters)}"
        )

    for cluster, hex_cp in entries.items():
        name = f"cluster_{hex_cp}"
        for sub in font["cmap"].tables:
            if sub.isUnicode():
                sub.cmap[int(hex_cp, 16)] = name
    font["OS/2"].usFirstCharIndex = min(font["OS/2"].usFirstCharIndex, 0xE000)
    font["OS/2"].usLastCharIndex = max(
        font["OS/2"].usLastCharIndex, 0xE000 + len(clusters) - 1
    )

    stripped = [tag for tag in STRIP_TABLES if tag in font]
    for tag in stripped:
        del font[tag]
    font["head"].created = HEAD_EPOCH
    font["head"].modified = HEAD_EPOCH

    if out_path is None:
        buf = BytesIO()
        font.save(buf)
        data = buf.getvalue()
    else:
        out_path.parent.mkdir(parents=True, exist_ok=True)
        font.save(out_path)
        data = out_path.read_bytes()

    # self-check: reopen what we saved, PUA complete + glyph count + timestamps
    check = TTFont(BytesIO(data))
    best = check.getBestCmap()
    missing = [
        hex(cp) for cp in (0xE000 + i for i in range(len(clusters))) if cp not in best
    ]
    if missing:
        raise SystemExit(f"[FAIL] cmap missing PUA: {missing[:8]}")
    if len(check.getGlyphOrder()) != original + len(clusters):
        raise SystemExit("[FAIL] reopened glyph count mismatch")
    head = check["head"]
    if head.created != HEAD_EPOCH or head.modified != HEAD_EPOCH:
        raise SystemExit("[FAIL] head timestamp not deterministic")
    count = len(clusters)
    sha = hashlib.sha256(data).hexdigest()
    if verbose:
        print(f"[OK] Stripped: {stripped}")
        if out_path is not None:
            shown = out_path.relative_to(ROOT).as_posix()
            print(f"[OK] Saved {shown} ({len(data):,} bytes) | sha256 {sha}")
        print(
            f"[OK] self-check: {count}/{count} PUA"
            f" | glyphs {original + count} = {original}+{count} | head epoch ok"
        )
    return data, sha


def self_test(style):
    data1, sha1 = build(style, out_path=None, verbose=False)
    data2, sha2 = build(style, out_path=None, verbose=False)
    if sha1 != sha2 or data1 != data2:
        raise SystemExit(
            f"[FAIL] self-test: rebuild not deterministic ({sha1[:12]} != {sha2[:12]})"
        )
    check = TTFont(BytesIO(data1))
    best = check.getBestCmap()
    clusters = load_json(INVENTORY)["clusters"]
    entries = load_json(CLUSTER_MAP)["entries"]
    for cluster in clusters:
        name = f"cluster_{entries[cluster]}"
        glyph = check["glyf"][name]
        if glyph.numberOfContours != -1 or not glyph.components:
            raise SystemExit(f"[FAIL] self-test: {name} is not a composite")
        if best[int(entries[cluster], 16)] != name:
            raise SystemExit(f"[FAIL] self-test: cmap mismatch for {name}")
    print(
        f"[OK] self-test: 2 builds identical | sha256 {sha1[:16]} | {len(clusters)} composites"
    )
    return 0


def build_all():
    if not CLUSTER_SHAPES.exists():
        raise SystemExit(
            "[FAIL] tools/font/cluster_shapes.json not found — run: python -X utf8 tools/font/shape_clusters.py --all"
        )
    shapes = load_json(CLUSTER_SHAPES)
    missing = [w for w in WEIGHTS if w not in shapes]
    if missing:
        raise SystemExit(f"[FAIL] cluster_shapes.json missing weights: {missing}")
    for style in WEIGHTS:
        build(style, out_path=OUT_DIR / f"Sarabun-{style}-thai.ttf")
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--style", default="Regular")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        return self_test(args.style)
    if args.all:
        return build_all()
    out = OUT_DIR / f"Sarabun-{args.style}-thai.ttf"
    build(args.style, out_path=out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
