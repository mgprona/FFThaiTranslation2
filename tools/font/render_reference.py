"""Render HarfBuzz-shaped text with PIL — no new dependencies.

PIL/FreeType can only reach glyphs through the cmap, and shaping output glyphs
(ligatures, `.narrow`/`.small` variants) have no Unicode codepoint. So we build
a temporary in-memory copy of the source font whose Unicode cmap maps every
glyph in the glyph order to PUA `F000 + gid`, shape the text with uharfbuzz
(the real font's features), and render each output glyph at its HB position
with `font.getmask2`.

This is the reference the cluster font is judged against (G4′): the built font
bakes composites; the reference renders the same outlines glyph-by-glyph at
the positions HarfBuzz itself produced.

Usage:
    python -X utf8 tools/font/render_reference.py --font assets/sarabun/Sarabun-Regular.ttf --text 0E190E490E33
    python -X utf8 tools/font/render_reference.py --self-test
"""

import argparse
import math
import sys
from io import BytesIO
from pathlib import Path

import uharfbuzz as hb
from fontTools.ttLib import TTFont
from PIL import Image, ImageChops, ImageFont

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))

from render_lib import PAD, SIZE  # noqa: E402

SARABUN = ROOT / "assets" / "sarabun"
PUA_BASE = 0xF000
DEFAULT_FEATURES = {"kern": True, "liga": True}

_SHAPE_CACHE = {}
_HB_FONTS = {}


class ReferenceFont:
    """Source font + patched cmap: every glyph name reachable as PUA F000+gid."""

    def __init__(self, path, size=SIZE):
        self.path = Path(path)
        self.size = size
        src = TTFont(str(self.path), recalcTimestamp=False)
        self.order = src.getGlyphOrder()
        self.upem = src["head"].unitsPerEm
        self._gid = {name: i for i, name in enumerate(self.order)}
        patched = {PUA_BASE + i: name for i, name in enumerate(self.order)}
        for sub in src["cmap"].tables:
            if sub.isUnicode():
                # extend, never replace: a PUA-only cmap changes FreeType's
                # rasterization of the same gid (measured: 1193 px @1000px)
                merged = dict(sub.cmap)
                merged.update(patched)
                sub.cmap = merged
        src["OS/2"].usFirstCharIndex = PUA_BASE
        src["OS/2"].usLastCharIndex = PUA_BASE + len(self.order) - 1
        buf = BytesIO()
        src.save(buf)
        self.data = buf.getvalue()
        self.pil = ImageFont.truetype(BytesIO(self.data), size)
        self._masks = {}

    def mask(self, name, fx=0.0, fy=0.0):
        """Glyph bitmap at integer origin + fractional `start` (subpixel).

        The fractional part is what lets the reference match the composite's
        FreeType rasterization (component offsets are fractional pixels).
        """
        key = (name, round(fx, 4), round(fy, 4))
        if key not in self._masks:
            raw, (ox, oy) = self.pil.getmask2(
                chr(PUA_BASE + self._gid[name]), mode="L", start=(fx, fy)
            )
            if raw.size == (0, 0):
                image = Image.new("L", (1, 1), 0)
            else:
                image = Image.frombytes("L", raw.size, bytes(raw))
            self._masks[key] = (image, ox, oy)
        return self._masks[key]


def shape_text(ref, text, features=None):
    """[(name, x, y, adv)] — uharfbuzz output at cumulative pen."""
    if not text:
        return []
    feats = dict(features or DEFAULT_FEATURES)
    key = (str(ref.path), text, tuple(sorted(feats.items())))
    if key not in _SHAPE_CACHE:
        font_key = str(ref.path)
        hb_font = _HB_FONTS.get(font_key)
        if hb_font is None:
            hb_font = hb.Font(hb.Face(hb.Blob.from_file_path(font_key)))
            _HB_FONTS[font_key] = hb_font
        buf = hb.Buffer()
        buf.add_str(text)
        buf.guess_segment_properties()
        hb.shape(hb_font, buf, feats)
        scale = ref.size / ref.upem  # HB positions are font units; PIL is pixels
        out, pen = [], 0.0
        for info, pos in zip(buf.glyph_infos, buf.glyph_positions):
            out.append(
                (
                    ref.order[info.codepoint],
                    (pen + pos.x_offset) * scale,
                    -pos.y_offset * scale,  # font Y is up, PIL Y is down
                    pos.x_advance * scale,
                )
            )
            pen += pos.x_advance
        _SHAPE_CACHE[key] = out
    return _SHAPE_CACHE[key]


def placed_glyphs(ref, glyphs):
    """[(x, y, mask)] — glyph masks at their HB positions (y=0 ascender line).

    Sub-pixel positions are split into integer paste offset + fractional
    `start` so FreeType rasterizes at the true fractional origin, exactly like
    the composite glyph in the built font does.
    """
    placed = []
    for name, x, y, _adv in glyphs:
        ix, iy = math.floor(x), math.floor(y)
        mask, ox, oy = ref.mask(name, x - ix, y - iy)
        placed.append((ix + ox, iy + oy, mask))
    return placed


def merge_placed(placed):
    """Union of masks -> (x, y, mask); [] -> None. Overlap = lighter, not paste."""
    if not placed:
        return None
    x0 = min(x for x, _, _ in placed)
    y0 = min(y for _, y, _ in placed)
    x1 = max(x + m.size[0] for x, _, m in placed)
    y1 = max(y + m.size[1] for _, y, m in placed)
    canvas = Image.new("L", (math.ceil(x1 - x0), math.ceil(y1 - y0)), 0)
    for x, y, mask in placed:
        bx, by = int(x - x0), int(y - y0)
        box = (bx, by, bx + mask.size[0], by + mask.size[1])
        canvas.paste(ImageChops.lighter(canvas.crop(box), mask), box)
    return x0, y0, canvas


def save_png(placed, path, pad=PAD):
    merged = merge_placed(placed)
    if merged is None:
        return
    x0, y0, mask = merged
    canvas = Image.new("L", (mask.size[0] + 2 * pad, mask.size[1] + 2 * pad), 0)
    canvas.paste(mask, (int(-x0) + pad, int(-y0) + pad))
    rgb = Image.merge("RGB", (canvas, canvas, canvas)).point(lambda a: 255 - a)
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    rgb.save(path)


def parse_hex(hex_text):
    """'0E190E490E33', '0E19 0E49 0E33' or '0E19,0E49,0E33' -> codepoints."""
    tokens = []
    for tok in hex_text.replace(",", " ").split():
        if len(tok) > 6 and len(tok) % 4 == 0:
            tokens += [tok[i : i + 4] for i in range(0, len(tok), 4)]
        else:
            tokens.append(tok)
    return "".join(chr(int(tok, 16)) for tok in tokens)


def render_hex(font_path, hex_text, size=SIZE):
    text = parse_hex(hex_text)
    ref = ReferenceFont(font_path, size)
    glyphs = shape_text(ref, text)
    return ref, text, glyphs, placed_glyphs(ref, glyphs)


def self_test(font_path=None):
    path = Path(font_path) if font_path else SARABUN / "Sarabun-Regular.ttf"
    ref = ReferenceFont(path)
    text = "\u0e19\u0e49\u0e33"  # น้ำ
    glyphs = shape_text(ref, text)
    if len(glyphs) < 2:
        print(f"[FAIL] self-test: expected multi-glyph shaping, got {glyphs}")
        return 1
    full = merge_placed(placed_glyphs(ref, glyphs))
    base = merge_placed(placed_glyphs(ref, [glyphs[0]]))
    if full is None or base is None:
        print("[FAIL] self-test: empty ink")
        return 1
    bbox, base_bbox = full[2].getbbox(), base[2].getbbox()
    if not bbox or not base_bbox:
        print("[FAIL] self-test: empty ink")
        return 1
    height, base_height = bbox[3] - bbox[1], base_bbox[3] - base_bbox[1]
    above = full[1] + bbox[1] < base[1] + base_bbox[1]
    if height <= base_height or not above:
        print(
            f"[FAIL] self-test: mark not above base "
            f"(height {height} vs base {base_height}, above={above}, glyphs={glyphs})"
        )
        return 1
    print(
        f"[OK] self-test: {glyphs[0][0]}+{len(glyphs) - 1} glyph, ink {bbox[2] - bbox[0]}x{height} "
        f"> base {base_bbox[2] - base_bbox[0]}x{base_height}, mark above base"
    )
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--font", help="source Sarabun .ttf (reference font)")
    ap.add_argument(
        "--text", help="hex codepoints, e.g. 0E190E490E33 or '0E19 0E49 0E33'"
    )
    ap.add_argument(
        "--out", help="output PNG (default dump/reference/<font>-<hex>.png)"
    )
    ap.add_argument("--size", type=int, default=SIZE)
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()

    if args.self_test:
        return self_test(args.font)
    if not args.font or not args.text:
        ap.error("--font and --text are required (or pass --self-test)")

    ref, text, glyphs, placed = render_hex(args.font, args.text, args.size)
    out = (
        Path(args.out)
        if args.out
        else (
            ROOT
            / "dump"
            / "reference"
            / f"{ref.path.stem}-{args.text.replace(' ', '')}.png"
        )
    )
    if not out.is_absolute():
        out = ROOT / out
    merged = merge_placed(placed)
    if merged is None:
        print(f"[FAIL] no ink for {args.text!r}")
        return 1
    save_png(placed, out)
    x0, y0, mask = merged
    bbox = mask.getbbox()
    print(f"glyphs: {[g[0] for g in glyphs]}")
    if bbox is not None:
        print(
            f"ink bbox: x={x0 + bbox[0]}..{x0 + bbox[2]} y={y0 + bbox[1]}..{y0 + bbox[3]}"
        )
    try:
        shown = out.relative_to(ROOT).as_posix()
    except ValueError:
        shown = str(out)
    print(f"[OK] Saved {shown}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
