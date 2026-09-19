"""G3 — glossary adherence check (flags เท่านั้น; ไม่แก้ไฟล์)

- คำใน vocabulary/proper_nouns ที่ปรากฏใน EN ต้องมีคำไทยตาม glossary ใน TH
- proper nouns คง EN ได้ (นับเป็นผ่าน)
- ตรวจว่า fixes (auto) ไม่ขัด forbidden_fixes — ถ้าขัด = blocker (exit 1)
Flags = info ให้ reviewer/adjudicator triage (ไม่ได้ block commit)

Usage: python -X utf8 tools/glossary_check.py
"""

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TRANSLATIONS = ROOT / "translations"
GLOSSARY = TRANSLATIONS / "_glossary.json"
SKIP = {"_glossary.json", "_non_i2.json"}


def term_pattern(term):
    return re.compile(r"(?<![A-Za-z])" + re.escape(term) + r"(?:s|es)?(?![A-Za-z])")


def main() -> int:
    glossary = json.loads(GLOSSARY.read_text(encoding="utf-8"))
    fixes = [f for f in glossary.get("fixes", []) if f.get("auto")]
    forbidden = glossary.get("forbidden_fixes", [])
    for f in fixes:
        for fb in forbidden:
            if f["bad"] == fb["bad"] and f["good"] == fb["good"]:
                print(
                    f"[G3-glossary] BLOCKER: fix {f['bad']}→{f['good']} ขัด forbidden_fixes"
                )
                return 1

    terms = [(e["en"], e["th"], "vocab") for e in glossary["vocabulary"]]
    proper = [(e["en"], e["th"]) for e in glossary["proper_nouns"]]
    patterns = [(term_pattern(en), en, th, kind) for en, th, kind in terms]
    proper_patterns = [(term_pattern(en), en, th) for en, th in proper]

    flags = []
    fixable = []
    total = 0
    for path in sorted(TRANSLATIONS.glob("*.json")):
        if path.name in SKIP:
            continue
        for key, entry in json.loads(path.read_text(encoding="utf-8")).items():
            en, th = entry.get("en", ""), entry.get("th", "")
            total += 1
            for f in fixes:
                if f["bad"] in th:
                    fixable.append(
                        f"{path.name}:{key}: ควรใช้ fixes {f['bad']}→{f['good']}"
                    )
            masked = en
            for pattern, p_en, p_th in proper_patterns:
                if pattern.search(masked):
                    if p_th != p_en and p_th.split()[0] not in th:
                        flags.append(
                            f"{path.name}:{key}: EN มี '{p_en}' แต่ TH ไม่มี '{p_th}' (proper)"
                        )
                    masked = pattern.sub(" ", masked)
            for pattern, term, expected, kind in patterns:
                if pattern.search(masked) and expected.split()[0] not in th:
                    flags.append(
                        f"{path.name}:{key}: EN มี '{term}' แต่ TH ไม่มี '{expected}' ({kind})"
                    )

    print(
        f"[G3-glossary] {total} entries | flags={len(flags)} | fixable(auto)={len(fixable)}"
    )
    for line in (fixable + flags)[:25]:
        print("  " + line)
    return 0


if __name__ == "__main__":
    sys.exit(main())
