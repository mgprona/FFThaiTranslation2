"""Render sheets สำหรับตรวจด้วยตา (FONT_PIPELINE §5)

ครอบคลุม: ทุกกฎของ shaper B-62..B-67, คำเสี่ยง QA_GATES §4, คำจริงจาก fixture/non-I2,
ประโยคยาว — output เป็น PNG ใน dump/font_test/ (gitignored) ให้มนุษย์ตรวจ spot

Usage: python -X utf8 tools/render_sheets.py
"""

import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tools" / "font"))

from shaper_ref import adjust, contains_thai  # noqa: E402

FONT_PATH = ROOT / "assets" / "thai_font.ttf"
OUT_DIR = ROOT / "dump" / "font_test"
SIZE = 64
LABEL_SIZE = 20
ROW_GAP = 25
MARGIN = 30

SECTIONS = [
    (
        "rules B-62..B-67",
        [
            "\u0e01\u0e48",  # ก่  (regular + tone low)
            "\u0e01\u0e49",  # ก้
            "\u0e19\u0e49\u0e33",  # น้ำ (tone + sara am, default raised)
            "\u0e19\u0e33\u0e49",  # น้ำ (swapped order)
            "\u0e1b\u0e49\u0e33",  # ป้ำ (ascender + tone + sara am -> F711 path)
            "\u0e1b\u0e48\u0e33",  # ป่ำ
            "\u0e1b\u0e34\u0e48",  # ปิ่ (ascender + upper + tone -> F713)
            "\u0e1b\u0e36\u0e48",  # ปึ่
            "\u0e1b\u0e34",  # ปิ
            "\u0e1b\u0e36",  # ปึ
            "\u0e1b\u0e31",  # ปั
            "\u0e1d\u0e47",  # ฝ็
            "\u0e0e\u0e38",  # ฎุ (descender + lower -> F718)
            "\u0e0f\u0e39",  # ฏู
            "\u0e0e\u0e3a",  # ฎฺ
            "\u0e0d\u0e38",  # ญุ (base substitution -> F70F)
            "\u0e10\u0e38",  # ฐุ (F700)
            "\u0e40\u0e1b\u0e34\u0e48\u0e14",  # เปิด
            "\u0e22\u0e34\u0e49\u0e21",  # ยิ้ม
            "\u0e04\u0e39\u0e48",  # คู่ (lower + tone)
            "\u0e44\u0e14\u0e49",  # ได้
            "\u0e40\u0e01\u0e48\u0e07",  # เก่ง
            "\u0e01\u0e33",  # กำ
        ],
    ),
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


def load_words():
    words = []
    for path in sorted((ROOT / "translations").glob("*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        if path.name.startswith("_"):
            words += [v for v in data.values() if isinstance(v, str)]
        else:
            words += [e.get("th", "") for e in data.values() if isinstance(e, dict)]
    words = [w for w in words if w and contains_thai(w)]
    if len(words) < 5:
        raise SystemExit("[FAIL] fixture/translations ว่าง — ไม่มีคำจริงให้ render")
    return words


def draw_sheet(path, title, rows, label_font, text_font):
    probe = ImageDraw.Draw(Image.new("L", (10, 10)))
    widths = [probe.textlength(adjust(t), font=text_font) for _, t in rows]
    height = MARGIN * 2 + len(rows) * (SIZE + ROW_GAP)
    width = (
        int(max([probe.textlength(lbl, font=label_font) for lbl, _ in rows] + widths))
        + MARGIN * 2
    )
    img = Image.new("RGB", (max(width, 400), height), "white")
    draw = ImageDraw.Draw(img)
    y = MARGIN
    for (label, text), _ in zip(rows, widths):
        draw.text((MARGIN, y), label, font=label_font, fill=(120, 120, 120))
        draw.text(
            (MARGIN, y + LABEL_SIZE + 4), adjust(text), font=text_font, fill="black"
        )
        y += SIZE + ROW_GAP
    img.save(path)
    return path


def main() -> int:
    if not FONT_PATH.exists():
        print(f"[FAIL] font not found: {FONT_PATH}")
        return 2
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    text_font = ImageFont.truetype(str(FONT_PATH), SIZE)
    label_font = ImageFont.load_default()

    sheets = []
    for title, texts in SECTIONS:
        rows = [(f"{title} #{i + 1}", t) for i, t in enumerate(texts)]
        sheets.append(
            draw_sheet(OUT_DIR / "rules.png", title, rows, label_font, text_font)
        )

    rows = [(f"risky QA_GATES #{i + 1}", t) for i, t in enumerate(RISKY_WORDS)]
    rows += [(f"fixture/non-I2 #{i + 1}", t) for i, t in enumerate(load_words())]
    sheets.append(
        draw_sheet(OUT_DIR / "words.png", "words", rows, label_font, text_font)
    )

    rows = [(f"long #{i + 1}", t) for i, t in enumerate(LONG_SENTENCES)]
    sheets.append(draw_sheet(OUT_DIR / "long.png", "long", rows, label_font, text_font))

    for sheet in sheets:
        print(f"[OK] {sheet}")
    print("[OK] visual checkpoint: human review required (FONT_PIPELINE §5)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
