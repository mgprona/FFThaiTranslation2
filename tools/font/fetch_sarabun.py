"""ดาวน์โหลด Sarabun 10 สไตล์จาก google/fonts (OFL) + pin sha256.

Usage: python -X utf8 tools/font/fetch_sarabun.py [--write-lock]
"""

import argparse, hashlib, json, os, sys, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "assets" / "sarabun"
LOCK = Path(__file__).resolve().parent / "sarabun.lock.json"
STYLES = [
    "Thin",
    "ExtraLight",
    "Light",
    "Regular",
    "Medium",
    "SemiBold",
    "Bold",
    "ExtraBold",
    "Italic",
    "BoldItalic",
]
BASE = "https://raw.githubusercontent.com/google/fonts/main/ofl/sarabun"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--write-lock", action="store_true")
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    lock = json.loads(LOCK.read_text(encoding="utf-8")) if LOCK.exists() else {}
    for style in STYLES:
        name = f"Sarabun-{style}.ttf"
        dest = OUT / name
        if not dest.exists():
            url = f"{BASE}/{name}"
            print(f"[fetch] {url}")
            tmp = dest.with_suffix(".ttf.tmp")
            with urllib.request.urlopen(url, timeout=30) as resp:
                tmp.write_bytes(resp.read())
            os.replace(tmp, dest)
        sha = hashlib.sha256(dest.read_bytes()).hexdigest()
        if not a.write_lock and name in lock and lock[name] != sha:
            sys.exit(f"[FAIL] {name} sha256 mismatch: {sha}")
        lock[name] = sha
    if a.write_lock:
        LOCK.write_text(json.dumps(lock, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(
        f"[OK] {len(STYLES)} styles | lock {'updated' if a.write_lock else 'verified'}"
    )


if __name__ == "__main__":
    main()
