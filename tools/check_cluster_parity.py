"""G2' cluster parity gate — built cluster font vs live HarfBuzz.

For each weight:
  1. geometric: every inventory cluster's PUA composite flattened to
     [(name, x, y)] == uharfbuzz shaping of that cluster (names and integer
     offsets exactly equal; cluster advance == sum of shaped advances)
  2. geometric: every corpus text (translations/*.json + _non_i2.json) and
     EDGE_CASES encoded via cluster_map, flattened TMP-style == uharfbuzz
  3. coverage: no raw Thai base/mark left unencoded; cmap holds every PUA

The built font ships no GSUB/GPOS (TMP renders per codepoint), so text-level
comparison shapes with kern/liga disabled — the runtime feature set. Cluster
geometry is compared with full features (what the composites bake).

Usage:
    python -X utf8 tools/check_cluster_parity.py --weight Regular
    python -X utf8 tools/check_cluster_parity.py --all
    python -X utf8 tools/check_cluster_parity.py --self-test
"""

import argparse
import json
import sys
from pathlib import Path

import uharfbuzz as hb
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parents[1]
FONT_DIR = ROOT / "tools" / "font"
FONTS = ROOT / "assets" / "fonts"
SARABUN = ROOT / "assets" / "sarabun"

INVENTORY = FONT_DIR / "inventory.json"
CLUSTER_MAP = FONT_DIR / "cluster_map.json"

FULL_FEATURES = {"kern": True, "liga": True}
RUNTIME_FEATURES = {"kern": False, "liga": False}

# copied from tools/check_shaper_parity.py (moves to tools/font/edge_cases.py in Task 6)
EDGE_CASES = [
    "",
    "Hello {0}",
    " น้ำ ",
    "น้ำ\nป้ำ",
    "กำ",
    "ก้",
    "ป้ำ",
    "ป่ำ",
    "ปํ่า",
    "ปิ่",
    "ปิ",
    "เก่ง",
    "ญุ",
    "ฐุ",
    "กิ\uf701",
    "ก\uf700",
]

BASES = set(range(0x0E01, 0x0E30)) - {0x0E24, 0x0E26, 0x0E2F}
MARKS = {0x0E31, 0x0E33} | set(range(0x0E34, 0x0E3B)) | set(range(0x0E47, 0x0E4F))

_HB_CACHE = {}


def load_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def esc(text):
    return text.encode("unicode_escape").decode("ascii")


def _hb_font(font_path):
    key = str(font_path)
    if key not in _HB_CACHE:
        blob = hb.Blob.from_file_path(key)
        _HB_CACHE[key] = (hb.Font(hb.Face(blob)), TTFont(key).getGlyphOrder())
    return _HB_CACHE[key]


def hb_shape(font_path, text, features):
    if not text:
        return []
    hbfont, order = _hb_font(font_path)
    buf = hb.Buffer()
    buf.add_str(text)
    buf.guess_segment_properties()
    buf.script = (
        "Thai"  # script inference is per-buffer; corpus often starts with "<b>" etc.
    )
    hb.shape(hbfont, buf, features)
    out, pen = [], 0
    for info, pos in zip(buf.glyph_infos, buf.glyph_positions):
        out.append(
            (order[info.codepoint], pen + pos.x_offset, pos.y_offset, pos.x_advance)
        )
        pen += pos.x_advance
    return out


def hb_reference(font_path, text, features=FULL_FEATURES):
    return [(name, x, y) for name, x, y, _ in hb_shape(font_path, text, features)]


def flatten_composite(font, cp):
    name = font.getBestCmap()[cp]
    glyph = font["glyf"][name]
    if glyph.numberOfContours != -1:
        raise ValueError(f"{name} is not a composite glyph")
    return [(comp.glyphName, comp.x, comp.y) for comp in glyph.components]


def encode(text, entries, max_len):
    out, i = [], 0
    while i < len(text):
        for n in range(min(max_len, len(text) - i), 0, -1):
            key = text[i : i + n]
            if key in entries:
                out.append((True, key))
                i += n
                break
        else:
            out.append((False, text[i]))
            i += 1
    return out


def coverage_issues(text, entries, max_len):
    """Thai base/mark emitted raw = a cluster the map failed to match."""
    return [
        c
        for is_cluster, c in encode(text, entries, max_len)
        if not is_cluster and (ord(c) in BASES or ord(c) in MARKS)
    ]


def built_flat(font, text, entries, max_len):
    """TMP-style layout: each cluster = 1 PUA composite at cumulative pen."""
    best, hmtx = font.getBestCmap(), font["hmtx"]
    out, pen = [], 0
    for is_cluster, value in encode(text, entries, max_len):
        if is_cluster:
            cp = int(entries[value], 16)
            name = best[cp]
            out += [(n, pen + x, y) for n, x, y in flatten_composite(font, cp)]
            pen += hmtx[name][0]
        else:
            name = best.get(ord(value), ".notdef")
            out.append((name, pen, 0))
            pen += hmtx[name][0] if name in hmtx.metrics else 0
    return out


def compare_text(font, src_path, text, entries, max_len):
    ref = hb_reference(src_path, text, RUNTIME_FEATURES)
    got = built_flat(font, text, entries, max_len)
    return [(i, a, b) for i, (a, b) in enumerate(zip(ref, got)) if a != b] + (
        [("length", len(ref), len(got))] if len(ref) != len(got) else []
    )


def corpus_texts():
    texts = []
    for path in sorted((ROOT / "translations").glob("*.json")):
        if path.name.startswith("_") and path.name != "_non_i2.json":
            continue
        data = load_json(path)
        values = (
            data.values()
            if path.name == "_non_i2.json"
            else (v.get("th") for v in data.values() if isinstance(v, dict))
        )
        texts += [t for t in values if isinstance(t, str) and t]
    return texts


def check_weight(weight):
    src = SARABUN / f"Sarabun-{weight}.ttf"
    built_path = FONTS / f"Sarabun-{weight}-thai.ttf"
    for path in (built_path, src):
        if not path.exists():
            print(f"[FAIL] font not found: {path.relative_to(ROOT).as_posix()}")
            return 2

    entries = load_json(CLUSTER_MAP)["entries"]
    clusters = load_json(INVENTORY)["clusters"]
    max_len = load_json(CLUSTER_MAP)["max_len"]
    font = TTFont(built_path)
    failures = []

    missing = [
        hex(cp)
        for cp in (int(cp, 16) for cp in entries.values())
        if cp not in font.getBestCmap()
    ]
    if missing:
        print(
            f"[FAIL] cmap missing {len(missing)} PUA (first {missing[:4]}) [{weight}]"
        )
        return 1

    for cluster in clusters:
        cp = int(entries[cluster], 16)
        shaped = hb_shape(src, cluster, FULL_FEATURES)
        expected = [(n, x, y) for n, x, y, _ in shaped]
        try:
            got = flatten_composite(font, cp)
            advance = font["hmtx"][f"cluster_{entries[cluster]}"][0]
        except (KeyError, ValueError) as exc:
            failures.append(f"cluster {esc(cluster)}: {exc}")
            continue
        if expected != got:
            failures.append(f"cluster {esc(cluster)}: expected {expected} got {got}")
        shaped_advance = sum(adv for *_, adv in shaped)
        if advance != shaped_advance:
            failures.append(
                f"cluster {esc(cluster)}: advance {advance} != {shaped_advance}"
            )

    corpus = corpus_texts()
    compared, warnings = 0, []
    for text, strict in [(t, True) for t in corpus] + [(t, False) for t in EDGE_CASES]:
        bad_chars = coverage_issues(text, entries, max_len)
        if bad_chars:
            raw_bases = [c for c in bad_chars if ord(c) in BASES]
            if strict or raw_bases:
                failures.append(
                    f"coverage {esc(text)}: raw Thai {esc(''.join(bad_chars))}"
                )
            else:
                # inventory.excluded: base+ํ/็+tone has no key by design -> raw fallback
                warnings.append(f"unmapped spelling, fallback to raw Thai: {esc(text)}")
            continue
        diffs = compare_text(font, src, text, entries, max_len)
        if diffs:
            failures.append(f"text {esc(text)}: glyph {diffs[0]}")
        else:
            compared += 1

    for line in warnings:
        print(f"[WARN] {line}")

    total = len(clusters) + compared
    if failures:
        for line in failures[:5]:
            print(f"[FAIL] {line}")
        if len(failures) > 5:
            print(f"[FAIL] ... {len(failures) - 5} more")
        print(
            f"[FAIL] geometric parity: {len(failures)} failures in {total} texts [{weight}]"
        )
        return 1
    print(
        f"[PASS] geometric parity: {total} texts | coverage 100%"
        f" ({len(clusters)} clusters) [{weight}]"
    )
    return 0


def self_test(weight):
    src = SARABUN / f"Sarabun-{weight}.ttf"
    built_path = FONTS / f"Sarabun-{weight}-thai.ttf"
    if not built_path.exists():
        print(f"[FAIL] font not found: {built_path.relative_to(ROOT).as_posix()}")
        return 2
    entries = load_json(CLUSTER_MAP)["entries"]
    max_len = load_json(CLUSTER_MAP)["max_len"]
    font = TTFont(built_path)

    texts = [
        "\u0e19\u0e49\u0e33",
        "\u0e1b\u0e49\u0e33",
        "\u0e1b\u0e34\u0e48",
        "\u0e0d\u0e38",
        "\u0e40\u0e01\u0e48\u0e07",
    ]
    for text in texts:
        if compare_text(font, src, text, entries, max_len):
            print(f"[FAIL] self-test: {esc(text)} should PASS")
            return 1

    key = "\u0e19\u0e49\u0e33"  # น้ำ
    cp = int(entries[key], 16)
    glyph = font["glyf"][font.getBestCmap()[cp]]
    glyph.components[0].x += 1  # in-memory only, never saved
    if not compare_text(font, src, key, entries, max_len):
        print(f"[FAIL] self-test: perturbed composite {esc(key)} was not detected")
        return 1

    print(
        f"[OK] self-test: {len(texts)} texts PASS | perturbed composite FAILS as expected"
    )
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--weight", help="weight/style to check, e.g. Regular")
    ap.add_argument(
        "--all", action="store_true", help="every built font in assets/fonts/"
    )
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()

    if args.self_test:
        return self_test(args.weight or "Regular")
    if args.all:
        weights = sorted(
            p.name[len("Sarabun-") : -len("-thai.ttf")]
            for p in FONTS.glob("Sarabun-*-thai.ttf")
        )
        if not weights:
            print("[FAIL] no built fonts in assets/fonts/")
            return 2
    elif args.weight:
        weights = [args.weight]
    else:
        print("[FAIL] nothing to do: pass --weight, --all or --self-test")
        return 1

    rc = 0
    for weight in weights:
        rc |= check_weight(weight)
        if rc == 2:
            return 2
    return rc


if __name__ == "__main__":
    sys.exit(main())
