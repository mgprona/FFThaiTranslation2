"""Sync the canonical Keep Clarity fleet Thai pack to an upstream checkout.

Canonical source (edit here, never in the upstream clone):
  translations/upstream/keepclarity/thai.txt   (Thai pack, language: Thai)
  translations/upstream/keepclarity/en.txt     (English snapshot, reference only)

Future edit flow:
  1. Edit thai.txt values (keep keys and {0}/{1} placeholders untouched).
  2. Validate:        python -X utf8 tools/sync_upstream_thai.py --check
  3. Copy upstream:   python -X utf8 tools/sync_upstream_thai.py --target <KeepClarityClone>/src/Localization/packs
  4. In the clone: build to verify embedding, commit to the PR branch, push.

End-user hotfix (no upstream release needed): a player can drop the same
thai.txt into Mods/KCLocalization/ — disk packs override embedded ones.
Note: the loader only accepts language: Thai once upstream lists "Thai"
in LanguageNames (see PR sagedragoon79/KeepClarity#1).
"""

import argparse
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC_DIR = ROOT / "translations" / "upstream" / "keepclarity"
PH_RE = re.compile(r"\{\d+(?::[^}]+)?\}")


def load_pack(path: Path) -> tuple[str, dict[str, str]]:
    language = None
    terms: dict[str, str] = {}
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if language is None and line.lower().startswith("language:"):
            language = line.split(":", 1)[1].strip()
            continue
        eq = line.find("=")
        if eq <= 0:
            raise ValueError(f"{path.name}: bad line (no key=): {line[:60]!r}")
        key, val = line[:eq].strip(), line[eq + 1:]
        if key in terms:
            raise ValueError(f"{path.name}: duplicate key {key}")
        terms[key] = val
    return language or "", terms


def validate() -> int:
    en_lang, en = load_pack(SRC_DIR / "en.txt")
    th_lang, th = load_pack(SRC_DIR / "thai.txt")
    errors: list[str] = []
    if th_lang != "Thai":
        errors.append(f"thai.txt language header is {th_lang!r}, expected 'Thai'")
    if en_lang != "English":
        errors.append(f"en.txt language header is {en_lang!r}, expected 'English'")
    for key in sorted(set(en) - set(th)):
        errors.append(f"missing in thai.txt: {key}")
    for key in sorted(set(th) - set(en)):
        errors.append(f"extra in thai.txt (not in en.txt): {key}")
    for key in sorted(set(en) & set(th)):
        if not th[key].strip():
            errors.append(f"empty value: {key}")
        if re.search(r"[\ue000-\uf8ff]", th[key]):
            errors.append(f"PUA char in value (encoder adds those at runtime): {key}")
        if sorted(PH_RE.findall(en[key])) != sorted(PH_RE.findall(th[key])):
            errors.append(f"placeholder mismatch: {key}")
    for err in errors[:30]:
        print("ERR", err)
    if errors:
        print(f"[FAIL] {len(errors)} problem(s)")
        return 1
    print(f"[OK] {len(th)} terms, placeholders match en.txt")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate/copy the upstream Thai pack")
    parser.add_argument("--check", action="store_true", help="validate only (default when no --target)")
    parser.add_argument("--target", type=Path, default=None,
                        help="upstream packs dir to copy thai.txt into, e.g. <KeepClarity>/src/Localization/packs")
    args = parser.parse_args()
    rc = validate()
    if rc != 0:
        return rc
    if args.target:
        if not args.target.is_dir():
            print(f"[FAIL] target dir not found: {args.target}")
            return 1
        shutil.copyfile(SRC_DIR / "thai.txt", args.target / "thai.txt")
        print(f"[COPIED] -> {args.target / 'thai.txt'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
