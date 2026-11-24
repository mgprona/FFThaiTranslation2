"""Import batch ที่แปล+รีวิวแล้วเข้า translations/<Category>.json (T-M2 protocol ขั้น 5)

ทำ: ตรวจ mechanical (S-02/03/04/05/09) → ใช้ fixes (auto:true เท่านั้น) → merge → อัปเดต manifest

Usage:
    python -X utf8 tools/import_batch.py dump/translate/batch_22_th.json
"""

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TRANSLATIONS = ROOT / "translations"
GLOSSARY = TRANSLATIONS / "_glossary.json"

PLACEHOLDER = re.compile(r"\{\d+(?::[^}]+)?\}")
TAG = re.compile(r"</?([a-zA-Z]+)[^>]*>")


def tag_balance(text):
    opens = []
    for m in TAG.finditer(text):
        raw = m.group(0)
        if raw.endswith("/>"):
            continue
        name = m.group(1).lower()
        if raw.startswith("</"):
            if not opens or opens[-1] != name:
                return (-1,)
            opens.pop()
        else:
            opens.append(name)
    return tuple(opens)


def edge(text):
    return (text[: len(text) - len(text.lstrip())], text[len(text.rstrip()) :])


def main() -> int:
    if len(sys.argv) != 2:
        print(
            "usage: python -X utf8 tools/import_batch.py dump/translate/batch_XX_th.json"
        )
        return 2
    th_path = Path(sys.argv[1])
    if not th_path.exists():
        print(f"[FAIL] not found: {th_path}")
        return 2
    if not th_path.name.endswith("_th.json"):
        print(f"[FAIL] expected *_th.json filename: {th_path.name}")
        return 2
    en_path = th_path.with_name(th_path.name[: -len("_th.json")] + "_en.json")
    if not en_path.exists():
        print(f"[FAIL] missing EN file: {en_path}")
        return 2

    payload = json.loads(th_path.read_text(encoding="utf-8"))
    en_data = json.loads(en_path.read_text(encoding="utf-8"))
    batch, category = payload["batch"], payload["category"]
    th_entries = payload["entries"]
    en_entries = en_data["entries"]

    if set(th_entries) != set(en_entries):
        missing = sorted(set(en_entries) - set(th_entries))
        extra = sorted(set(th_entries) - set(en_entries))
        print(f"[FAIL] key mismatch — missing {missing[:5]} extra {extra[:5]}")
        return 1

    glossary = json.loads(GLOSSARY.read_text(encoding="utf-8"))
    fixes = [f for f in glossary.get("fixes", []) if f.get("auto")]
    forbidden = glossary.get("forbidden_fixes", [])
    for f in fixes:
        for fb in forbidden:
            if f["bad"] == fb["bad"] and f["good"] == fb["good"]:
                print(f"[FAIL] fix {f['bad']}→{f['good']} ขัด forbidden_fixes")
                return 1

    errors = []
    fixed = 0
    skipped_empty_en = 0
    for key, th in th_entries.items():
        en = en_entries[key]
        if not en.strip():
            skipped_empty_en += 1  # EN ว่าง = เกม fallback เอง; ไม่เก็บ entry
            continue
        for f in fixes:
            if f["bad"] in th:
                th = th.replace(f["bad"], f["good"])
                fixed += 1
        th_entries[key] = th

        if not th.strip():
            errors.append(f"{key}: empty th (S-09)")
            continue
        if edge(en) != edge(th):
            errors.append(
                f"{key}: whitespace mismatch (S-02) en={edge(en)!r} th={edge(th)!r}"
            )
        if not set(PLACEHOLDER.findall(th)) <= set(PLACEHOLDER.findall(en)):
            errors.append(f"{key}: placeholder mismatch (S-03)")
        if tag_balance(en) != tag_balance(th):
            errors.append(
                f"{key}: tag balance (S-04) en={tag_balance(en)} th={tag_balance(th)}"
            )
        if any(0xE000 <= ord(c) <= 0xF8FF for c in th):
            errors.append(f"{key}: PUA in th (S-05)")

    if errors:
        print(f"[FAIL] {len(errors)} mechanical issue(s):")
        for e in errors[:20]:
            print("  " + e)
        return 1

    target = TRANSLATIONS / category
    merged = json.loads(target.read_text(encoding="utf-8")) if target.exists() else {}

    # กัน duplicate key ข้ามไฟล์: ชนได้เฉพาะ dev fixture (ถอด key ออกให้); ไฟล์จริงชนกัน = error
    for path in sorted(TRANSLATIONS.glob("*.json")):
        if path in (target, GLOSSARY) or path.name in (
            "_glossary.json",
            "_non_i2.json",
        ):
            continue
        other = json.loads(path.read_text(encoding="utf-8"))
        overlap = sorted(set(other) & set(th_entries))
        if not overlap:
            continue
        if path.name != "00_fixture_ui.json":
            print(f"[FAIL] duplicate keys กับ {path.name}: {overlap[:5]}")
            return 1
        for key in overlap:
            del other[key]
        if other:
            path.write_text(
                json.dumps(other, ensure_ascii=False, indent=1) + "\n", encoding="utf-8"
            )
            print(f"[OK] ถอด {len(overlap)} key ที่ทับซ้ำออกจาก {path.name}")
        else:
            path.unlink()
            print(f"[OK] fixture ว่างทั้งหมด — ลบ {path.name}")

    for key, th in th_entries.items():
        if not en_entries[key].strip():
            continue  # EN ว่าง = ข้าม (เกม fallback เอง)
        merged[key] = {"en": en_entries[key], "th": th}
    target.write_text(
        json.dumps(merged, ensure_ascii=False, indent=1, sort_keys=True) + "\n",
        encoding="utf-8",
    )

    manifest_path = ROOT / "dump" / "translate" / "manifest.json"
    if manifest_path.exists():
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        for m in manifest["batches"]:
            if m["batch"] == batch:
                m["status"] = "imported"
        manifest_path.write_text(
            json.dumps(manifest, ensure_ascii=False, indent=1), encoding="utf-8"
        )

    print(
        f"[OK] batch {batch} ({category}) imported {len(th_entries) - skipped_empty_en} entries → {target.name} "
        f"(fixes applied {fixed}, skipped empty-EN {skipped_empty_en})"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
