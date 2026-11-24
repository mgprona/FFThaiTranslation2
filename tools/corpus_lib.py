"""Shared helpers for translation corpus loading and cluster encoding."""

import json
from pathlib import Path


def load_translation_texts(translations_dir: Path) -> list[str]:
    """Load all non-empty TH strings from category *.json and _non_i2.json (skipping _glossary.json)."""
    texts = []
    if not translations_dir.exists():
        return texts
    for path in sorted(translations_dir.glob("*.json")):
        if path.name.startswith("_") and path.name != "_non_i2.json":
            continue
        data = json.loads(path.read_text(encoding="utf-8"))
        if path.name == "_non_i2.json":
            texts.extend(v for v in data.values() if isinstance(v, str) and v)
        else:
            texts.extend(
                v.get("th", "")
                for v in data.values()
                if isinstance(v, dict) and isinstance(v.get("th"), str) and v.get("th")
            )
    return texts


def encode_clusters(text: str, entries: dict[str, str], max_len: int) -> str:
    """Longest-match encode: matched cluster -> PUA char, everything else verbatim."""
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
