"""G2 — ThaiTextShaper (C#) vs tools/shaper_ref.py parity gate.

Corpus: every non-empty `th` value in translations/*.json (excluding META files)
plus shaper edge cases. Requires 100% byte-for-byte equality.

Policy when this fails: C# is production truth (it ships to players). Fix
tools/shaper_ref.py to match — unless pixel/render evidence says otherwise,
in which case fix C# and record the evidence in the commit message.
"""

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import shaper_ref

TRANSLATIONS = ROOT / "translations"
META = {"_glossary.json", "_non_i2.json"}
OUT_DIR = ROOT / "dump" / "parity"

# Keep in sync with the refactor-plan dry-run set (2026-09-19):
# every branch of the shaper plus whitespace/newline/PUA guards.
EDGE_CASES = [
    "",
    "Hello {0}",
    " น้ำ ",
    "น้ำ\nป้ำ",
    "กำ",
    "ก้",
    "ป้ำ",
    "ป่ำ",
    "ปํ่า",
    "ปิ่",
    "ปิ",
    "เก่ง",
    "ญุ",
    "ฐุ",
    "กิ\uf701",
    "ก\uf700",
]


def build_corpus():
    corpus = list(EDGE_CASES)
    if TRANSLATIONS.exists():
        for path in sorted(TRANSLATIONS.glob("*.json")):
            if path.name in META or path.name.startswith("_"):
                continue
            with open(path, encoding="utf-8") as f:
                data = json.load(f)
            for entry in data.values():
                if isinstance(entry, dict):
                    th = entry.get("th", "")
                    if th:
                        corpus.append(th)
        non_i2_path = TRANSLATIONS / "_non_i2.json"
        if non_i2_path.exists():
            with open(non_i2_path, encoding="utf-8") as f:
                data = json.load(f)
            for th in data.values():
                if th:
                    corpus.append(th)
    return corpus


def run_csharp(corpus):
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    inp = OUT_DIR / "input.json"
    outp = OUT_DIR / "output.json"
    with open(inp, "w", encoding="utf-8") as f:
        json.dump(corpus, f, ensure_ascii=False)

    cmd = [
        "dotnet",
        "run",
        "--project",
        str(ROOT / "tools" / "parity_check"),
        "--",
        str(inp),
        str(outp),
    ]
    res = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        cwd=str(ROOT),
    )
    if res.returncode != 0:
        print(f"[FAIL] parity_check exited {res.returncode}")
        print(res.stdout)
        print(res.stderr)
        sys.exit(1)

    with open(outp, encoding="utf-8-sig") as f:
        return json.load(f)


def hexes(s):
    return [hex(ord(c)) for c in s]


def main():
    corpus = build_corpus()
    cs = run_csharp(corpus)

    if len(cs) != len(corpus):
        print(f"[FAIL] length mismatch: corpus={len(corpus)} csharp={len(cs)}")
        sys.exit(1)

    mismatches = 0
    for i, (raw, cs_val) in enumerate(zip(corpus, cs)):
        py_val = shaper_ref.adjust(raw)
        if py_val != cs_val:
            mismatches += 1
            if mismatches <= 5:
                print(f"[MISMATCH] index {i}")
                print(f"  raw   : {hexes(raw)}")
                print(f"  python: {hexes(py_val)}")
                print(f"  csharp: {hexes(cs_val) if cs_val is not None else 'None'}")

    if mismatches:
        print(f"[FAIL] {mismatches}/{len(corpus)} strings mismatched")
        sys.exit(1)

    print(f"[PASS] 100% parity: {len(corpus)} strings identical byte-for-byte")
    sys.exit(0)


if __name__ == "__main__":
    main()
