"""สร้าง workshop/preview.png (512x512) — deterministic, ห้ามใช้ asset/โลโก้เกม

Usage: python -X utf8 tools/make_preview.py
"""

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "workshop" / "preview.png"
FONT = ROOT / "assets" / "Sarabun-Regular.ttf"
SIZE = 512


def main():
    grad = Image.linear_gradient("L").resize((SIZE, SIZE))
    img = ImageOps.colorize(grad, black=(18, 42, 30), white=(38, 76, 52))
    draw = ImageDraw.Draw(img)
    th = ImageFont.truetype(str(FONT), 118)
    en = ImageFont.truetype(str(FONT), 34)
    small = ImageFont.truetype(str(FONT), 26)
    draw.text((SIZE / 2, 176), "แปลไทย", font=th, fill=(255, 255, 255), anchor="mm")
    draw.text(
        (SIZE / 2, 296),
        "FF Thai Translation 2",
        font=en,
        fill=(255, 214, 120),
        anchor="mm",
    )
    draw.text(
        (SIZE / 2, 344),
        "Farthest Frontier",
        font=small,
        fill=(200, 214, 200),
        anchor="mm",
    )
    img.save(OUT)
    assert Image.open(OUT).size == (SIZE, SIZE), "preview must be 512x512"
    print(f"[preview] wrote {OUT} {img.size}")


if __name__ == "__main__":
    main()
