"""G5′ — runtime smoke log checker (QA_GATES §3).

อ่าน MelonLoader Latest.log ของรอบ smoke แล้วตรวจ (ความหมายใหม่หลัง cluster overhaul):
- required lines: asset registry (10 ฟอนต์), fallback, weight tables, encoder
  `encoded groups ... unmapped: 0`, I2/LANG/PREF/OK — ตัวเลขเทียบกับข้อมูลจริง
  ในเรโป (ไม่ hardcode)
- forbidden patterns (นับเฉพาะบรรทัดของม็อด)
- flood guard: บรรทัด normalize แล้วซ้ำ >= FLOOD_THRESHOLD = แดง (regression ของ crash 2026-09-20
  ที่ TMP setter เรียกซ้ำไม่จำกัด)

Usage:
    python -X utf8 tools/check_runtime_log.py [--log PATH]
    python -X utf8 tools/check_runtime_log.py --self-test

Exit: 0 = ผ่าน, 1 = แดง, 2 = ใช้ผิด/ไม่พบ log
"""

import argparse
import json
import re
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TRANSLATIONS = ROOT / "translations"
NON_I2 = TRANSLATIONS / "_non_i2.json"
FONTS = ROOT / "assets" / "fonts"
EVIDENCE_DIR = ROOT / "dump" / "gates"
DEFAULT_LOG = Path(
    r"C:\Program Files (x86)\Steam\steamapps\common\Farthest Frontier"
    r"\Farthest Frontier (Mono)\MelonLoader\Latest.log"
)

SESSION_MARKER = "FF Thai Translation 2 v"
MOD_TAG = "[FF_Thai_Translation_2]"
FLOOD_THRESHOLD = 100
TIMESTAMP_RE = re.compile(r"^\[\d\d:\d\d:\d\d\.\d+\] ")

FORBIDDEN_ANYWHERE = [
    "LOCALIZATION TAG NOT FOUND",
    "not ready after 30s",
    "[I2] Required types not found",
    "[I2] No source available",
    "[FONT] No Thai font available",
    "[CMP] cluster_map.json not found",
    "[CMP] cluster_map.json invalid",
]
MOD_EXCEPTION_RE = re.compile(r"Exception|\[ERROR\]|at FFThaiTranslation2\.")


def expected_fonts():
    return len(sorted(FONTS.glob("Sarabun-*-thai.ttf")))


def expected_counts():
    by_key = 0
    for path in sorted(TRANSLATIONS.glob("*.json")):
        if path.name.startswith("_"):
            continue
        data = json.loads(path.read_text(encoding="utf-8"))
        by_key += sum(1 for e in data.values() if isinstance(e, dict) and e.get("th"))
    non_i2 = (
        len(json.loads(NON_I2.read_text(encoding="utf-8"))) if NON_I2.exists() else 0
    )
    return by_key, non_i2


def session_slice(lines):
    start = 0
    for i, line in enumerate(lines):
        if SESSION_MARKER in line:
            start = i
    return lines[start:]


def evaluate(lines, by_key_expected, non_i2_expected, fonts_expected):
    session = session_slice(lines)
    reasons = []

    def find(pattern):
        for line in session:
            m = re.search(pattern, line)
            if m:
                return m
        return None

    m = find(r"\[FONT\] Thai assets ready: (\d+)")
    if not m:
        reasons.append("missing: [FONT] Thai assets ready: {n}")
    elif int(m.group(1)) != fonts_expected:
        reasons.append(
            f"[FONT] Thai assets ready {m.group(1)} != embedded {fonts_expected}"
        )

    m = find(r"\[FONT\] Thai fallback added to (\d+) TMP fonts")
    if not m or int(m.group(1)) <= 0:
        reasons.append("missing/invalid: [FONT] Thai fallback added to {n>0} TMP fonts")

    m = find(r"\[FONT\] weight tables updated on (\d+) TMP fonts")
    if not m or int(m.group(1)) <= 0:
        reasons.append(
            "missing/invalid: [FONT] weight tables updated on {n>0} TMP fonts"
        )

    m = find(r"\[CMP\] encoded groups: (\d+) \| unmapped: (\d+)")
    if not m:
        reasons.append("missing: [CMP] encoded groups: {x} | unmapped: {y}")
    elif int(m.group(2)) != 0:
        reasons.append(f"[CMP] unmapped {m.group(2)} != 0")

    m = find(
        r"\[I2\] TOTAL by-key (\d+) \| fallback (\d+) \| expanded (\d+) \| errors (\d+)"
    )
    if not m:
        reasons.append("missing: [I2] TOTAL by-key ...")
    else:
        if int(m.group(1)) != by_key_expected:
            reasons.append(
                f"[I2] TOTAL by-key {m.group(1)} != embedded {by_key_expected}"
            )
        if int(m.group(4)) != 0:
            reasons.append(f"[I2] errors {m.group(4)} != 0")

    if not any("[LANG] Thai toggle added" in l for l in session):
        reasons.append("missing: [LANG] Thai toggle added")

    if not any(
        "[PREF] Applied saved language" in l or "[PREF] Last language:" in l
        for l in session
    ):
        reasons.append("missing: [PREF] Applied saved language / Last language")

    m = find(r"\[OK\] (\d+) by-key \+ (\d+) non-I2 translations")
    if not m:
        reasons.append("missing: [OK] {n} by-key + {m} non-I2 translations")
    else:
        if int(m.group(1)) != by_key_expected:
            reasons.append(f"[OK] by-key {m.group(1)} != embedded {by_key_expected}")
        if int(m.group(2)) != non_i2_expected:
            reasons.append(f"[OK] non-I2 {m.group(2)} != embedded {non_i2_expected}")

    for token in FORBIDDEN_ANYWHERE:
        if any(token in l for l in session):
            reasons.append(f"forbidden: {token}")

    for line in session:
        if (MOD_TAG in line and MOD_EXCEPTION_RE.search(line)) or "at FFThaiTranslation2." in line:
            reasons.append(f"forbidden in mod line: {line.strip()[:160]}")
            break

    counts = {}
    order = []
    for line in session:
        key = TIMESTAMP_RE.sub("", line).rstrip()
        if not key:
            continue
        if key not in counts:
            counts[key] = 0
            order.append(key)
        counts[key] += 1
    floods = [(k, counts[k]) for k in order if counts[k] >= FLOOD_THRESHOLD]
    for key, n in floods[:3]:
        reasons.append(f"line flood x{n}: {key[:120]}")

    return (not reasons), reasons


def run_self_test():
    by_key, non_i2 = expected_counts()
    fonts = expected_fonts()
    if fonts == 0:
        print("[G5-selftest] FAIL no fonts in assets/fonts/")
        return False
    good = [
        "[12:00:00.000] [FF_Thai_Translation_2] FF Thai Translation 2 v9.9.9",
        f"[12:00:00.100] [FF_Thai_Translation_2] [FONT] Thai assets ready: {fonts}",
        "[12:00:05.000] [FF_Thai_Translation_2] [FONT] Thai fallback added to 36 TMP fonts",
        "[12:00:05.100] [FF_Thai_Translation_2] [FONT] weight tables updated on 36 TMP fonts",
        "[12:00:05.200] [FF_Thai_Translation_2] [CMP] cluster map: 3168 entries (max 3)",
        "[12:00:30.000] [FF_Thai_Translation_2] [CMP] encoded groups: 812 | unmapped: 0",
        f"[12:00:06.000] [FF_Thai_Translation_2] [I2] TOTAL by-key {by_key} | fallback 642 | expanded 0 | errors 0",
        "[12:00:07.000] [FF_Thai_Translation_2] [LANG] Thai toggle added",
        "[12:00:08.000] [FF_Thai_Translation_2] [PREF] Applied saved language: Thai",
        f"[12:00:01.000] [FF_Thai_Translation_2] [OK] {by_key} by-key + {non_i2} non-I2 translations",
    ]

    ok, reasons = evaluate(good, by_key, non_i2, fonts)
    print("[G5-selftest] fixture A (clean):", "PASS" if ok else f"FAIL {reasons}")
    if not ok:
        return False

    flood = good + [
        f"[12:01:{i % 60:02d}.000] [FF_Thai_Translation_2] [I2] x" for i in range(150)
    ]
    ok, reasons = evaluate(flood, by_key, non_i2, fonts)
    flooded = any("line flood" in r for r in reasons)
    print(
        "[G5-selftest] fixture B (flood):",
        "PASS" if (not ok and flooded) else f"FAIL {reasons}",
    )
    if ok or not flooded:
        return False

    bad = [
        "[12:00:00.000] [FF_Thai_Translation_2] FF Thai Translation 2 v9.9.9",
        f"[12:00:00.100] [FF_Thai_Translation_2] [FONT] Thai assets ready: {fonts - 1}",
        "[12:00:01.000] [FF_Thai_Translation_2] [I2] Required types not found",
        "[12:00:05.000] [FF_Thai_Translation_2] [FONT] Thai fallback added to 36 TMP fonts",
        "[12:00:05.100] [FF_Thai_Translation_2] [FONT] weight tables updated on 36 TMP fonts",
        "[12:00:30.000] [FF_Thai_Translation_2] [CMP] encoded groups: 12 | unmapped: 3",
        f"[12:00:06.000] [FF_Thai_Translation_2] [I2] TOTAL by-key {by_key} | fallback 0 | expanded 0 | errors 0",
        f"[12:00:06.500] [FF_Thai_Translation_2] [OK] {by_key} by-key + {non_i2} non-I2 translations",
        "[12:00:07.000] [FF_Thai_Translation_2] [PREF] Last language: Thai",
    ]
    ok, reasons = evaluate(bad, by_key, non_i2, fonts)
    checks = {
        "missing [LANG]": any("[LANG] Thai toggle added" in r for r in reasons),
        "forbidden": any("Required types not found" in r for r in reasons),
        "asset count": any("Thai assets ready" in r for r in reasons),
        "unmapped != 0": any("unmapped 3 != 0" in r for r in reasons),
    }
    print(
        "[G5-selftest] fixture C (missing+forbidden+unmapped):",
        "PASS" if (not ok and all(checks.values())) else f"FAIL {reasons}",
    )
    if ok or not all(checks.values()):
        return False

    bare_trace = list(good) + ["  at FFThaiTranslation2.Patches.TmpTextPatch.Postfix()"]
    ok_trace, reasons_trace = evaluate(bare_trace, by_key, non_i2, fonts)
    trace_caught = (not ok_trace) and any("forbidden in mod line" in r for r in reasons_trace)
    print(
        "[G5-selftest] fixture D (bare mod stack trace):",
        "PASS" if trace_caught else f"FAIL {reasons_trace}",
    )
    return trace_caught


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--log", type=Path, default=DEFAULT_LOG)
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()

    if args.self_test:
        sys.exit(0 if run_self_test() else 1)

    fonts = expected_fonts()
    if fonts == 0:
        print("[G5] no fonts in assets/fonts/ — repo incomplete")
        sys.exit(2)

    if not args.log.exists():
        print(f"[G5] log not found: {args.log}")
        sys.exit(2)

    by_key, non_i2 = expected_counts()
    text = args.log.read_text(encoding="utf-8", errors="replace")
    ok, reasons = evaluate(text.splitlines(), by_key, non_i2, fonts)

    print(f"[G5] log: {args.log}")
    print(f"[G5] embedded expected: fonts {fonts} | by-key {by_key} | non-I2 {non_i2}")
    if ok:
        print(
            "[G5] PASS — required lines present, no forbidden patterns, no line flood"
        )
    else:
        print("[G5] FAIL")
        for r in reasons:
            print("  - " + r)

    ts = datetime.now().strftime("%Y%m%d-%H%M%S")
    out_dir = EVIDENCE_DIR / f"{ts}-g5"
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "g5_result.json").write_text(
        json.dumps(
            {
                "log": str(args.log),
                "log_mtime": datetime.fromtimestamp(
                    args.log.stat().st_mtime
                ).isoformat(),
                "fonts_expected": fonts,
                "by_key_expected": by_key,
                "non_i2_expected": non_i2,
                "pass": ok,
                "reasons": reasons,
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    print(f"[G5] evidence: {out_dir / 'g5_result.json'}")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
