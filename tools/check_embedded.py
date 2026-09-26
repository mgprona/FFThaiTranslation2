# G-03 (B-85): fail build when an embedded resource is missing, empty, or invalid JSON.
# Current resources (13): translations_by_key.json, _non_i2.json, cluster_map.json,
# assets/fonts/Sarabun-*-thai.ttf ×10.
import json
import sys


def main() -> int:
    bad = []
    for path in sys.argv[1:]:
        try:
            with open(path, "rb") as f:
                data = f.read()
        except OSError as e:
            bad.append(f"{path}: missing ({e.strerror})")
            continue
        if not data.strip():
            bad.append(f"{path}: empty")
            continue
        if path.endswith(".json"):
            try:
                json.loads(data.decode("utf-8-sig"))
            except (ValueError, UnicodeDecodeError) as e:
                bad.append(f"{path}: invalid json ({e})")
        if path.endswith(".ttf"):
            if data[:4] not in (b"\x00\x01\x00\x00", b"OTTO", b"true", b"ttcf"):
                bad.append(f"{path}: invalid sfnt magic {data[:4]!r}")

    if not sys.argv[1:]:
        bad.append("no resource paths given")

    if bad:
        print("[G-03] build completeness FAILED:")
        for b in bad:
            print("  " + b)
        return 1

    print(f"[G-03] build completeness OK ({len(sys.argv) - 1} resource(s))")
    return 0


if __name__ == "__main__":
    sys.exit(main())
