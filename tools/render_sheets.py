"""Render sheets สำหรับตรวจด้วยตา (FONT_PIPELINE §6)

- encode ข้อความไทยด้วย `tools/font/cluster_map.json` (longest-match เหมือน runtime)
- render จาก `assets/fonts/Sarabun-{weight}-thai.ttf` ต่อน้ำหนัก
- output: `dump/font_test/{rules,words,long}_{weight}.png` (gitignored) ให้มนุษย์ตรวจ spot
  — ชุด "rules" = cluster ที่เคยเป็นเคสเสี่ยงของ shaper เดิม, "words" = ตัวอย่างคำจริง
  จากคำแปล (สุ่มแบบ deterministic), "long" = ประโยคยาว

Usage:
    python -X utf8 tools/render_sheets.py --weights Regular,Bold
    python -X utf8 tools/render_sheets.py --weights all

Exit: 0 = ผ่าน, 2 = ใช้ผิด/ไม่มีฟอนต์
"""

import argparse
import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tools" / "font"))

from check_cluster_parity import encode  # noqa: E402

FONTS = ROOT / "assets" / "fonts"
CLUSTER_MAP = ROOT / "tools" / "font" / "cluster_map.json"
OUT_DIR = ROOT / "dump" / "font_test"
SIZE = 64
LABEL_SIZE = 20
ROW_GAP = 25
MARGIN = 30
MAX_WORDS = 150
MAX_WORD_LEN = 80

# เคสเสี่ยงเดิมของ shaper PUA-27 + คำที่พิสูจน์ว่า cluster ถูก — ยังต้องตรวจตาทุกครั้ง
CLUSTER_CASES = [
    "\u0e01\u0e48",  # ก + วรรณยุกต์เอก
    "\u0e01\u0e49",  # ก + โท
    "\u0e19\u0e49\u0e33",  # น้ำ (วรรณยุกต์ก่อน ำ)
    "\u0e19\u0e33\u0e49",  # น้ำ (ำ ก่อนวรรณยุกต์ — คนละ PUA)
    "\u0e1b\u0e49\u0e33",  # ป้ำ (ฐาน ascender)
    "\u0e1b\u0e48\u0e33",  # ป่ำ
    "\u0e1b\u0e34\u0e48",  # ปิ่ (สระบน + วรรณยุกต์)
    "\u0e1b\u0e36\u0e48",  # ปึ่
    "\u0e1b\u0e34",  # ปิ
    "\u0e1b\u0e36",  # ปึ
    "\u0e1b\u0e31",  # ปั (HB เองซ้อน mark เข้าฐาน)
    "\u0e1d\u0e47",  # ฝ + ไต่คู้
    "\u0e0e\u0e38",  # ฎุ (ฐานมีหางล่าง)
    "\u0e0f\u0e39",  # ฏู
    "\u0e0e\u0e3a",  # ฎฺ
    "\u0e0d\u0e38",  # ญุ (base .less)
    "\u0e10\u0e38",  # ฐุ
    "\u0e40\u0e1b\u0e34\u0e48\u0e14",  # เปิด
    "\u0e22\u0e34\u0e49\u0e21",  # ยิ้ม
    "\u0e04\u0e39\u0e48",  # คู่
    "\u0e44\u0e14\u0e49",  # ได้
    "\u0e40\u0e01\u0e48\u0e07",  # เก่ง
    "\u0e01\u0e33",  # กำ
    "\u0e19\u0e33",  # น้ำ (สระอำ เดี่ยว)
    "\u0e01\u0e4d\u0e48",  # ก + นิคหิต + เอก (นิคหิตก่อน)
    "\u0e01\u0e48\u0e4d",  # ก + เอก + นิคหิต
]

RISKY_WORDS = [
    "\u0e19\u0e49\u0e33",
    "\u0e1b\u0e49\u0e33",
    "\u0e1b\u0e48\u0e33",
    "\u0e0d\u0e38",
    "\u0e10\u0e38",
    "\u0e40\u0e1b\u0e34\u0e48\u0e14",
]

LONG_SENTENCES = [
    "\u0e01\u0e32\u0e23\u0e15\u0e31\u0e49\u0e07\u0e16\u0e34\u0e48\u0e19\u0e10\u0e32\u0e19\u0e43\u0e2b\u0e21\u0e48\u0e17\u0e33\u0e43\u0e2b\u0e49\u0e40\u0e01\u0e34\u0e14\u0e04\u0e27\u0e32\u0e21\u0e2a\u0e38\u0e02\u0e41\u0e25\u0e30\u0e04\u0e27\u0e32\u0e21\u0e21\u0e31\u0e48\u0e19\u0e04\u0e07",
    "\u0e19\u0e49\u0e33\u0e41\u0e25\u0e30\u0e2d\u0e32\u0e2b\u0e32\u0e23\u0e40\u0e1b\u0e47\u0e19\u0e2a\u0e34\u0e48\u0e07\u0e08\u0e33\u0e40\u0e1b\u0e47\u0e19\u0e2a\u0e33\u0e2b\u0e23\u0e31\u0e1a\u0e0a\u0e32\u0e27\u0e40\u0e21\u0e37\u0e2d\u0e07",
    "\u0e1d\u0e39\u0e07\u0e04\u0e19\u0e2d\u0e22\u0e39\u0e48\u0e23\u0e2d\u0e14\u0e1b\u0e23\u0e30\u0e15\u0e39\u0e40\u0e21\u0e37\u0e2d\u0e07\u0e2d\u0e22\u0e48\u0e32\u0e07\u0e2a\u0e07\u0e1a",
]


def has_thai(text):
    return any(0x0E00 <= ord(c) <= 0x0E7F for c in text)


def load_map():
    data = json.loads(CLUSTER_MAP.read_text(encoding="utf-8"))
    return data["entries"], data["max_len"]


def encode_text(text, entries, max_len):
    return "".join(
        chr(int(entries[value], 16)) if is_cluster else value
        for is_cluster, value in encode(text, entries, max_len)
    )


def load_words():
    words = []
    for path in sorted((ROOT / "translations").glob("*.json")):
        if path.name.startswith("_"):
            if path.name == "_non_i2.json":
                data = json.loads(path.read_text(encoding="utf-8"))
                words += [v for v in data.values() if isinstance(v, str)]
            continue
        data = json.loads(path.read_text(encoding="utf-8"))
        words += [e.get("th", "") for e in data.values() if isinstance(e, dict)]
    words = [
        cleaned
        for cleaned in (" ".join(w.split()) for w in words)
        if cleaned and has_thai(cleaned) and len(cleaned) <= MAX_WORD_LEN
    ]
    if len(words) < 5:
        raise SystemExit("[FAIL] fixture/translations ว่าง — ไม่มีคำจริงให้ render")
    step = max(1, len(words) // MAX_WORDS)
    return words[::step][:MAX_WORDS], len(words)


def label_for(prefix, index, raw):
    codepoints = " ".join(f"U+{ord(c):04X}" for c in raw[:8])
    suffix = " …" if len(raw) > 8 else ""
    return f"{prefix} #{index + 1} {codepoints}{suffix}"


def draw_sheet(path, rows, label_font, text_font):
    probe = ImageDraw.Draw(Image.new("L", (10, 10)))
    widths = [probe.textlength(encoded, font=text_font) for _, _, encoded in rows]
    height = MARGIN * 2 + len(rows) * (SIZE + ROW_GAP)
    width = (
        int(
            max(
                [probe.textlength(label, font=label_font) for label, _, _ in rows]
                + widths
            )
        )
        + MARGIN * 2
    )
    img = Image.new("RGB", (max(width, 400), height), "white")
    draw = ImageDraw.Draw(img)
    y = MARGIN
    for label, _, encoded in rows:
        draw.text((MARGIN, y), label, font=label_font, fill=(120, 120, 120))
        draw.text((MARGIN, y + LABEL_SIZE + 4), encoded, font=text_font, fill="black")
        y += SIZE + ROW_GAP
    img.save(path)
    return path


def render_weight(weight, entries, max_len):
    font_path = FONTS / f"Sarabun-{weight}-thai.ttf"
    if not font_path.exists():
        print(f"[FAIL] font not found: {font_path}")
        return None
    text_font = ImageFont.truetype(str(font_path), SIZE)
    label_font = ImageFont.load_default()

    rules = [
        (label_for("rules", i, raw), raw, encode_text(raw, entries, max_len))
        for i, raw in enumerate(CLUSTER_CASES)
    ]
    words, total = load_words()
    word_rows = [
        (label_for("words", i, raw), raw, encode_text(raw, entries, max_len))
        for i, raw in enumerate(RISKY_WORDS + words)
    ]
    long_rows = [
        (label_for("long", i, raw), raw, encode_text(raw, entries, max_len))
        for i, raw in enumerate(LONG_SENTENCES)
    ]

    sheets = [
        draw_sheet(OUT_DIR / f"rules_{weight}.png", rules, label_font, text_font),
        draw_sheet(OUT_DIR / f"words_{weight}.png", word_rows, label_font, text_font),
        draw_sheet(OUT_DIR / f"long_{weight}.png", long_rows, label_font, text_font),
    ]
    print(f"[OK] {weight}: sampled {len(words)}/{total} words")
    for sheet in sheets:
        print(f"[OK] {sheet.relative_to(ROOT).as_posix()}")
    return sheets


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument(
        "--weights",
        default="Regular,Bold",
        help="comma list of Sarabun styles, or 'all' (default: Regular,Bold)",
    )
    args = ap.parse_args()

    weights = [w.strip() for w in args.weights.split(",") if w.strip()]
    if weights == ["all"]:
        weights = sorted(
            p.name[len("Sarabun-") : -len("-thai.ttf")]
            for p in FONTS.glob("Sarabun-*-thai.ttf")
        )
    if not weights:
        print("[FAIL] no weights given")
        return 2

    entries, max_len = load_map()
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for weight in weights:
        if render_weight(weight, entries, max_len) is None:
            return 2
    print("[OK] visual checkpoint: human review required (FONT_PIPELINE §6)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
