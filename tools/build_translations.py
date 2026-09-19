"""Merge category files into the runtime map translations_by_key.json.

Generator only — never edit the output by hand (AGENTS hard rule 3).
- Skips META files exactly: _glossary.json, _non_i2.json (and non-.json files).
- Includes entries whose `th` is non-empty after strip; writes `th` untouched
  (leading/trailing whitespace mirrors the EN source by design — G3 gate enforces it).
- Duplicate keys across files are a hard error (worse than silent last-wins).
"""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TRANSLATIONS = ROOT / "translations"
META = {"_glossary.json", "_non_i2.json"}
OUT = ROOT / "translations_by_key.json"


def main() -> int:
    merged = {}
    duplicates = []
    files = 0
    skipped = 0

    for path in sorted(TRANSLATIONS.glob("*.json")):
        if path.name in META:
            continue
        files += 1
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        for key, entry in data.items():
            if not isinstance(entry, dict):
                print(f"[FAIL] {path.name}: entry '{key}' is not an object")
                return 1
            th = entry.get("th", "")
            if not th.strip():
                skipped += 1
                continue
            if key in merged:
                duplicates.append(key)
                continue
            merged[key] = th

    if duplicates:
        print(f"[FAIL] duplicate keys across category files: {duplicates[:20]}")
        return 1

    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(merged, f, ensure_ascii=False, sort_keys=True, separators=(",", ":"))

    print(
        f"[BUILD] {len(merged)} key(s) from {files} file(s); skipped {skipped} untranslated -> {OUT.name}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
