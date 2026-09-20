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
        """คืนค่า pixel ที่ ink ของ glyph ชนกันเกิน 2 ตัวขึ้นไป (0 = ไม่ชน)

        เทียบเฉพาะคู่ที่ bounding box ทับกัน แล้ว crop เฉพาะช่วงที่ทับ — ผลเท่ากับ
        การเทียบ canvas เต็มทุก pixel (นอกช่วงทับ มี mask ใด mask หนึ่งเป็น 0 เสมอ)
        แต่เร็วกว่ามากกับข้อความยาว (incident 2026-09-20: corpus เต็มรันไม่จบ)
        """
        placed = self.glyphs(text)
        if len(placed) < 2:
            return 0
        total = 0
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
                ci = mi.crop((x0 - xi, y0 - yi, x1 - xi, y1 - yi))
                cj = mj.crop((x0 - xj, y0 - yj, x1 - xj, y1 - yj))
                prod = ImageChops.multiply(ci, cj)
                total += prod.point(
                    lambda a: 255 if a > OVERLAP_TOLERANCE else 0, mode="L"
                ).histogram()[255]
        return total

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
