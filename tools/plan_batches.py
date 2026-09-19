"""แบ่ง batch แปลจาก dump/i2_terms.json ตาม term_categories.json (T-M2)

- จัดหมวดด้วย regex ตามลำดับใน rules (ตัวแรก match ชนะ) — data ไม่ใช่โค้ด
- คงบริบท: เรียง key ตามลำดับใน binary (หน้าจอ/ระบบเดียวกันอยู่ติดกัน) แล้วแบ่ง chunk ละ ~target_size
- Output: dump/translate/batch_XX_en.json + manifest.json

Usage:
    python -X utf8 tools/plan_batches.py [--target 200]
"""

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TERMS = ROOT / "dump" / "i2_terms.json"
CATEGORIES = ROOT / "tools" / "term_categories.json"
OUT_DIR = ROOT / "dump" / "translate"


def assign_category(key, rules, fallback):
    for rule in rules:
        if re.search(rule["pattern"], key):
            return rule["file"]
    return fallback


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--target", type=int, default=200)
    args = ap.parse_args()

    if not TERMS.exists():
        print(f"[FAIL] {TERMS} not found — run tools/extract_terms.py first")
        return 2
    cfg = json.loads(CATEGORIES.read_text(encoding="utf-8"))
    terms = json.loads(TERMS.read_text(encoding="utf-8"))["terms"]

    by_cat = {}
    for key, value in terms.items():
        cat = assign_category(key, cfg["rules"], cfg["fallback"])
        by_cat.setdefault(cat, []).append((key, value["en"]))

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    manifest = []
    batch_no = 0
    for cat in sorted(by_cat):
        entries = by_cat[cat]
        for start in range(0, len(entries), args.target):
            chunk = entries[start : start + args.target]
            batch_no += 1
            name = f"batch_{batch_no:02d}"
            payload = {
                "batch": batch_no,
                "category": cat,
                "chunk": start // args.target + 1,
                "count": len(chunk),
                "entries": {k: en for k, en in chunk},
            }
            path = OUT_DIR / f"{name}_en.json"
            path.write_text(
                json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8"
            )
            manifest.append(
                {
                    "batch": batch_no,
                    "name": name,
                    "category": cat,
                    "count": len(chunk),
                    "en_file": str(path.relative_to(ROOT)),
                    "th_file": str((OUT_DIR / f"{name}_th.json").relative_to(ROOT)),
                    "status": "pending",
                }
            )

    (OUT_DIR / "manifest.json").write_text(
        json.dumps(
            {"target": args.target, "total_terms": len(terms), "batches": manifest},
            ensure_ascii=False,
            indent=1,
        ),
        encoding="utf-8",
    )
    print(f"[OK] {len(manifest)} batches / {len(terms)} terms → {OUT_DIR}")
    for m in manifest:
        print(f"  {m['name']:10s} {m['category']:20s} {m['count']:4d}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
