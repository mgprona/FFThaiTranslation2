"""แงะ EN จาก resources.assets (Unity TermData) — source of truth ของ universe แปล (v2)

วิธี: anchor ที่ key แรกที่รู้จัก (ACH001_DESC) แล้ว parse TermData เรียงต่อกันจนพัง
โครงสร้างต่อ term: key(str) + type(i32) + langs(str[]) + flags(byte[]) + params(str[])
Output: dump/i2_terms.json = {key: {en, type}} + meta

Usage:
    python -X utf8 tools/extract_terms.py [--assets path] [--out path]
"""

import argparse
import json
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_ASSETS = (
    Path(r"C:\Program Files (x86)\Steam\steamapps\common\Farthest Frontier")
    / "Farthest Frontier (Mono)"
    / "Farthest Frontier_Data"
    / "resources.assets"
)
ANCHOR_KEY = "ACH001_DESC"
SKIP_PREFIXES = ("VillagerNames", "SettlementNames", "MilitaryCompanyNames")
MAX_STRING = 65535


def read_i32(data, pos):
    return struct.unpack_from("<i", data, pos)[0], pos + 4


def read_string(data, pos, size):
    length, pos = read_i32(data, pos)
    if length < 0 or length > MAX_STRING or pos + length > size:
        raise ValueError(f"bad string length {length} at {pos - 4}")
    value = data[pos : pos + length].decode("utf-8", errors="strict")
    pos += length
    pos += (4 - pos % 4) % 4
    return value, pos


def parse_term(data, pos, size):
    """คืน (key, type, langs, next_pos) หรือ None ถ้าไม่ใช่ term ที่ valid"""
    try:
        key, pos = read_string(data, pos, size)
        if not key or "\x00" in key or not key.isprintable():
            return None
        term_type, pos = read_i32(data, pos)
        if not (0 <= term_type <= 8):
            return None
        lang_count, pos = read_i32(data, pos)
        if not (1 <= lang_count <= 25):
            return None
        langs = []
        for _ in range(lang_count):
            value, pos = read_string(data, pos, size)
            langs.append(value)
        flags_count, pos = read_i32(data, pos)
        if not (0 <= flags_count <= 32):
            return None
        pos += flags_count
        pos += (4 - pos % 4) % 4
        params_count, pos = read_i32(data, pos)
        if not (0 <= params_count <= 32):
            return None
        for _ in range(params_count):
            _, pos = read_string(data, pos, size)
        return key, term_type, langs, pos
    except (ValueError, struct.error, UnicodeDecodeError):
        return None


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--assets", default=str(DEFAULT_ASSETS))
    ap.add_argument("--out", default=str(ROOT / "dump" / "i2_terms.json"))
    args = ap.parse_args()

    assets = Path(args.assets)
    if not assets.exists():
        print(f"[FAIL] assets not found: {assets}")
        return 2
    data = assets.read_bytes()
    size = len(data)
    print(f"[OK] loaded {size:,} bytes ({assets.name})")

    anchor_pattern = struct.pack("<I", len(ANCHOR_KEY)) + ANCHOR_KEY.encode()
    anchor = data.find(anchor_pattern)
    if anchor < 0:
        print(f"[FAIL] anchor key {ANCHOR_KEY} not found — binary layout changed?")
        return 1
    print(f"[OK] anchor {ANCHOR_KEY} at offset {anchor:,}")

    terms = {}
    skipped = 0
    pos = anchor
    while pos < size - 32:
        parsed = parse_term(data, pos, size)
        if parsed is None:
            break
        key, term_type, langs, pos = parsed
        if key.startswith(SKIP_PREFIXES):
            skipped += 1
            continue
        terms[key] = {"en": langs[0] if langs else "", "type": term_type}
        if len(terms) % 1000 == 0:
            print(f"  ...{len(terms):,} terms (latest: {key})")

    if len(terms) < 4000:
        print(f"[FAIL] extracted only {len(terms):,} terms — parse หรือ layout ผิด")
        return 1

    non_ascii = [k for k, v in terms.items() if any(ord(c) > 127 for c in v["en"])]
    if non_ascii[:5]:
        print(f"[WARN] {len(non_ascii)} terms มี non-ASCII ใน en เช่น {non_ascii[:5]}")

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "meta": {
            "assets": assets.name,
            "anchor_offset": anchor,
            "term_count": len(terms),
            "skipped": skipped,
        },
        "terms": terms,
    }
    out.write_text(json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8")
    print(
        f"[OK] wrote {out} — {len(terms):,} terms (skipped {skipped} name-list entries, {out.stat().st_size:,} bytes)"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
