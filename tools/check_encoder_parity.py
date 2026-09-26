"""G2' encoder parity gate — ThaiClusterEncoder (C#) vs Python reference.

Corpus: every non-empty `th` value in translations/*.json (+ _non_i2.json)
plus the shared EDGE_CASES. Requires 100% byte-for-byte equality between the
net10 harness (compiling src/Typography/ThaiClusterEncoder.cs) and encode_ref
below, which mirrors the build-time encoder in tools/check_cluster_parity.py.

Policy when this fails: C# is production truth (it ships to players). Fix
encode_ref to match — unless pixel/render evidence says otherwise, in which
case fix C# and record the evidence in the commit message.

Usage:
    python -X utf8 tools/check_encoder_parity.py            # parity on corpus
    python -X utf8 tools/check_encoder_parity.py --self-test
"""

import argparse
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools" / "font"))
from edge_cases import EDGE_CASES  # noqa: E402

TRANSLATIONS = ROOT / "translations"
CLUSTER_MAP = ROOT / "tools" / "font" / "cluster_map.json"
OUT_DIR = ROOT / "dump" / "parity"

# Hand-built map for --self-test: independent of cluster_map.json.
SELF_MAP = {
    "\u0e01": "E000",
    "\u0e01\u0e31": "E001",
    "\u0e01\u0e31\u0e48": "E002",
}


def encode_ref(text, entries, max_len):
    """Longest-match encode: matched key -> one PUA char, everything else verbatim.

    Same walk as check_cluster_parity.encode (Task 3), flattened to a string.
    """
    out, i = [], 0
    while i < len(text):
        for n in range(min(max_len, len(text) - i), 0, -1):
            key = text[i : i + n]
            if key in entries:
                out.append(chr(int(entries[key], 16)))
                i += n
                break
        else:
            out.append(text[i])
            i += 1
    return "".join(out)


def is_single_pua(s):
    return len(s) == 1 and 0xE000 <= ord(s) <= 0xF8FF


def load_map(path):
    data = json.loads(path.read_text(encoding="utf-8"))
    return data["entries"], data["max_len"]


def build_corpus():
    corpus = []
    for path in sorted(TRANSLATIONS.glob("*.json")):
        if path.name.startswith("_") and path.name != "_non_i2.json":
            continue
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        values = (
            data.values()
            if path.name == "_non_i2.json"
            else (v.get("th", "") for v in data.values() if isinstance(v, dict))
        )
        corpus += [t for t in values if isinstance(t, str) and t]
    corpus += EDGE_CASES
    return corpus


def run_csharp(corpus):
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    inp = OUT_DIR / "encoder_input.json"
    outp = OUT_DIR / "encoder_output.json"
    with open(inp, "w", encoding="utf-8") as f:
        json.dump(corpus, f, ensure_ascii=False)

    cmd = [
        "dotnet",
        "run",
        "--project",
        str(ROOT / "tools" / "parity_check"),
        "--",
        str(CLUSTER_MAP),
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
        for line in (res.stdout + res.stderr).strip().splitlines()[-15:]:
            print(f"  {line}")
        sys.exit(1)

    with open(outp, encoding="utf-8") as f:
        return json.load(f)


def esc(text):
    return text.encode("unicode_escape").decode("ascii")


def hexes(s):
    return [hex(ord(c)) for c in s]


def run_csharp_guards():
    """Run the C# IsEncoded/HasThai guard self-test in the parity harness."""
    cmd = [
        "dotnet",
        "run",
        "--project",
        str(ROOT / "tools" / "parity_check"),
        "--",
        "--self-test",
    ]
    try:
        res = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            cwd=str(ROOT),
        )
    except OSError as e:
        print(f"[FAIL] self-test C# guards: dotnet unavailable: {e}")
        return False
    for line in (res.stdout + res.stderr).strip().splitlines():
        print(f"  {line}")
    return res.returncode == 0


def self_test():
    cases = [
        ("", SELF_MAP, 3, ""),
        ("\u0e01\u0e31\u0e48", SELF_MAP, 3, "\ue002"),  # full 3-char cluster wins
        ("\u0e01\u0e31", SELF_MAP, 3, "\ue001"),  # 2-char beats 1-char
        ("\u0e01\u0e48", SELF_MAP, 3, "\ue000\u0e48"),  # no key -> copy through
        ("A\u0e01B", SELF_MAP, 3, "A\ue000B"),  # non-Thai untouched
        ("\ue000", SELF_MAP, 3, "\ue000"),  # PUA not in map -> untouched
        ("\u0e01\u0e31", SELF_MAP, 1, "\ue000\u0e31"),  # max_len clamp
        ("\u0e01", {}, 3, "\u0e01"),  # empty map -> unchanged
    ]
    failures = 0
    for text, entries, max_len, want in cases:
        got = encode_ref(text, entries, max_len)
        if got != want:
            failures += 1
            print(f"[FAIL] self-test {esc(text)} -> {esc(got)} want {esc(want)}")

    entries, max_len = load_map(CLUSTER_MAP)
    nh, nh2 = "\u0e19\u0e49\u0e33", "\u0e19\u0e33\u0e49"  # น้ำ both spellings
    a, b = encode_ref(nh, entries, max_len), encode_ref(nh2, entries, max_len)
    real_cases = [
        ("nam-water tone-first", is_single_pua(a)),
        ("nam-water am-first", is_single_pua(b)),
        ("kam", is_single_pua(encode_ref("\u0e01\u0e33", entries, max_len))),
    ]
    for label, ok in real_cases:
        if not ok:
            failures += 1
            print(f"[FAIL] self-test real map: {label}")

    if not run_csharp_guards():
        failures += 1

    total = len(cases) + len(real_cases) + 1
    if failures:
        print(f"[FAIL] self-test: {failures}/{total} cases failed")
        return 1
    print(f"[OK] self-test: {total} cases PASS")
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        return self_test()

    entries, max_len = load_map(CLUSTER_MAP)
    corpus = build_corpus()
    if not run_csharp_guards():
        return 1
    cs = run_csharp(corpus)

    if len(cs) != len(corpus):
        print(f"[FAIL] length mismatch: corpus={len(corpus)} csharp={len(cs)}")
        return 1

    mismatches = 0
    for i, (raw, cs_val) in enumerate(zip(corpus, cs)):
        py_val = encode_ref(raw, entries, max_len)
        if py_val != cs_val:
            mismatches += 1
            if mismatches <= 5:
                print(f"[MISMATCH] index {i}")
                print(f"  raw   : {hexes(raw)}")
                print(f"  python: {hexes(py_val)}")
                print(f"  csharp: {hexes(cs_val) if cs_val is not None else 'None'}")

    if mismatches:
        print(f"[FAIL] {mismatches}/{len(corpus)} strings mismatched")
        return 1

    print(f"[PASS] 100% encoder parity: {len(corpus)} strings")
    return 0


if __name__ == "__main__":
    sys.exit(main())
