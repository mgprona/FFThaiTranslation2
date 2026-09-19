"""Pixel render helper — จำลองวิธีวาดของ TMP 2022.3 (ต่อ glyph ตาม advance, ไม่มี shaping)

บทเรียนที่ต้องคงไว้ (FONT_PIPELINE §4):
- PAD=200: PUA ที่ shift ซ้ายจัด (F700 = -460) ขอบซ้ายติดลบได้ — padding กัน clip
- mark วางที่ dx = base advance (Sarabun marks ทุกตัว advance = 0 → เท่ากับ cumulative pen ของ TMP)
- SIZE=48 / OVERLAP_TOLERANCE=4 เป็น hypothesis — เปลี่ยนได้เฉพาะมีหลักฐาน pixel (ระบุใน commit)
"""

from PIL import Image, ImageChops, ImageFont

PAD = 200
SIZE = 48
OVERLAP_TOLERANCE = 4  # alpha (0..255) ของ multiply mask — ต่ำกว่านี้ถือเป็น antialias


class ClusterRenderer:
    def __init__(self, font_path, size=SIZE, pad=PAD):
        self.font = ImageFont.truetype(str(font_path), size)
        self.pad = pad
        self._cache = {}

    def _glyph(self, ch):
        if ch not in self._cache:
            mask, (ox, oy) = self.font.getmask2(ch, mode="L")
            if mask.size == (0, 0):
                image = Image.new("L", (1, 1), 0)
            else:
                image = Image.frombytes("L", mask.size, bytes(mask))
            self._cache[ch] = (image, ox, oy)
        return self._cache[ch]

    def glyphs(self, text):
        """[(x, y, mask)] — x = pen สะสม (TMP), y = 0 ที่ ascender line"""
        pen = 0
        placed = []
        for ch in text:
            mask, ox, oy = self._glyph(ch)
            placed.append((pen + ox, oy, mask))
            pen += self.font.getlength(ch)
        return placed

    def _canvases(self, placed):
        min_x = min(x for x, _, m in placed)
        min_y = min(y for _, y, m in placed)
        max_x = max(x + m.size[0] for x, _, m in placed)
        max_y = max(y + m.size[1] for _, y, m in placed)
        w = int(max_x - min_x) + 2 * self.pad
        h = int(max_y - min_y) + 2 * self.pad
        out = []
        for x, y, mask in placed:
            canvas = Image.new("L", (w, h), 0)
            canvas.paste(mask, (int(x - min_x) + self.pad, int(y - min_y) + self.pad))
            out.append(canvas)
        return out

    def overlap_pixels(self, text):
        """จำนวน pixel ที่ ink ของ glyph ตั้งแต่ 2 ตัวทับกัน (0 = ผ่าน)"""
        placed = self.glyphs(text)
        if len(placed) < 2:
            return 0
        canvases = self._canvases(placed)
        collide = Image.new("L", canvases[0].size, 0)
        for i in range(len(canvases)):
            for j in range(i + 1, len(canvases)):
                prod = ImageChops.multiply(canvases[i], canvases[j])
                hit = prod.point(
                    lambda a: 255 if a > OVERLAP_TOLERANCE else 0, mode="L"
                )
                collide = ImageChops.lighter(collide, hit)
        return collide.histogram()[255]

    def save_cluster(self, text, path):
        """ภาพขาว-ดำของ cluster (สำหรับรายงานเคส fail / sheet ตรวจตา)"""
        placed = self.glyphs(text)
        if not placed:
            return
        canvases = self._canvases(placed)
        merged = Image.new("L", canvases[0].size, 0)
        for canvas in canvases:
            merged = ImageChops.lighter(merged, canvas)
        rgb = Image.merge("RGB", (merged, merged, merged)).point(
            lambda a: 255 - a  # ink ดำบนพื้นขาว
        )
        rgb.save(path)
