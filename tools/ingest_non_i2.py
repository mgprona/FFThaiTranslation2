"""Non-I2 dictionary pipeline (T-M5) — standalone, Mod#2-only sources

`translations/_non_i2.json` เป็น canonical source of truth (commit ลง git) — เครื่องมือนี้ไม่แตะ repo ของ mod #1

โหมด:
  --worklist PATH : คำนวณ EN keys (จากไฟล์ปัจจุบัน + runtime log terms) → resolve จาก
                    glossary/canonical/keyboard/กฎพหูพจน์-ระดับ-Tier/จุดคู่ → เขียน worklist ของคำที่ยังไม่มีคำแปล
                    พร้อม rewrite _non_i2.json ให้เหลือเฉพาะรายการที่ resolve ได้จาก Mod#2 (ตัด fallback เก่าทิ้ง)
  --merge PATH    : รวมผลแปล blind {en: th} เข้า _non_i2.json (validate: ว่าง/PUA/NFC/placeholder/key length)
  --check         : sweep guard บนไฟล์จริง — self-map (ยกเว้นคีย์บอร์ด), glossary drift, I2 drift,
                    PUA/NFC/placeholder/empty; I2 ที่ตรงกันเป๊ะ = info, คู่ที่แยกบริบทโดยเจตนา = WARN
  --self-test     : ทดสอบ check_entries ด้วย fixture ในตัว (ไม่แตะไฟล์จริง)

Usage:
    python -X utf8 tools/ingest_non_i2.py --worklist dump/non_i2_worklist.json
    python -X utf8 tools/ingest_non_i2.py --merge dump/translate/non_i2_batch_01_th.json
    python -X utf8 tools/ingest_non_i2.py --check
    python -X utf8 tools/ingest_non_i2.py --self-test
"""

import argparse
import json
import re
import sys
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
NON_I2 = ROOT / "translations" / "_non_i2.json"
GLOSSARY = ROOT / "translations" / "_glossary.json"
TRANSLATIONS_DIR = ROOT / "translations"

# Runtime non-I2 terms captured from MelonLoader Latest.log ([EN?] dump / TownOverview)
RUNTIME_LOG_TERMS = [
    "Active Diseases",
    "Alt",
    "Backspace",
    "Basic Needs:",
    "Center Camera on Village:",
    "Community",
    "Community Health",
    "Constructs:",
    "Control Group 1:",
    "Control Group 2:",
    "Control Group 3:",
    "Control Group 4:",
    "Control Group 5:",
    "Control Group 6:",
    "Control Group 7:",
    "Control Group 8:",
    "Control Group 9:",
    "Cost:",
    "Credits",
    "Ctrl",
    "Ctrl+Alt",
    "Defensive Stance:",
    "Delete",
    "Delete Building:",
    "Disable All",
    "Disabled",
    "Disease Risks",
    "Display Dynamic Keybinds",
    "DoubleQuote",
    "Enable 5x Game Speed",
    "Enable All",
    "Enable Detailed Building Widgets",
    "Enable Detailed Unit Widgets",
    "Equals",
    "Gained This Year:",
    "Game Guide",
    "Hold Position:",
    "Increase Game Speed:",
    "Ingredient For:",
    "Lost This Year:",
    "Medium",
    "Minus",
    "Monthly Change:",
    "Move Camera Backward:",
    "Move Camera Forward:",
    "Move Camera Left:",
    "Move Camera Right:",
    "None",
    "Offensive Stance:",
    "Overall Happiness:",
    "PageDown",
    "PageUp",
    "Pause Game:",
    "Period",
    "Produced By:",
    "Quote",
    "Rally Stance:",
    "Reduce Game Speed:",
    "Requirements:",
    "Restore Camera Position 1:",
    "Restore Camera Position 2:",
    "Restore Camera Position 3:",
    "Restore Camera Position 4:",
    "Restore Camera Position 5:",
    "Restore Camera Position 6:",
    "Restore Camera Position 7:",
    "Restore Camera Position 8:",
    "Restore Camera Position 9:",
    "RightBracket",
    "Rotate Building:",
    "Rotate Camera Left:",
    "Rotate Camera Right:",
    "Save Camera Position 1:",
    "Save Camera Position 2:",
    "Save Camera Position 3:",
    "Save Camera Position 4:",
    "Save Camera Position 5:",
    "Save Camera Position 6:",
    "Save Camera Position 7:",
    "Save Camera Position 8:",
    "Save Camera Position 9:",
    "Select All Military Units:",
    "Select Archer Units:",
    "Select Cavalry Units:",
    "Select Infantry Units:",
    "Semicolon",
    "Set Control Group 1:",
    "Set Control Group 2:",
    "Set Control Group 3:",
    "Set Control Group 4:",
    "Set Control Group 5:",
    "Set Control Group 6:",
    "Set Control Group 7:",
    "Set Control Group 8:",
    "Set Control Group 9:",
    "Settlement Status",
    "Show Dropped Item Widgets:",
    "Slash",
    "Space",
    "Tab",
    "Time Management:",
    "Toggle Achievements Menu:",
    "Toggle Build Mode:",
    "Toggle Building Manager:",
    "Toggle Building Menu:",
    "Toggle Building Widgets:",
    "Toggle Clear Mode:",
    "Toggle Crop Summary:",
    "Toggle Desirability:",
    "Toggle Dropped Item Widgets:",
    "Toggle Explore Flag:",
    "Toggle FPS:",
    "Toggle Fertility:",
    "Toggle Flatten Mode:",
    "Toggle Harvest Mode:",
    "Toggle Military Companies Menu:",
    "Toggle Policy Menu:",
    "Toggle Profession Menu:",
    "Toggle Resource Widgets:",
    "Toggle Resources Menu:",
    "Toggle Road Mode:",
    "Toggle Tech Tree:",
    "Toggle UI:",
    "Toggle Unit Widgets:",
    "Toggle Water:",
    "Town Center",
    "Transport Wagon",
    "Unlimited",
    "Upgrade",
    "Used By:",
    "Very High",
    "Villager Needs",
    "Zoom Camera In:",
    "Zoom Camera Out:",
    "bedridden.",
    "months",
    "sick.",
    "villager(s) are",
    "villager(s) suffer from",
]

KEYBOARD_KEYS = {
    "Alt": "Alt",
    "Backspace": "Backspace",
    "Ctrl": "Ctrl",
    "Ctrl+Alt": "Ctrl+Alt",
    "Delete": "Delete",
    "DoubleQuote": "DoubleQuote",
    "Equals": "Equals",
    "Esc": "Esc",
    "LeftBracket": "LeftBracket",
    "Minus": "Minus",
    "None": "ไม่มี",
    "PageDown": "PageDown",
    "PageUp": "PageUp",
    "Period": "Period",
    "Quote": "Quote",
    "RightBracket": "RightBracket",
    "Semicolon": "Semicolon",
    "Shift": "Shift",
    "Slash": "Slash",
    "Space": "Space",
    "Tab": "Tab",
}

# การตัดสินของ Mod#2 (ไม่ใช่การคัดจาก mod #1) — คงไว้เป็น override เฉพาะกรณีที่ lexicon ไม่ครอบคลุม
EXPLICIT_OVERRIDES = {
    "Knowledge Tome": "ตำราความรู้",
    "Knowledge Tomes": "ตำราความรู้",
    "Wall": "กำแพง",
    "Fieldstone Wall": "กำแพงหิน",
    "Gold Deposit": "แหล่งทอง",
    "Gold Ore Deposit": "แหล่งแร่ทอง",
    "Iron Deposit": "แหล่งเหล็ก",
    "Coal Deposit": "แหล่งถ่านหิน",
    "Clay Deposit": "แหล่งดินเหนียว",
    "Sand Deposit": "แหล่งทราย",
    "Stone Deposit": "แหล่งหิน",
    "Preserved Veg": "ผักถนอมอาหาร",
    "Preserve": "ถนอมอาหาร",
    "Preserved": "ถนอมอาหารแล้ว",
    "Simple Weapon": "อาวุธพื้นฐาน",
    "Simple Weapons": "อาวุธพื้นฐาน",
    "Cooper Building": "โรงทำถัง",
    "Palisade": "ไม้ระเนียด",
    "No Workers": "ไม่มีแรงงาน",
    "Workers Needed": "ต้องการแรงงาน",
    "Months of Food": "อาหารพอกิน (เดือน)",
    "Woodcutter": "คนผ่าฟืน",
    "Tile": "ช่องตาราง",
    "Tunic": "เสื้อทูนิก",
    "Tunics": "เสื้อทูนิก",
    "Root": "รากสมุนไพร",
    "Roots": "รากสมุนไพร",
    "Rotting": "กำลังเน่าเสีย",
    "Spoilage": "การเน่าเสีย",
    "Starving": "กำลังอดอาหาร",
    "Frozen": "หนาวจัด",
    "Dehydrated": "ขาดน้ำ",
    "Employed": "มีงานทำ",
    "Unemployed": "ว่างงาน",
    "Homeless": "ไร้ที่อยู่อาศัย",
    "Injured": "ได้รับบาดเจ็บ",
    "Sick": "ล้มป่วย",
    "Villager": "ชาวบ้าน",
    "Villagers": "ชาวบ้าน",
    "Laborer": "กรรมกร",
    "Laborers": "กรรมกร",
    "Builder": "ช่างก่อสร้าง",
    "Builders": "ช่างก่อสร้าง",
    "Farmer": "เกษตรกร",
    "Farmers": "เกษตรกร",
    "Hunter": "นายพราน",
    "Hunters": "นายพราน",
    "Fisherman": "ชาวประมง",
    "Fishermen": "ชาวประมง",
    "Forager": "คนเก็บของป่า",
    "Foragers": "คนเก็บของป่า",
    "Mining": "การทำเหมือง",
    "Farming": "การเพาะปลูก",
    "Foraging": "การเก็บของป่า",
    "Hunting": "การล่าสัตว์",
    "Fishing": "การทำประมง",
    "Trading": "การค้าขาย",
    "villager(s) are": "ชาวบ้าน",
    "sick.": "ป่วย",
    "bedridden.": "นอนติดเตียง",
    "villager(s) suffer from": "ชาวบ้านป่วยเป็น",
    "Active Diseases": "โรคที่กำลังระบาด",
    "Disease Risks": "ความเสี่ยงโรค",
    "months": "เดือน",
}

PLACEHOLDER = re.compile(r"\{\d+(?::[^}]+)?\}")

# คู่ที่ EN ตรงกับ term I2 แต่เจตนาใช้คำต่าง (คนละบริบท) — ตรวจเมื่อ 2026-09-20:
#   Production: non-I2 ใช้ "การผลิต" (ป้าย UI ทั่วไป), I2 ใช้ "ฝ่ายผลิต"
#   Trader: non-I2 ใช้ "พ่อค้าเร่" (พ่อค้าที่เดินทาง), I2 ใช้ "เจ้าหน้าที่การค้า" (อาชีพ)
#   Controls (2026-09-26): non-I2 ใช้ "ปุ่มควบคุม" (ป้ายคีย์ลัดบนจอ), I2 ใช้ "การควบคุม" (แท็บ Settings/Game Guide)
I2_MISMATCH_ALLOWLIST = {"Production", "Trader", "Controls"}


def entry_errors(en, th):
    errors = []
    if not th.strip():
        errors.append("empty")
    if any(0xE000 <= ord(c) <= 0xF8FF for c in th):
        errors.append("PUA")
    if unicodedata.normalize("NFC", th) != th or "\u0e4d\u0e32" in th:
        errors.append("not NFC")
    if not set(PLACEHOLDER.findall(th)) <= set(PLACEHOLDER.findall(en)):
        errors.append("placeholder mismatch")
    if len(en) >= 64:
        errors.append("key too long")
    return errors


def check_entries(entries, vocab, proper, canonical):
    errors, warnings = [], []
    glossary = {**vocab, **proper}
    for en, raw in entries.items():
        raw = str(raw)
        for e in entry_errors(en, raw):
            errors.append(f"{en!r}: {e}")
        th = normalize(raw)
        if en == th and en not in KEYBOARD_KEYS:
            errors.append(f"{en!r}: self-map (ไม่ใช่คีย์บอร์ด)")
        if en in glossary and glossary[en] != th:
            errors.append(f"{en!r}: glossary drift (glossary={glossary[en]!r})")
        if en in canonical and canonical[en] != th:
            if en in KEYBOARD_KEYS or en in I2_MISMATCH_ALLOWLIST:
                warnings.append(
                    f"{en!r}: I2 split (known) non-I2={th!r} i2={canonical[en]!r}"
                )
            else:
                errors.append(f"{en!r}: I2 drift (i2={canonical[en]!r})")
    return errors, warnings


def do_check() -> int:
    entries = json.loads(NON_I2.read_text(encoding="utf-8"))
    vocab, proper, canonical = load_mod2_sources()
    errors, warnings = check_entries(entries, vocab, proper, canonical)
    overlap = sum(
        1 for en, th in entries.items() if canonical.get(en) == normalize(str(th))
    )
    print(f"[non-I2] entries={len(entries)} | I2-identical overlap={overlap} (info)")
    for w in warnings:
        print("  WARN " + w)
    if errors:
        print(f"[non-I2] FAIL ({len(errors)}):")
        for e in errors[:20]:
            print("  " + e)
        return 1
    print("[non-I2] PASS — no empty/PUA/NFC/placeholder/self-map/drift issues")
    return 0


def run_self_test() -> bool:
    vocab = {"Villager": "ชาวบ้าน"}
    proper = {}
    canonical = {"Shelter": "ที่พัก", "Production": "ฝ่ายผลิต"}
    cases = [
        ("good", {"Copper Sword": "ดาบทองแดง"}, 0, 0),
        ("self-map", {"Foo": "Foo"}, 1, 0),
        ("keyboard self-map", {"PageUp": "PageUp"}, 0, 0),
        ("glossary drift", {"Villager": "ผิด"}, 1, 0),
        ("I2 drift", {"Shelter": "อื่น"}, 1, 0),
        ("I2 allowlist split", {"Production": "การผลิต"}, 0, 1),
        ("PUA", {"X": "ก\uf701"}, 1, 0),
        ("placeholder extra", {"Give": "ให้ {0}"}, 1, 0),
        ("NFC", {"Y": "ก\u0e4d\u0e32"}, 1, 0),
    ]
    all_ok = True
    for name, entries, want_err, want_warn in cases:
        errors, warnings = check_entries(entries, vocab, proper, canonical)
        ok = len(errors) == want_err and len(warnings) == want_warn
        print(
            f"[non-I2-selftest] {name}: {'PASS' if ok else f'FAIL errors={errors} warnings={warnings}'}"
        )
        all_ok &= ok
    return all_ok


def load_mod2_sources():
    glossary = json.loads(GLOSSARY.read_text(encoding="utf-8"))
    vocab = {e["en"]: e["th"] for e in glossary.get("vocabulary", [])}
    proper = {e["en"]: e["th"] for e in glossary.get("proper_nouns", [])}
    canonical = {}
    for p in sorted(TRANSLATIONS_DIR.glob("*.json")):
        if p.name.startswith("_"):
            continue
        data = json.loads(p.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            continue
        for k, v in data.items():
            if isinstance(v, dict):
                en, th = v.get("en", "").strip(), v.get("th", "").strip()
                if en and th and en not in canonical:
                    canonical[en] = th
    return vocab, proper, canonical


def make_resolver(vocab, proper, canonical):
    def resolve(en):
        if en in EXPLICIT_OVERRIDES:
            return EXPLICIT_OVERRIDES[en]
        if en in KEYBOARD_KEYS:
            return KEYBOARD_KEYS[en]
        if en in vocab:
            return vocab[en]
        if en in proper:
            return proper[en]
        if en in canonical:
            return canonical[en]
        if en.endswith(":"):
            base = resolve(en[:-1].strip())
            if base:
                return base + ":"
        m = re.match(r"^(.*?)\s+Tier\s+(\d+)$", en)
        if m:
            base = resolve(m.group(1))
            if base:
                return f"{base}ระดับ {m.group(2)}"
        for suffix, repl in (("ies", "y"), ("es", ""), ("s", "")):
            if en.endswith(suffix):
                base = resolve(en[: -len(suffix)] + repl)
                if base:
                    return base
        return None

    return resolve


def normalize(th):
    th = unicodedata.normalize("NFC", th)
    return th.replace("\u0e4d\u0e32", "\u0e33")


DEFAULT_LOG = Path(
    r"C:\Program Files (x86)\Steam\steamapps\common\Farthest Frontier"
    r"\Farthest Frontier (Mono)\MelonLoader\Latest.log"
)
_EN_Q_RE = re.compile(r"\[EN\?\]\s+(.+)$")
_NOISE_RES = (
    re.compile(r"^\d+x\d+$"),
    re.compile(r"^\d+%\s*\(.*\)$"),
    re.compile(r"^\d+x\s+MSAA$"),
    re.compile(r"^\d{1,2}:\d{2}\s*(?:AM|PM)$"),
    re.compile(r"^v\d+\.\d+"),
    re.compile(r"^[0-9A-Fa-f]{8,}$"),
)


def extract_en_questions(log_path: Path, existing: dict) -> list[str]:
    if not log_path.exists():
        return []
    seen, out = set(), []
    for line in log_path.read_text(encoding="utf-8", errors="replace").splitlines():
        m = _EN_Q_RE.search(line)
        if not m:
            continue
        text = m.group(1).strip()
        if not text or len(text) >= 64 or text in existing or text in seen:
            continue
        if any(rx.match(text) for rx in _NOISE_RES):
            continue
        seen.add(text)
        out.append(text)
    return out


def do_worklist(path: Path, log_terms: list[str] | None = None) -> int:
    current = json.loads(NON_I2.read_text(encoding="utf-8"))
    vocab, proper, canonical = load_mod2_sources()
    resolve = make_resolver(vocab, proper, canonical)

    keys = sorted(set(current.keys()) | set(RUNTIME_LOG_TERMS) | set(log_terms or ()))
    kept, unresolved = {}, []
    for k in keys:
        if len(k) >= 64 or not k.strip():
            continue
        th = resolve(k)
        if th is not None:
            kept[k] = normalize(th)
        elif isinstance(current.get(k), str) and current[k].strip():
            kept[k] = normalize(current[k])
        else:
            unresolved.append(k)

    NON_I2.write_text(
        json.dumps(kept, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(
            {"count": len(unresolved), "entries": {k: k for k in unresolved}},
            ensure_ascii=False,
            indent=1,
        )
        + "\n",
        encoding="utf-8",
    )
    print(f"[OK] resolved {len(kept)} | worklist {len(unresolved)} -> {path}")
    print(f"[OK] _non_i2.json rewritten (Mod#2-only) = {len(kept)} entries")
    return 0


def do_merge(path: Path) -> int:
    payload = json.loads(path.read_text(encoding="utf-8"))
    entries = payload.get("entries", payload)
    current = json.loads(NON_I2.read_text(encoding="utf-8"))
    errors, added = [], 0
    for en, th in entries.items():
        th = normalize(str(th))
        errs = entry_errors(en, th)
        if errs:
            errors.append(f"{en!r}: {', '.join(errs)}")
            continue
        current[en] = th
        added += 1
    if errors:
        print(f"[FAIL] merge issues ({len(errors)}):")
        for e in errors[:20]:
            print("  " + e)
        return 1
    NON_I2.write_text(
        json.dumps(current, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    print(f"[OK] merged {added} entries | _non_i2.json = {len(current)} entries")
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--worklist", type=Path, default=None)
    ap.add_argument("--merge", type=Path, default=None)
    ap.add_argument("--from-log", nargs="?", const=DEFAULT_LOG, type=Path, default=None)
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()
    if args.self_test:
        return 0 if run_self_test() else 1
    if args.check:
        return do_check()
    log_terms = []
    if args.from_log is not None:
        if not args.from_log.exists():
            print(f"[FAIL] log not found: {args.from_log}")
            return 2
        current = json.loads(NON_I2.read_text(encoding="utf-8"))
        log_terms = extract_en_questions(args.from_log, current)
        print(f"[EN?] {len(log_terms)} new candidate(s) in {args.from_log.name}")
        for t in log_terms[:30]:
            print(f"  {t!r}")
        if not args.worklist:
            return 0
    if args.worklist:
        return do_worklist(args.worklist, log_terms)
    if args.merge:
        return do_merge(args.merge)
    print("usage: --worklist PATH | --merge PATH | --from-log [PATH] | --check | --self-test")
    return 2


if __name__ == "__main__":
    sys.exit(main())
