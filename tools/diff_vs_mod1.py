"""T-M4: Diff Mod #2 translations against Mod #1.

Protocol: Run post-hoc only after a batch/universe is locked (never as translation input).
Categorizes differences into:
  - Identical: Byte-for-byte identical
  - Cosmetic / Stylistic:
      - Whitespace / formatting
      - Pronoun removal (Mod 1 used 'คุณ', Mod 2 elevated tone per style guide)
  - Substantive:
      - Placeholder mismatch: Different {0}, {1} placeholders
      - Tag mismatch: Different rich-text tags (<b>, <color>, etc.)
      - Number mismatch: Numbers / percentages differ
      - Length discrepancy: Extreme length ratio (<0.5x or >2.0x) indicating truncated/expanded text
      - Polarity: Negation (ไม่/ห้าม) present in one but absent in the other
  - Lexical / Terminology: Synonyms, register, glossary adherence

Usage:
  python -X utf8 tools/diff_vs_mod1.py [--mod1 PATH] [--report PATH] [--category CAT]
"""

import argparse
import json
import os
import re
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_MOD1 = Path(
    os.environ.get(
        "FFTHAI_MOD1_BY_KEY",
        r"C:\Users\MennzKTR\repo\FFThaiTranslation\translations_by_key.json",
    )
)
MOD2_KEY_FILE = ROOT / "translations_by_key.json"
TRANSLATIONS_DIR = ROOT / "translations"

PH_RE = re.compile(r"\{\d+(?::[^}]+)?\}")
TAG_RE = re.compile(r"</?[a-zA-Z]+[^>]*>")
NUM_RE = re.compile(r"\b\d+(?:\.\d+)?%(?!\w)|\b\d+(?:\.\d+)?\b")
NEG_RE = re.compile(r"(?:ไม่|ห้าม|มิได้|ไร้|ขาด)")


def load_mod2_translations():
    en_map = {}
    th_map = {}
    cat_map = {}
    for p in sorted(TRANSLATIONS_DIR.glob("*.json")):
        if p.name.startswith("_"):
            continue
        data = json.loads(p.read_text(encoding="utf-8"))
        if isinstance(data, dict):
            for k, v in data.items():
                if isinstance(v, dict):
                    en_map[k] = v.get("en", "")
                    th_map[k] = v.get("th", "")
                    cat_map[k] = p.name
    return en_map, th_map, cat_map


def categorize_diff(key: str, en: str, t1: str, t2: str) -> tuple[str, str]:
    """Returns (category, detail_message)."""
    if t1 == t2:
        return "identical", ""

    if t1.strip() == t2.strip():
        return "cosmetic_whitespace", "Whitespace differences only"

    # Placeholders
    ph1 = sorted(PH_RE.findall(t1))
    ph2 = sorted(PH_RE.findall(t2))
    if ph1 != ph2:
        return "substantive_placeholder", f"M1 placeholders: {ph1} vs M2 placeholders: {ph2}"

    # Rich-text tags
    tags1 = sorted(TAG_RE.findall(t1))
    tags2 = sorted(TAG_RE.findall(t2))
    if tags1 != tags2:
        return "substantive_tag", f"M1 tags: {tags1} vs M2 tags: {tags2}"

    # Numbers (strip placeholders and thousand commas first)
    t1_noph = PH_RE.sub("", t1).replace(",", "")
    t2_noph = PH_RE.sub("", t2).replace(",", "")
    nums1 = sorted(NUM_RE.findall(t1_noph))
    nums2 = sorted(NUM_RE.findall(t2_noph))
    if nums1 != nums2:
        return "substantive_number", f"M1 nums: {nums1} vs M2 nums: {nums2}"

    # Pronoun removal check (คุณ in M1, absent in M2)
    if "คุณ" in t1 and "คุณ" not in t2:
        # Check if stripping 'คุณ' / 'ของคุณ' makes it very close
        t1_nopronoun = re.sub(r"\s*(?:ของ)?คุณ\s*", " ", t1).strip()
        if t1_nopronoun == t2 or abs(len(t1_nopronoun) - len(t2)) < 5:
            return "stylistic_pronoun", "Pronoun 'คุณ' removed in Mod 2 (tone elevation)"

    # Extreme length ratio
    if len(t1) > 25 and (len(t2) < 0.5 * len(t1) or len(t1) < 0.5 * len(t2)):
        ratio = len(t2) / len(t1) if len(t1) > 0 else 0
        return (
            "substantive_length_ratio",
            f"Length discrepancy: M1={len(t1)} chars vs M2={len(t2)} chars (ratio {ratio:.2f})",
        )

    # Polarity difference (negation)
    has_neg1 = bool(NEG_RE.search(t1))
    has_neg2 = bool(NEG_RE.search(t2))
    if has_neg1 != has_neg2:
        # Check if EN has negation words (not, no, never, un-, etc.)
        en_neg = bool(re.search(r"\b(?:not|no|never|none|neither|cannot|won't)\b", en, re.I))
        return (
            "substantive_polarity",
            f"Polarity difference: M1 neg={has_neg1}, M2 neg={has_neg2}, EN neg={en_neg}",
        )

    # General lexical / phrasing difference
    return "lexical_terminology", "Synonym, register, or sentence structure difference"


def run_diff(mod1_path: Path, mod2_path: Path, report_path: Path | None = None, filter_cat: str | None = None, verbose: bool = False) -> int:
    if not mod1_path.exists():
        print(f"[ERROR] Mod 1 file not found: {mod1_path}")
        return 1
    mod1 = json.loads(mod1_path.read_text(encoding="utf-8"))
    en_map, th_map, cat_map = load_mod2_translations()
    if mod2_path.exists():
        mod2 = json.loads(mod2_path.read_text(encoding="utf-8"))
    elif mod2_path == MOD2_KEY_FILE and th_map:
        print(f"[INFO] {mod2_path.name} not found; using source translations/*.json ({len(th_map)} keys)")
        mod2 = th_map
    else:
        print(f"[ERROR] Mod 2 file not found: {mod2_path}")
        return 1

    keys_shared = sorted(set(mod1.keys()) & set(mod2.keys()))
    keys_mod1_only = sorted(set(mod1.keys()) - set(mod2.keys()))
    keys_mod2_only = sorted(set(mod2.keys()) - set(mod1.keys()))

    categorized = defaultdict(list)

    for k in keys_shared:
        t1 = mod1[k]
        t2 = mod2[k]
        en = en_map.get(k, "")
        cat, detail = categorize_diff(k, en, t1, t2)
        categorized[cat].append({
            "key": k,
            "category": cat_map.get(k, "Unknown"),
            "en": en,
            "m1": t1,
            "m2": t2,
            "detail": detail
        })

    # Print summary table
    print("=" * 70)
    print(" FFThaiTranslation2 — Diff vs Mod #1 Analysis Report")
    print("=" * 70)
    print(f"Mod 1 source : {mod1_path} ({len(mod1)} keys)")
    print(f"Mod 2 source : {mod2_path} ({len(mod2)} keys)")
    print(f"Shared keys  : {len(keys_shared)}")
    if keys_mod1_only:
        print(f"Mod 1 only   : {len(keys_mod1_only)} keys")
    if keys_mod2_only:
        print(f"Mod 2 only   : {len(keys_mod2_only)} keys")
    print("-" * 70)

    categories_order = [
        ("identical", "Identical (100% byte-for-byte match)"),
        ("cosmetic_whitespace", "Cosmetic: Whitespace difference only"),
        ("stylistic_pronoun", "Stylistic: 'คุณ' removed in Mod 2 (tone elevation)"),
        ("substantive_placeholder", "Substantive: Placeholder mismatch ({0}, {1}, etc.)"),
        ("substantive_tag", "Substantive: Rich-text tag mismatch (<b>, <color>)"),
        ("substantive_number", "Substantive: Number / percentage difference"),
        ("substantive_length_ratio", "Substantive: Extreme length discrepancy (<0.5x or >2.0x)"),
        ("substantive_polarity", "Substantive: Negation polarity difference"),
        ("lexical_terminology", "Lexical: Phrasing, synonyms, glossary adherence"),
    ]

    total_substantive = 0
    for cat_id, cat_desc in categories_order:
        items = categorized.get(cat_id, [])
        pct = len(items) / len(keys_shared) * 100 if keys_shared else 0
        is_sub = cat_id.startswith("substantive")
        prefix = " [!] " if is_sub and len(items) > 0 else "     "
        if is_sub:
            total_substantive += len(items)
        print(f"{prefix}{cat_desc:<58} : {len(items):>5} ({pct:>5.1f}%)")

    print("-" * 70)
    print(f" Total substantive differences requiring triage : {total_substantive}")
    print("=" * 70)

    # Filtered or detailed print
    target_cats = [filter_cat] if filter_cat else [
        "substantive_placeholder",
        "substantive_tag",
        "substantive_number",
        "substantive_length_ratio",
        "substantive_polarity",
    ]

    if filter_cat == "all":
        target_cats = [c[0] for c in categories_order]

    for cat_id in target_cats:
        items = categorized.get(cat_id, [])
        if not items:
            continue
        print(f"\n--- {cat_id.upper()} ({len(items)} items) ---")
        for it in (items if verbose else items[:10]):
            print(f"Key: {it['key']} [{it['category']}]")
            print(f"  EN : {it['en']}")
            print(f"  M1 : {it['m1']}")
            print(f"  M2 : {it['m2']}")
            if it["detail"]:
                print(f"  Tip: {it['detail']}")
        if not verbose and len(items) > 10:
            print(f"  ... and {len(items) - 10} more items (use --verbose to view all)")

    # Write markdown report if requested
    if report_path:
        lines = [
            "# FFThaiTranslation2 — Diff vs Mod #1 Triage Report",
            "",
            f"- **Mod 1 Source**: `{mod1_path}` ({len(mod1)} keys)",
            f"- **Mod 2 Source**: `{mod2_path}` ({len(mod2)} keys)",
            f"- **Shared Keys**: {len(keys_shared)}",
            f"- **Total Substantive Differences**: {total_substantive}",
            "",
            "## Summary Table",
            "",
            "| Category | Count | Percentage |",
            "|---|---|---|",
        ]
        for cat_id, cat_desc in categories_order:
            cnt = len(categorized.get(cat_id, []))
            pct = cnt / len(keys_shared) * 100 if keys_shared else 0
            lines.append(f"| {cat_desc} | {cnt} | {pct:.1f}% |")

        for cat_id in [
            "substantive_placeholder",
            "substantive_tag",
            "substantive_number",
            "substantive_length_ratio",
            "substantive_polarity",
        ]:
            items = categorized.get(cat_id, [])
            if not items:
                continue
            lines.extend([
                "",
                f"## {cat_id} ({len(items)} items)",
                "",
            ])
            for it in items:
                lines.extend([
                    f"### `{it['key']}` ({it['category']})",
                    f"- **EN**: `{it['en']}`",
                    f"- **Mod #1**: {it['m1']}",
                    f"- **Mod #2**: {it['m2']}",
                    f"- **Detail**: {it['detail']}",
                    "",
                ])

        report_path.write_text("\n".join(lines), encoding="utf-8")
        print(f"\n[REPORT] Saved markdown triage report to: {report_path}")

    return 0


def main():
    parser = argparse.ArgumentParser(description="Diff Mod #2 translations vs Mod #1")
    parser.add_argument("--mod1", type=Path, default=DEFAULT_MOD1, help="Path to Mod 1 translations_by_key.json")
    parser.add_argument("--mod2", type=Path, default=MOD2_KEY_FILE, help="Path to Mod 2 translations_by_key.json")
    parser.add_argument("--report", type=Path, default=None, help="Save markdown report to file")
    parser.add_argument("--category", type=str, default=None, help="Filter by category")
    parser.add_argument("--verbose", "-v", action="store_true", help="Print all entries in category")
    args = parser.parse_args()

    return run_diff(args.mod1, args.mod2, args.report, args.category, args.verbose)


if __name__ == "__main__":
    sys.exit(main())
