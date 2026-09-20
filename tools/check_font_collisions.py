"""G4 — Font collision gate (FONT_PIPELINE §4): ต้องได้ 0 collision

Corpus: combinatorics ที่มีความหมาย (ฐาน × รูปแบบ mark) + คำเสี่ยง QA_GATES §4
        + คำจริงจาก translations/ (fixture; Phase 4 จะขยาย) + edge cases ของ G2
วิธีวัด: shaped ผ่าน tools/shaper_ref.py → render ตามแบบ TMP (render_lib) → นับ pixel ที่ ink ทับกัน

Usage:
    python -X utf8 tools/check_font_collisions.py [--font assets/thai_font.ttf] [--max-report 20]
"""

import argparse
import hashlib
import json
import sys
import time
from datetime import datetime
from pathlib import Path

from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tools" / "font"))

from check_shaper_parity import EDGE_CASES  # noqa: E402
from render_lib import SIZE, OVERLAP_TOLERANCE, ClusterRenderer  # noqa: E402
from shaper_ref import adjust, contains_thai  # noqa: E402

TRANSLATIONS = ROOT / "translations"
MIN_CORPUS = 500

BASES = [
    chr(cp) for cp in range(0x0E01, 0x0E30) if cp not in (0x0E24, 0x0E26, 0x0E2F)
]  # พยัญชนะที่รับ mark (ตัด ฤ ฦ = สระในตัว, ฯ = ตัวย่อ)
EXTRAS = ["\u0e0d", "\u0e0e", "\u0e0f", "\u0e10"]  # ญ ฎ ฏ ฐ (ฐานพิเศษรูปเฉพาะ)
UPPERS = [
    "\u0e31",
    "\u0e34",
    "\u0e35",
    "\u0e36",
    "\u0e37",
    "\u0e47",
    "\u0e4d",
]  # ั ิ ี ึ ื ็ ํ
STACKABLE_UPPERS = ["\u0e31", "\u0e34", "\u0e35", "\u0e36", "\u0e37"]  # สระบน+วรรณยุกต์ได้
TONES = ["\u0e48", "\u0e49", "\u0e4a", "\u0e4b", "\u0e4c"]  # ่ ้ ๊ ๋ ์
LOWERS = ["\u0e38", "\u0e39", "\u0e3a"]  # ุ ู ฺ
TONE_LOWERS = ["\u0e38", "\u0e39"]  # ุ ู ที่วรรณยุกต์ตามได้ (คู่)
SARA_AM = "\u0e33"  # ำ
NIKHAHIT = "\u0e4d"  # ํ
RISKY_WORDS = [
    "\u0e19\u0e49\u0e33",  # น้ำ (ปกต ิ: tone ก่อน ำ)
    "\u0e19\u0e33\u0e49",  # น้ำ (สลับลำดับ: ำ ก่อน tone)
    "\u0e1b\u0e49\u0e33",  # ป้ำ
    "\u0e1b\u0e48\u0e33",  # ป่ำ
    "\u0e0d\u0e38",  # ญุ
    "\u0e10\u0e38",  # ฐุ
    "\u0e40\u0e1b\u0e34\u0e48\u0e14",  # เปิด
    "\u0e44\u0e14\u0e49",  # ได้
    "\u0e40\u0e01\u0e48\u0e07",  # เก่ง
    "\u0e1b\u0e34\u0e48",  # ปิ่
    "\u0e1b\u0e34",  # ปิ
    "\u0e01\u0e33",  # กำ
    "\u0e01\u0e49",  # ก้
    "\u0e0e\u0e38",  # ฎุ
    "\u0e0f\u0e39",  # ฏู
    "\u0e10\u0e39",  # ฐู
    "\u0e0d\u0e39",  # ญู
    "\u0e14\u0e38",  # ดุ
]


def build_corpus():
    cases = []
    for base in BASES + EXTRAS:
        cases.append(base)
        cases += [base + m for m in UPPERS]
        cases += [base + m for m in TONES]
        cases += [base + u + t for u in STACKABLE_UPPERS for t in TONES]
        cases += [base + m for m in LOWERS]
        cases += [base + l + t for l in TONE_LOWERS for t in TONES]
        for tone in TONES:
            cases.append(base + tone + SARA_AM)
            cases.append(base + tone + NIKHAHIT)
    cases += RISKY_WORDS

    words = list(EDGE_CASES)
    if TRANSLATIONS.exists():
        for path in sorted(TRANSLATIONS.glob("*.json")):
            data = json.loads(path.read_text(encoding="utf-8"))
            if path.name.startswith("_"):
                words += [v for v in data.values() if isinstance(v, str)]
            else:
                words += [e.get("th", "") for e in data.values() if isinstance(e, dict)]

    corpus = []
    for text in cases + words:
        if not text:
            continue
        for segment in text.split():  # ตัด newline/ช่องว่าง (ไม่ใช่ cluster เดียวกัน)
            if len(segment) > 80 or not contains_thai(segment):
                continue
            if any(0xF700 <= ord(c) <= 0xF71A for c in segment):
                continue  # PUA อยู่แล้ว = edge case ของ G2 ไม่ใช่ข้อความจริง
            corpus.append(adjust(segment))
    corpus = list(dict.fromkeys(corpus))
    return corpus


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--font", default=str(ROOT / "assets" / "thai_font.ttf"))
    ap.add_argument("--max-report", type=int, default=20, help="จำนวน PNG ของเคส fail")
    args = ap.parse_args()

    font_path = Path(args.font)
    if not font_path.exists():
        print(f"[FAIL] font not found: {font_path}")
        return 2

    corpus = build_corpus()
    print(
        f"[OK] corpus {len(corpus)} clusters | font {font_path.name} | size={SIZE} tol={OVERLAP_TOLERANCE}"
    )
    if len(corpus) < MIN_CORPUS:
        print(
            f"[FAIL] corpus too small ({len(corpus)} < {MIN_CORPUS}) — translations/ ว่าง? ห้ามรันเงียบ"
        )
        return 2

    cmap = TTFont(font_path).getBestCmap()
    missing = sorted({ch for text in corpus for ch in text if ord(ch) not in cmap})
    if missing:
        print(
            f"[WARN] font missing {len(missing)} codepoints: {[hex(ord(c)) for c in missing]}"
        )

    key_src = hashlib.sha256(font_path.read_bytes())
    for text in corpus:
        key_src.update(text.encode("utf-8"))
        key_src.update(b"\x00")
    cache_key = key_src.hexdigest()
    cache_path = ROOT / "dump" / "gates" / "g4_cache.json"
    if cache_path.exists():
        try:
            cache = json.loads(cache_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            cache = {}
        if cache.get("key") == cache_key and cache.get("fails") == []:
            print(
                f"[PASS] 0 collisions in {len(corpus)} clusters (cached {cache.get('when', '')})"
            )
            return 0

    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    out_dir = ROOT / "dump" / "gates" / f"{stamp}-font-collision"
    (out_dir / "fails").mkdir(parents=True, exist_ok=True)

    renderer = ClusterRenderer(font_path)
    fails = []
    started = time.time()
    for i, text in enumerate(corpus, 1):
        overlap = renderer.overlap_pixels(text)
        if overlap > 0:
            fails.append((text, overlap))
        if i % 250 == 0:
            print(f"[G4] {i}/{len(corpus)} ({time.time() - started:.0f}s)", flush=True)

    lines = [
        f"font: {font_path}",
        f"corpus: {len(corpus)} clusters",
        f"failures: {len(fails)}",
    ]
    for text, overlap in fails[: args.max_report]:
        hexes = " ".join(f"{ord(c):04X}" for c in text)
        lines.append(f"  overlap={overlap:5d}px  [{hexes}]")
        renderer.save_cluster(text, out_dir / "fails" / f"{hexes.replace(' ', '')}.png")
    (out_dir / "report.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")

    if fails:
        print(
            f"[FAIL] {len(fails)}/{len(corpus)} clusters collided (report: {out_dir})"
        )
        for text, overlap in fails[:5]:
            print(f"  overlap={overlap}px  {' '.join(f'{ord(c):04X}' for c in text)}")
        return 1

    cache_path.parent.mkdir(parents=True, exist_ok=True)
    cache_path.write_text(
        json.dumps(
            {"key": cache_key, "corpus": len(corpus), "when": stamp, "fails": []}
        ),
        encoding="utf-8",
    )
    print(f"[PASS] 0 collisions in {len(corpus)} clusters (report: {out_dir})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
