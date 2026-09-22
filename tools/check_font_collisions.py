"""G4′ — cluster collision gate (font-cluster design §6).

Per weight, render every inventory cluster and every corpus text the way TMP
does (per codepoint, no shaping) from the built cluster font, and compare the
ink collisions against a HarfBuzz reference rendered per glyph
(`render_reference.py`: uharfbuzz shaping + source outlines).

Policy:
- intra-cluster: the built composite must not add solid ink outside an
  `INTRA_ENVELOPE`-px neighbourhood of the HB rendering of its own components.
  Overlaps HB itself produces (font GPOS nests marks into the base — 18-29
  clusters per weight, e.g. `ปั`) are the font's design and are counted as
  `hb-designed`, never as failures. Bound measured: 0 clusters exceed 3 px.
- cross-cluster: a built overlap is accepted only up to the pixel count the HB
  reference itself produces at the same index pair (occurrence) in the same
  text; over cap = unexpected. Reference masks are inflated by
  `RASTER_ENVELOPE` px before measurement: FreeType rasterizes a composite
  component (fractional offset, 1/65536 px) differently from a standalone
  glyph placed with Pillow's sub-pixel `start` (1/64 px). Measured residual on
  real texts: <=8 px on HB-intended contacts, <=2 px where the reference shows
  none; 2 px is also the bound at which every one of the 3168 composites
  matches HB ink exactly.
- allowlist (`tools/font/collision_allowlist.json`, PUA-27 era) is a fallback
  only when a text's reference cannot be measured ([WARN]).

Usage:
    python -X utf8 tools/check_font_collisions.py --weight Regular
    python -X utf8 tools/check_font_collisions.py --weight all --self-test
"""

import argparse
import json
import sys
import time
from datetime import datetime
from pathlib import Path

from PIL import Image, ImageChops, ImageFilter
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tools" / "font"))

from check_cluster_parity import encode  # noqa: E402
from edge_cases import EDGE_CASES  # noqa: E402
from render_lib import OVERLAP_TOLERANCE, SIZE, ClusterRenderer  # noqa: E402
from render_reference import (  # noqa: E402
    ReferenceFont,
    merge_placed,
    placed_glyphs,
    shape_text,
)

TRANSLATIONS = ROOT / "translations"
FONT_DIR = ROOT / "tools" / "font"
FONTS = ROOT / "assets" / "fonts"
SARABUN = ROOT / "assets" / "sarabun"
INVENTORY = FONT_DIR / "inventory.json"
CLUSTER_MAP = FONT_DIR / "cluster_map.json"
CLUSTER_SHAPES = FONT_DIR / "cluster_shapes.json"
ALLOWLIST = FONT_DIR / "collision_allowlist.json"
MIN_CORPUS = 3000  # 3168 exhaustive clusters alone
RASTER_ENVELOPE = 2  # px, cross-cluster budget bound
INTRA_ENVELOPE = 3  # px, composite-fidelity bound (canvas origin + AA phase)


def load_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def contains_thai(text):
    return any(0x0E00 <= ord(c) <= 0x0E7F for c in text)


def build_corpus(entries, max_len):
    """Encoded unit strings: every inventory cluster + translation/edge texts."""
    clusters = load_json(INVENTORY)["clusters"]
    raw = list(clusters)

    words = list(EDGE_CASES)
    if TRANSLATIONS.exists():
        for path in sorted(TRANSLATIONS.glob("*.json")):
            data = load_json(path)
            if path.name.startswith("_"):
                words += [v for v in data.values() if isinstance(v, str)]
            else:
                words += [e.get("th", "") for e in data.values() if isinstance(e, dict)]

    for text in words:
        for segment in text.split():  # whitespace breaks layout contact
            if len(segment) > 80 or not contains_thai(segment):
                continue
            if any(0xF700 <= ord(c) <= 0xF71A for c in segment):
                continue  # PUA-27 guard case from G2, not real text
            raw.append(segment)

    corpus = []
    for text in raw:
        encoded = "".join(
            chr(int(entries[v], 16)) if is_cluster else v
            for is_cluster, v in encode(text, entries, max_len)
        )
        corpus.append(encoded)
    return list(dict.fromkeys(corpus))


def pair_hits(placed, tol=OVERLAP_TOLERANCE):
    """[(i, j, px)] — ink overlap of unit masks i<j at their integer positions."""
    hits = []
    for i in range(len(placed)):
        xi, yi, mi = placed[i]
        wi, hi = mi.size
        for j in range(i + 1, len(placed)):
            xj, yj, mj = placed[j]
            wj, hj = mj.size
            x0, x1 = max(xi, xj), min(xi + wi, xj + wj)
            y0, y1 = max(yi, yj), min(yi + hi, yj + hj)
            if x1 <= x0 or y1 <= y0:
                continue
            ci = mi.crop((int(x0 - xi), int(y0 - yi), int(x1 - xi), int(y1 - yi)))
            cj = mj.crop((int(x0 - xj), int(y0 - yj), int(x1 - xj), int(y1 - yj)))
            n = (
                ImageChops.multiply(ci, cj)
                .point(lambda a: 255 if a > tol else 0, mode="L")
                .histogram()[255]
            )
            if n:
                hits.append((i, j, n))
    return hits


def classify(hits, ref_hits, rules, text):
    """-> (unexpected, suppressed).

    hits: [(i, j, built_px)] index pairs into `text` (encoded units); ref_hits:
    {(i, j): ref_px} for the same text, or None when its reference could not be
    measured (then the PUA-27 allowlist `rules`, keyed by codepoints, applies as
    fallback).
    """
    unexpected, suppressed = [], 0
    for i, j, built_px in hits:
        if ref_hits is not None:
            cap = ref_hits.get((i, j), 0)
        else:
            a, b = text[i], text[j]
            cap = rules.get((ord(a), ord(b)), rules.get((ord(b), ord(a))))
        if cap is not None and built_px <= cap:
            suppressed += 1
        else:
            unexpected.append((text[i], text[j], built_px, cap))
    return unexpected, suppressed


def load_allowlist(path):
    """Fallback caps {(cp_a, cp_b): max_px}; PUA-27 era keys — see file comment."""
    if not path.exists():
        print(f"[WARN] allowlist not found: {path} — holding it empty")
        return {}
    rules = {}
    for rule in load_json(path).get("rules", []):
        a, b = (int(c, 16) for c in rule["pair"])
        rules[(a, b)] = int(rule["max_px"])
    return rules


def extra_pixels(built, reference, tol=OVERLAP_TOLERANCE, envelope=RASTER_ENVELOPE):
    """Solid pixels of `built` farther than `envelope` px from any reference ink.

    Both args are (x, y, mask) placed at the same origin.
    """
    bx, by, bm = built
    rx, ry, rm = reference
    x0, y0 = min(bx, rx), min(by, ry)
    w = int(max(bx + bm.size[0], rx + rm.size[0]) - x0)
    h = int(max(by + bm.size[1], ry + rm.size[1]) - y0)
    cb = Image.new("L", (w, h), 0)
    cr = Image.new("L", (w, h), 0)
    cb.paste(bm, (int(bx - x0), int(by - y0)))
    cr.paste(rm, (int(rx - x0), int(ry - y0)))
    built_solid = cb.point(lambda a: 255 if a > tol else 0, mode="L")
    ref_solid = cr.point(lambda a: 255 if a > tol else 0, mode="L")
    allowed = ref_solid.filter(ImageFilter.MaxFilter(2 * envelope + 1))
    return ImageChops.subtract(built_solid, allowed).histogram()[255]


class Oracle:
    """HB reference units for one weight (lazily rendered + cached)."""

    def __init__(self, source_path, shapes, entries, envelope=RASTER_ENVELOPE):
        self.ref = ReferenceFont(source_path)
        self.shapes = shapes
        self.inverse = {int(v, 16): k for k, v in entries.items()}
        self.envelope = envelope
        self.scale = self.ref.size / self.ref.upem
        self._components = {}
        self._units = {}
        self._raw = {}

    def components(self, cluster):
        """Per-glyph HB masks (no envelope) — for intra-cluster analysis."""
        if cluster not in self._components:
            glyphs, pen = [], 0.0
            for g in self.shapes[cluster]:
                glyphs.append(
                    (
                        g["name"],
                        (pen + g["dx"]) * self.scale,
                        -g["dy"] * self.scale,
                        g["adv"] * self.scale,
                    )
                )
                pen += g["adv"]
            self._components[cluster] = placed_glyphs(self.ref, glyphs)
        return self._components[cluster]

    def _dilate(self, merged):
        x, y, mask = merged
        return (x, y, mask.filter(ImageFilter.MaxFilter(2 * self.envelope + 1)))

    def unit(self, cluster):
        """(x, y, envelope-inflated mask) for one cluster."""
        if cluster not in self._units:
            self._units[cluster] = self._dilate(merge_placed(self.components(cluster)))
        return self._units[cluster]

    def raw_unit(self, char):
        if char not in self._raw:
            glyphs = shape_text(self.ref, char)
            self._raw[char] = self._dilate(
                merge_placed(placed_glyphs(self.ref, glyphs))
            )
        return self._raw[char]

    def units_for_text(self, encoded):
        """[(x, y, mask)] 1:1 with the encoded text (one composite per PUA)."""
        out, pen = [], 0.0
        for ch in encoded:
            cluster = self.inverse.get(ord(ch))
            if cluster is not None:
                x, y, mask = self.unit(cluster)
                out.append((pen + x, y, mask))
                pen += sum(g["adv"] for g in self.shapes[cluster]) * self.scale
            else:
                x, y, mask = self.raw_unit(ch)
                out.append((pen + x, y, mask))
                pen += sum(g[3] for g in shape_text(self.ref, ch))
        return out


def intra_check(oracle, renderer, clusters, entries):
    """-> (unexpected, hb_designed, ref_overlap_total).

    unexpected: built composite adds solid ink > envelope away from the HB ink.
    hb_designed: clusters where HB's own components overlap (font GPOS).
    """
    unexpected = []
    designed = 0
    designed_px = 0
    for cluster in clusters:
        comps = oracle.components(cluster)
        overlap = sum(n for _, _, n in pair_hits(comps))
        if overlap:
            designed += 1
            designed_px += overlap
        cp = int(entries[cluster], 16)
        placed = renderer.glyphs(chr(cp))
        if len(placed) != 1:
            unexpected.append((cluster, f"expected 1 unit, got {len(placed)}", 0))
            continue
        extra = extra_pixels(placed[0], merge_placed(comps), envelope=INTRA_ENVELOPE)
        if extra:
            unexpected.append((cluster, extra, overlap))
    return unexpected, designed, designed_px


def check_weight(weight, max_report):
    src = SARABUN / f"Sarabun-{weight}.ttf"
    built_path = FONTS / f"Sarabun-{weight}-thai.ttf"
    for path in (built_path, src):
        if not path.exists():
            print(f"[FAIL] font not found: {path.relative_to(ROOT).as_posix()}")
            return 2

    entries = load_json(CLUSTER_MAP)["entries"]
    max_len = load_json(CLUSTER_MAP)["max_len"]
    clusters = load_json(INVENTORY)["clusters"]
    shapes = load_json(CLUSTER_SHAPES)[weight]
    rules = load_allowlist(ALLOWLIST)

    corpus = build_corpus(entries, max_len)
    if len(corpus) < MIN_CORPUS:
        print(
            f"[FAIL] corpus too small ({len(corpus)} < {MIN_CORPUS}) — refusing to pass silently"
        )
        return 2

    font = TTFont(built_path)
    cmap = font.getBestCmap()
    missing = sorted(
        {cp for text in corpus for cp in (ord(c) for c in text) if cp not in cmap}
    )
    if missing:
        print(
            f"[WARN] [{weight}] font missing {len(missing)} codepoints: {[hex(c) for c in missing]}"
        )
        return 1

    renderer = ClusterRenderer(built_path)
    oracle = Oracle(src, shapes, entries)
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    out_dir = ROOT / "dump" / "gates" / f"{stamp}-{weight}-font-collision"
    (out_dir / "fails").mkdir(parents=True, exist_ok=True)

    started = time.time()
    unexpected_texts = []
    suppressed_total = 0
    fallback_texts = 0
    for n, text in enumerate(corpus, 1):
        built_placed = renderer.glyphs(text)
        built_hits = pair_hits(built_placed)
        if not built_hits:
            continue
        try:
            ref_placed = oracle.units_for_text(text)
            if len(ref_placed) != len(text):
                raise ValueError(f"unit count {len(ref_placed)} != {len(text)}")
            ref_hits = {(i, j): px for i, j, px in pair_hits(ref_placed)}
        except Exception as exc:  # reference unmeasurable -> allowlist fallback
            print(
                f"[WARN] [{weight}] reference failed for {' '.join(f'{ord(c):04X}' for c in text)}: {exc}"
            )
            ref_hits = None
            fallback_texts += 1
        unexpected, suppressed = classify(built_hits, ref_hits, rules, text)
        suppressed_total += suppressed
        if unexpected:
            unexpected_texts.append((text, unexpected))
        if n % 2000 == 0:
            print(
                f"[G4'] [{weight}] {n}/{len(corpus)} ({time.time() - started:.0f}s)",
                flush=True,
            )

    intra_unexpected, hb_designed, hb_designed_px = intra_check(
        oracle, renderer, clusters, entries
    )

    lines = [
        f"font: {built_path.relative_to(ROOT).as_posix()}",
        f"corpus: {len(corpus)} encoded texts",
        f"hb-intended hits within cap: {suppressed_total}",
        f"unexpected cross-cluster texts: {len(unexpected_texts)}",
        f"hb-designed intra-cluster overlaps: {hb_designed} clusters / {hb_designed_px} px",
        f"unexpected intra-cluster composites: {len(intra_unexpected)}",
        f"reference-fallback texts: {fallback_texts}",
    ]
    for text, hits in unexpected_texts[:max_report]:
        hexes = " ".join(f"{ord(c):04X}" for c in text)
        detail = "; ".join(
            f"({ord(a):04X},{ord(b):04X}) {n}px > cap {cap}"
            for a, b, n, cap in hits[:3]
        )
        lines.append(f"  cross {detail}  [{hexes}]")
        renderer.save_cluster(text, out_dir / "fails" / f"{hexes.replace(' ', '')}.png")
    for cluster, extra, overlap in intra_unexpected[:max_report]:
        hexes = " ".join(f"{ord(c):04X}" for c in cluster)
        lines.append(f"  intra extra={extra}px hb-overlap={overlap}px  [{hexes}]")
        cp = int(entries[cluster], 16)
        renderer.save_cluster(
            chr(cp), out_dir / "fails" / f"intra-{hexes.replace(' ', '')}.png"
        )
    (out_dir / "report.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")

    if unexpected_texts or intra_unexpected:
        print(
            f"[FAIL] [{weight}] {len(unexpected_texts)} texts cross-cap"
            f" / {len(intra_unexpected)} intra composites (report: {out_dir})"
        )
        for text, hits in unexpected_texts[:5]:
            detail = "; ".join(
                f"({ord(a):04X},{ord(b):04X}) {n}px > cap {cap}"
                for a, b, n, cap in hits[:3]
            )
            print(f"  cross {detail}  [{' '.join(f'{ord(c):04X}' for c in text)}]")
        for cluster, extra, overlap in intra_unexpected[:5]:
            print(
                f"  intra extra={extra}px hb-overlap={overlap}px  [{' '.join(f'{ord(c):04X}' for c in cluster)}]"
            )
        return 1

    print(
        f"[PASS] 0 unexpected collisions in {len(corpus)} clusters "
        f"({suppressed_total} hb-intended hits within cap) [{weight}]"
    )
    print(
        f"[OK] [{weight}] hb-designed intra overlaps: {hb_designed} clusters / {hb_designed_px} px"
        f" | all {len(clusters)} composites match HB ink within {INTRA_ENVELOPE}px"
    )
    return 0


def run_self_test():
    ok = True
    cases = [
        ("hb-intended within cap", "AB", [(0, 1, 10)], {(0, 1): 12}, {}, 0, 1),
        ("over cap", "AB", [(0, 1, 20)], {(0, 1): 12}, {}, 1, 0),
        ("reference measured zero", "AB", [(0, 1, 3)], {}, {}, 1, 0),
        (
            "same pair twice: caps not shared across occurrences",
            "ABAB",
            [(0, 1, 20), (2, 3, 10)],
            {(0, 1): 5, (2, 3): 25},
            {},
            1,
            1,
        ),
        (
            "allowlist fallback when unmeasurable",
            "AB",
            [(0, 1, 20)],
            None,
            {(ord("A"), ord("B")): 32},
            0,
            1,
        ),
    ]
    for name, text, hits, ref_hits, rules, want_bad, want_suppressed in cases:
        unexpected, suppressed = classify(hits, ref_hits, rules, text)
        case_ok = len(unexpected) == want_bad and suppressed == want_suppressed
        print(
            f"[G4'-selftest] {name}: {'PASS' if case_ok else f'FAIL {unexpected} suppressed={suppressed}'}"
        )
        ok &= case_ok

    # real pixels: envelope detection must fire on a 5 px shift, not on 1 px
    base = Image.new("L", (40, 40), 0)
    base.paste(255, (10, 10, 20, 20))
    same = extra_pixels((0, 0, base), (0, 0, base))
    near = base.copy()
    near.paste(255, (11, 10, 21, 20))
    within = extra_pixels((0, 0, near), (0, 0, base))
    far = base.copy()
    far.paste(255, (15, 10, 25, 20))
    beyond = extra_pixels((0, 0, far), (0, 0, base))
    env_ok = same == 0 and within == 0 and beyond > 0
    print(
        f"[G4'-selftest] envelope (same={same}, 1px={within}, 5px={beyond}): "
        f"{'PASS' if env_ok else 'FAIL'}"
    )
    ok &= env_ok
    if not ok:
        return 1
    print("[OK] self-test: 5/5 policy cases + raster envelope detector")
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--weight", help="Regular|Bold|…|all (default all)")
    ap.add_argument("--max-report", type=int, default=20)
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()

    if args.self_test:
        if run_self_test():
            return 1
        if not args.weight:
            return 0  # self-test only
    weight = args.weight or "all"

    weights = (
        sorted(
            p.name[len("Sarabun-") : -len("-thai.ttf")]
            for p in FONTS.glob("Sarabun-*-thai.ttf")
        )
        if weight == "all"
        else [weight]
    )
    if not weights:
        print("[FAIL] no built fonts in assets/fonts/")
        return 2
    rc = 0
    for weight in weights:
        rc |= check_weight(weight, args.max_report)
        if rc == 2:
            return 2
    return rc


if __name__ == "__main__":
    sys.exit(main())
