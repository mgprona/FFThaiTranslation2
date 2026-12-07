"""เทียบ I2 term ระหว่างเกมสองเวอร์ชัน (issue #4).

รายงาน key ใหม่ / ข้อความ EN ที่เปลี่ยน (ชี้ไปยังไฟล์คำแปล + คำแปลไทยเดิมที่ต้องตรวจซ้ำ) / key ที่หาย

Usage:
    python -X utf8 tools/diff_game_terms.py [--old PATH] [--new PATH] [--translations DIR] [--out PATH]
    python -X utf8 tools/diff_game_terms.py --self-test

Exit: 0 = ผ่าน, 1 = self-test fail, 2 = ไฟล์อินพุตหาย/ผิดรูปแบบ
"""

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OLD = ROOT / "dump" / "baseline" / "i2_terms_v1.1.2a.json"
DEFAULT_NEW = ROOT / "dump" / "i2_terms.json"
DEFAULT_TRANSLATIONS = ROOT / "translations"
MAX_BASELINE_BYTES = 2_000_000


def load_terms(path: Path) -> dict[str, dict]:
    """โหลด dump I2 terms เป็น {key: {"en": str, "type": int}} (รองรับทั้งห่อ {"terms": ...} และ flat dict)."""
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"expected JSON object in {path}")
    raw = data["terms"] if isinstance(data.get("terms"), dict) else data
    out: dict[str, dict] = {}
    for key, val in raw.items():
        if isinstance(val, dict):
            out[key] = {
                "en": str(val.get("en", "") or ""),
                "type": int(val.get("type", 0) or 0),
            }
        elif isinstance(val, str):
            out[key] = {"en": val, "type": 0}
    return out


def load_translation_index(translations_dir: Path) -> dict[str, tuple[str, str]]:
    """คืน {key: (filename, th)} จาก translations/*.json (ข้าม _*.json)."""
    index: dict[str, tuple[str, str]] = {}
    if not translations_dir.exists():
        return index
    for path in sorted(translations_dir.glob("*.json")):
        if path.name.startswith("_"):
            continue
        data = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            continue
        for key, entry in data.items():
            if isinstance(entry, dict):
                th = entry.get("th", "")
                index[key] = (path.name, th if isinstance(th, str) else "")
    return index


def diff_terms(
    old_terms: dict[str, dict],
    new_terms: dict[str, dict],
    trans_index: dict[str, tuple[str, str]],
) -> dict[str, list[dict]]:
    """เทียบ old_terms กับ new_terms และแนบไฟล์/คำแปลไทยสำหรับ key ที่ EN เปลี่ยนหรือหาย."""
    old_keys = set(old_terms)
    new_keys = set(new_terms)

    added = [
        {
            "key": k,
            "en": new_terms[k].get("en", ""),
            "type": int(new_terms[k].get("type", 0)),
        }
        for k in sorted(new_keys - old_keys)
    ]

    changed = []
    for k in sorted(old_keys & new_keys):
        old_en = old_terms[k].get("en", "")
        new_en = new_terms[k].get("en", "")
        if old_en != new_en:
            file_name, th = trans_index.get(k, (None, ""))
            changed.append(
                {
                    "key": k,
                    "old_en": old_en,
                    "new_en": new_en,
                    "file": file_name,
                    "th": th,
                }
            )

    removed = []
    for k in sorted(old_keys - new_keys):
        file_name, th = trans_index.get(k, (None, ""))
        removed.append(
            {
                "key": k,
                "old_en": old_terms[k].get("en", ""),
                "file": file_name,
                "th": th,
            }
        )

    return {"added": added, "changed": changed, "removed": removed}


def _clip(text: str, limit: int = 80) -> str:
    one_line = " ".join(text.split())
    return one_line if len(one_line) <= limit else one_line[: limit - 1] + "…"


def print_summary(result: dict[str, list[dict]], old_label: str, new_label: str) -> None:
    added, changed, removed = result["added"], result["changed"], result["removed"]
    print(f"[DIFF] {old_label} -> {new_label}")
    print(f"  added: {len(added)} | changed EN: {len(changed)} | removed: {len(removed)}")

    if changed:
        print("\n[CHANGED EN — review Thai translations]")
        for item in changed[:50]:
            loc = item["file"] or "(untranslated)"
            print(f"  - {item['key']} [{loc}]")
            print(f"      old: {_clip(item['old_en'])}")
            print(f"      new: {_clip(item['new_en'])}")
            if item["th"]:
                print(f"      th : {_clip(item['th'])}")
        if len(changed) > 50:
            print(f"  ... ({len(changed) - 50} more; use --out for full JSON)")

    if added:
        print(f"\n[ADDED] ({len(added)} key(s))")
        for item in added[:20]:
            print(f"  + {item['key']}: {_clip(item['en'])}")
        if len(added) > 20:
            print(f"  ... ({len(added) - 20} more)")

    if removed:
        print(f"\n[REMOVED] ({len(removed)} key(s))")
        for item in removed[:20]:
            loc = item["file"] or "(untranslated)"
            print(f"  - {item['key']} [{loc}]: {_clip(item['old_en'])}")
        if len(removed) > 20:
            print(f"  ... ({len(removed) - 20} more)")


def run_self_test() -> int:
    try:
        same_input = {"K1": {"en": "Wood", "type": 0}, "K2": {"en": "Stone", "type": 0}}
        res_same = diff_terms(same_input, same_input, {})
        assert res_same == {"added": [], "changed": [], "removed": []}, f"expected empty diff, got {res_same}"

        old_syn = {
            "UI_Play": {"en": "Play", "type": 0},
            "UI_Old": {"en": "Legacy", "type": 0},
        }
        new_syn = {
            "UI_Play": {"en": "Start Game", "type": 0},
            "UI_New": {"en": "Settings", "type": 0},
        }
        trans_syn = {
            "UI_Play": ("UI.json", "เล่น"),
            "UI_Old": ("UI.json", "ดั้งเดิม"),
        }
        res_syn = diff_terms(old_syn, new_syn, trans_syn)
        assert [x["key"] for x in res_syn["added"]] == ["UI_New"], res_syn
        assert [x["key"] for x in res_syn["removed"]] == ["UI_Old"], res_syn
        assert len(res_syn["changed"]) == 1, res_syn
        chg = res_syn["changed"][0]
        assert chg["key"] == "UI_Play" and chg["file"] == "UI.json" and chg["th"] == "เล่น", chg

        assert DEFAULT_OLD.exists(), f"missing baseline: {DEFAULT_OLD}"
        size = DEFAULT_OLD.stat().st_size
        assert size <= MAX_BASELINE_BYTES, f"baseline too large: {size} > {MAX_BASELINE_BYTES}"
        base_terms = load_terms(DEFAULT_OLD)
        assert len(base_terms) >= 4000, f"unexpected baseline term count: {len(base_terms)}"
        res_base = diff_terms(base_terms, base_terms, {})
        assert res_base == {"added": [], "changed": [], "removed": []}, "baseline vs self not empty"

        print(
            f"[PASS] diff_game_terms self-test OK "
            f"(baseline={len(base_terms):,} terms, {size:,} bytes)"
        )
        return 0
    except AssertionError as e:
        print(f"[FAIL] self-test failed: {e}")
        return 1


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--old", default=str(DEFAULT_OLD))
    ap.add_argument("--new", default=str(DEFAULT_NEW))
    ap.add_argument("--translations", default=str(DEFAULT_TRANSLATIONS))
    ap.add_argument("--out", default=None)
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()

    if args.self_test:
        return run_self_test()

    old_path = Path(args.old)
    new_path = Path(args.new)
    if not old_path.exists():
        print(f"[FAIL] old terms file not found: {old_path}")
        return 2
    if not new_path.exists():
        print(f"[FAIL] new terms file not found: {new_path}")
        return 2

    try:
        old_terms = load_terms(old_path)
        new_terms = load_terms(new_path)
    except (ValueError, json.JSONDecodeError) as e:
        print(f"[FAIL] invalid terms JSON: {e}")
        return 2

    trans_index = load_translation_index(Path(args.translations))
    result = diff_terms(old_terms, new_terms, trans_index)
    print_summary(result, old_path.name, new_path.name)

    if args.out:
        out_path = Path(args.out)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"[OK] wrote {out_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
