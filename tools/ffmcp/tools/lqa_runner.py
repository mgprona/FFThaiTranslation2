"""In-game LQA runner using the FFmcp loopback bridge (no input injection).

Usage:
    python -X utf8 tools/ffmcp/tools/lqa_runner.py [--save NAME] [--strict-truncation]
    python -X utf8 tools/ffmcp/tools/lqa_runner.py --self-test
"""

import argparse
import shutil
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools" / "ffmcp" / "mcp"))
import ffmcp_server as mcp  # noqa: E402


def evaluate_lqa(body: dict, strict_truncation: bool = False) -> tuple[bool, list[str]]:
    reasons = []
    if body.get("rawThaiOnly", 0) > 0:
        reasons.append(f"unencoded Thai leaks: {body['rawThaiOnly']} ({body.get('rawSamples', [])[:3]})")
    if strict_truncation and body.get("truncatedCount", 0) > 0:
        reasons.append(f"truncated TMP_Text: {body['truncatedCount']} ({body.get('truncatedSamples', [])[:3]})")
    return (not reasons), reasons


def run_self_test() -> bool:
    ok1, r1 = evaluate_lqa({"rawThaiOnly": 0, "truncatedCount": 1}, strict_truncation=False)
    ok2, r2 = evaluate_lqa({"rawThaiOnly": 0, "truncatedCount": 1}, strict_truncation=True)
    ok3, r3 = evaluate_lqa({"rawThaiOnly": 2, "rawSamples": ["lbl: ทดสอบ"], "truncatedCount": 0}, strict_truncation=False)
    passed = ok1 and (not ok2) and (not ok3)
    print(f"[LQA-selftest] pass_non_strict={ok1} fail_strict_trunc={not ok2} fail_raw_thai={not ok3}")
    return passed


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--save", default=None, help="optional save folder/name to load first")
    ap.add_argument("--strict-truncation", action="store_true", help="fail if truncatedCount > 0")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()

    if args.self_test:
        return 0 if run_self_test() else 1

    ping = mcp.bridge("ping")
    if not ping.get("ok"):
        print(f"[FAIL] bridge ping: {ping.get('error')}")
        return 2
    print(f"[OK] bridge alive: {ping['body']}")

    if args.save is not None:
        loaded = mcp.bridge("load", args.save)
        if not loaded.get("ok"):
            print(f"[FAIL] load {args.save!r}: {loaded.get('error')}")
            return 1
        print(f"[OK] load requested: {loaded['body']}")

    state = mcp.bridge("state")
    if state.get("ok"):
        print(f"[OK] state: {state['body']}")

    lqa = mcp.bridge("lqa")
    if not lqa.get("ok"):
        print(f"[FAIL] lqa verb: {lqa.get('error')}")
        return 1
    body = lqa["body"]
    print(f"[LQA] language={body.get('language')} active={body.get('activeTexts')} "
          f"thai={body.get('thaiTexts')} pua={body.get('puaEncodedTexts')} "
          f"rawOnly={body.get('rawThaiOnly')} truncated={body.get('truncatedCount')}")

    shot = mcp.bridge("screenshot")
    if shot.get("ok") and shot["body"].get("path"):
        out_dir = ROOT / "dump" / "lqa"
        out_dir.mkdir(parents=True, exist_ok=True)
        ts = datetime.now().strftime("%Y%m%d-%H%M%S")
        dest = out_dir / f"{ts}_screen.png"
        shutil.copy2(shot["body"]["path"], dest)
        print(f"[OK] screenshot -> {dest.relative_to(ROOT)}")

    ok, reasons = evaluate_lqa(body, args.strict_truncation)
    if not ok:
        print("[FAIL] LQA issues:")
        for r in reasons:
            print("  - " + r)
        return 1
    print("[PASS] In-game LQA clean")
    return 0


if __name__ == "__main__":
    sys.exit(main())
