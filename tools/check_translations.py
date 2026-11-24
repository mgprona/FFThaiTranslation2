"""G3 — mechanical translation QA (Phase 2 seed).

Blockers (exit 1): empty `th`, placeholder not a subset of EN, unbalanced
rich-text tags, leading/trailing whitespace that does not mirror EN.
Info (exit 0): th == en, suspiciously short th.

Exemptions live in EXEMPT_* below and must be explicit — never silent
(deliberate losses will be defined in _glossary.json during T-M1).
"""

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TRANSLATIONS = ROOT / "translations"
META = {"_glossary.json", "_non_i2.json"}

PLACEHOLDER = re.compile(r"\{\d+(?::[^}]+)?\}")
TAG = re.compile(r"</?([a-zA-Z]+)[^>]*>")

EXEMPT_PLACEHOLDER_KEYS = set()  # slug names TBD with the real glossary (T-M1)
EXEMPT_WHITESPACE_KEYS = set()


def main() -> int:
    blockers = []
    infos = []
    total = 0

    for path in sorted(TRANSLATIONS.glob("*.json")):
        if path.name in META:
            continue
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        for key, entry in data.items():
            if not isinstance(entry, dict):
                continue
            en = entry.get("en", "")
            th = entry.get("th", "")
            total += 1

            if not th.strip():
                blockers.append(f"{path.name}:{key}: empty th")
                continue

            if any(0xE000 <= ord(c) <= 0xF8FF for c in th):
                blockers.append(f"{path.name}:{key}: PUA in th (S-05)")

            en_ph = set(PLACEHOLDER.findall(en))
            th_ph = set(PLACEHOLDER.findall(th))
            if not th_ph <= en_ph and key not in EXEMPT_PLACEHOLDER_KEYS:
                blockers.append(
                    f"{path.name}:{key}: placeholder mismatch {sorted(th_ph)} not in {sorted(en_ph)}"
                )
            elif th_ph < en_ph and key not in EXEMPT_PLACEHOLDER_KEYS:
                infos.append(
                    f"{path.name}:{key}: dropped placeholder {sorted(en_ph - th_ph)}"
                )

            if _tag_balance(en) != _tag_balance(th):
                blockers.append(
                    f"{path.name}:{key}: tag balance differs (en={_tag_balance(en)}, th={_tag_balance(th)})"
                )

            if key not in EXEMPT_WHITESPACE_KEYS and (
                en != en.strip() or th != th.strip()
            ):
                if _edge(en) != _edge(th):
                    blockers.append(
                        f"{path.name}:{key}: whitespace mismatch en={_edge(en)!r} th={_edge(th)!r}"
                    )

            if en == th:
                infos.append(f"{path.name}:{key}: th == en")
            elif len(en) >= 60 and len(th) < 0.40 * len(en):
                infos.append(f"{path.name}:{key}: short th ({len(th)}/{len(en)})")

    if blockers:
        print(f"[G3] BLOCKERS ({len(blockers)}):")
        for b in blockers[:30]:
            print("  " + b)
        return 1

    print(f"[G3] blockers=0 across {total} entries")
    if infos:
        print(f"[G3] info items ({len(infos)}) — triage:")
        for i in infos[:20]:
            print("  " + i)
    return 0


def _tag_balance(text: str) -> tuple:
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


def _edge(text: str) -> tuple:
    return (text[: len(text) - len(text.lstrip())], text[len(text.rstrip()) :])


if __name__ == "__main__":
    sys.exit(main())
