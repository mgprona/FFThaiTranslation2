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
TRANSLATIONS = ROOT / "translations"
OUT_DIR = ROOT / "dump" / "translate"


def load_existing():
    existing = {}
    for path in sorted(TRANSLATIONS.glob("*.json")):
        if path.name.startswith("_"):
            continue
        data = json.loads(path.read_text(encoding="utf-8"))
        for key, entry in data.items():
            if isinstance(entry, dict):
                existing[key] = entry
    return existing


def assign_category(key, rules, fallback):
    for rule in rules:
        if re.search(rule["pattern"], key):
            return rule["file"]
    return fallback


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--target", type=int, default=None)
    ap.add_argument("--delta", action="store_true", help="only new/changed-EN/empty-TH keys vs translations/*.json")
    args = ap.parse_args()

    if not TERMS.exists():
        print(f"[FAIL] {TERMS} not found — run tools/extract_terms.py first")
        return 2
    cfg = json.loads(CATEGORIES.read_text(encoding="utf-8"))
    target = args.target if args.target is not None else cfg.get("batching", {}).get("target_size", 200)
    terms = json.loads(TERMS.read_text(encoding="utf-8"))["terms"]

    existing = load_existing() if args.delta else {}
    by_cat = {}
    selected = 0
    for key, value in terms.items():
        en = value["en"]
        if args.delta:
            cur = existing.get(key)
            if cur is None:
                if not en.strip():
                    continue
            elif cur.get("en", "") == en and cur.get("th", "").strip():
                continue
        cat = assign_category(key, cfg["rules"], cfg["fallback"])
        by_cat.setdefault(cat, []).append((key, en))
        selected += 1

    if args.delta and selected == 0:
        print("[OK] 0 delta terms — translations up to date")
        return 0

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    manifest = []
    batch_no = 0
    for cat in sorted(by_cat):
        entries = by_cat[cat]
        for start in range(0, len(entries), target):
            chunk = entries[start : start + target]
            batch_no += 1
            name = f"batch_{batch_no:02d}"
            payload = {
                "batch": batch_no,
                "category": cat,
                "chunk": start // target + 1,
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
            {"target": target, "delta": args.delta, "total_terms": selected, "batches": manifest},
            ensure_ascii=False,
            indent=1,
        ),
        encoding="utf-8",
    )
    print(f"[OK] {len(manifest)} batches / {selected} terms → {OUT_DIR}")
    for m in manifest:
        print(f"  {m['name']:10s} {m['category']:20s} {m['count']:4d}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
