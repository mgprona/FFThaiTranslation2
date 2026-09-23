"""สร้าง inventory ของ Thai cluster (corpus + exhaustive) สําหรับ PUA font pipeline.

Usage:
  python -X utf8 tools/font/cluster_inventory.py --self-test
  python -X utf8 tools/font/cluster_inventory.py --write
"""

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TRANSLATIONS = ROOT / "translations"
OUT = Path(__file__).resolve().parent / "inventory.json"

BASES = [chr(c) for c in range(0x0E01, 0x0E30) if c not in (0x0E24, 0x0E26, 0x0E2F)]
UPPERS = ["\u0e31", "\u0e34", "\u0e35", "\u0e36", "\u0e37", "\u0e47", "\u0e4d"]
STACKABLE = ["\u0e31", "\u0e34", "\u0e35", "\u0e36", "\u0e37"]
TONES = ["\u0e48", "\u0e49", "\u0e4a", "\u0e4b", "\u0e4c"]
LOWERS = ["\u0e38", "\u0e39", "\u0e3a"]
TONE_LOWERS = ["\u0e38", "\u0e39"]
AM, NIK = "\u0e33", "\u0e4d"
EXCLUDED = [
    {
        "pattern": "base+็+วรรณยุกต์",
        "why": "ไม่สร้างใน exhaustive และไม่พบใน corpus (รูปไม่เกิดในอักขรวิธีไทย)",
    },
]
CORPUS_RE = re.compile("[\u0e01-\u0e2e][\u0e31\u0e33\u0e34-\u0e3a\u0e47-\u0e4e]*")


def ord_key(s):
    return tuple(ord(c) for c in s)


def is_cluster(s):
    if not 1 <= len(s) <= 3 or s[0] not in BASES:
        return False
    if len(s) == 1:
        return True
    if len(s) == 2:
        return s[1] in UPPERS + TONES + LOWERS or s[1] == AM
    a, b = s[1], s[2]
    if a in STACKABLE and b in TONES:
        return True
    if a in TONE_LOWERS and b in TONES:
        return True
    if a in TONES and b in (AM, NIK):
        return True
    return a in (AM, NIK) and b in TONES


def exhaustive():
    out = []
    for b in BASES:
        out.append(b)
        out += (
            [b + m for m in UPPERS] + [b + m for m in TONES] + [b + m for m in LOWERS]
        )
        out += [b + u + t for u in STACKABLE for t in TONES]
        out += [b + l + t for l in TONE_LOWERS for t in TONES]
        out += [b + t + AM for t in TONES] + [b + t + NIK for t in TONES]
        out += [b + AM + t for t in TONES] + [b + NIK + t for t in TONES]
        out += [b + AM, b + NIK]
    return sorted(set(out), key=ord_key)


def corpus_clusters():
    found = set()
    for path in sorted(TRANSLATIONS.glob("*.json")):
        if path.name.startswith("_") and path.name != "_non_i2.json":
            continue
        data = json.loads(path.read_text(encoding="utf-8"))
        if path.name == "_non_i2.json":
            texts = data.values()
        else:
            texts = (v.get("th") for v in data.values() if isinstance(v, dict))
        for text in texts:
            if isinstance(text, str):
                found.update(CORPUS_RE.findall(text))
    mirrors = {
        c[0] + c[2] + c[1]
        for c in found
        if len(c) == 3 and c[1] in TONES and c[2] in (AM, NIK)
    }
    return sorted((c for c in found | mirrors if is_cluster(c)), key=ord_key)


def build_inventory():
    corpus = corpus_clusters()
    ex = exhaustive()
    clusters = sorted(set(corpus) | set(ex), key=ord_key)
    return {
        "version": 1,
        "corpus": corpus,
        "exhaustive": ex,
        "clusters": clusters,
        "max_len": max(len(c) for c in clusters),
        "excluded": EXCLUDED,
    }


def write_inventory():
    inv = build_inventory()
    with open(OUT, "w", encoding="utf-8", newline="\n") as f:
        json.dump(inv, f, ensure_ascii=False, indent=2, sort_keys=False)
        f.write("\n")
    print(
        f"[OK] corpus {len(inv['corpus'])} | exhaustive {len(inv['exhaustive'])}"
        f" | clusters {len(inv['clusters'])} | max_len {inv['max_len']}"
    )
    return 0


def self_test():
    cases = {
        "\u0e01": True,
        "\u0e01\u0e31": True,
        "\u0e01\u0e31\u0e49": True,
        "\u0e01\u0e38": True,
        "\u0e01\u0e49\u0e33": True,
        "\u0e40\u0e01": False,
        "\u0e01\u0e07": False,
        "A": False,
        "\u0e19\u0e33\u0e49": True,
        "\u0e19\u0e49\u0e33": True,
        "\u0e01\u0e48\u0e4d": True,
        "\u0e01\u0e4d\u0e48": True,
        "\u0e1b\u0e4d\u0e48": True,
        "\u0e1b\u0e33\u0e48": True,
    }
    ok = all(is_cluster(c) == want for c, want in cases.items())
    bad = [c for c in exhaustive() if not is_cluster(c)]
    if bad:
        ok = False
        print(f"[inventory-selftest] exhaustive rejects {len(bad)}: {bad[:3]!r}")
    print("[inventory-selftest]", "PASS" if ok else "FAIL")
    return 0 if ok else 1


def main():
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--self-test", action="store_true")
    g.add_argument("--write", action="store_true")
    a = ap.parse_args()
    sys.exit(self_test() if a.self_test else write_inventory())


if __name__ == "__main__":
    main()
