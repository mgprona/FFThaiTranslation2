"""G6 — release gate (RELEASE_PLAN §3): G1–G4′ + deploy hash + version 3 จุด + workshop assets.

Gates: G1 build/13-resource completeness, G2′ encoder parity + cluster parity,
G3 translations/glossary, G4′ font collisions (ทุกน้ำหนัก)

หมายเหตุ: deploy hash = เทียบ bin ปัจจุบันกับ DLL ใน Mods — ต้อง build แล้ว deploy ก่อนรันเสมอ
(SDK ฝัง git commit ใน InformationalVersion → hash เปลี่ยนทุกครั้งที่ HEAD เปลี่ยน)

Usage:
    python -X utf8 tools/release_check.py [--mods-dir PATH] [--build-output PATH] [--skip-assets]
    python -X utf8 tools/release_check.py --self-test

--skip-assets : dry-run ก่อน Phase 6 (จะพิมพ์เตือนชัดว่าข้อ 7 ไม่ได้ตรวจ)
Exit: 0 = ผ่าน, 1 = แดง, 2 = ใช้ผิด (เช่น DLL ไม่มี)
"""

import argparse
import hashlib
import re
import struct
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DLL = ROOT / "bin" / "Release" / "FFThaiTranslation2.dll"
CSPROJ = ROOT / "FFThaiTranslation2.csproj"
PLUGIN = ROOT / "src" / "Plugin.cs"
WORKSHOP = ROOT / "workshop"
DEFAULT_MODS_DIR = Path(
    r"C:\Program Files (x86)\Steam\steamapps\common\Farthest Frontier"
    r"\Farthest Frontier (Mono)\Mods"
)


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    h.update(path.read_bytes())
    return h.hexdigest().upper()


def parse_csproj_version(text: str):
    m = re.search(r"<Version>([^<]+)</Version>", text)
    return m.group(1).strip() if m else None


def parse_meloninfo_version(text: str):
    for line in text.splitlines():
        if "MelonInfo" in line:
            m = re.search(r'"(\d+\.\d+\.\d+)"', line)
            if m:
                return m.group(1)
    return None


def parse_log_version(text: str):
    m = re.search(r"FF Thai Translation 2 v(\d+\.\d+\.\d+)", text)
    return m.group(1) if m else None


def expected_resource_count(csproj_text: str):
    """จำนวน resource ที่ csproj สั่ง check_embedded ตรวจ (ปัจจุบัน 13)"""
    m = re.search(r'check_embedded\.py([^"]*)', csproj_text)
    if not m:
        return None
    return len(m.group(1).split())


def read_build_log(path: Path) -> str:
    """อ่าน build log — PS 5.1 Tee-Object เขียน UTF-16LE ต้องถอด BOM ก่อน"""
    raw = path.read_bytes()
    if raw[:2] in (b"\xff\xfe", b"\xfe\xff"):
        return raw.decode("utf-16")
    return raw.decode("utf-8", errors="replace")


def versions_consistent(csproj_text: str, plugin_text: str):
    got = {
        "csproj": parse_csproj_version(csproj_text),
        "meloninfo": parse_meloninfo_version(plugin_text),
        "log": parse_log_version(plugin_text),
    }
    ok = None not in got.values() and len(set(got.values())) == 1
    return ok, got


def png_size(path: Path):
    data = path.read_bytes()[:24]
    if len(data) < 24 or data[:8] != b"\x89PNG\r\n\x1a\n":
        return None
    return struct.unpack(">II", data[16:24])


def hashes_equal(a: Path, b: Path) -> bool:
    return a.exists() and b.exists() and sha256(a) == sha256(b)


def run(cmd):
    return subprocess.run(
        cmd,
        cwd=ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )


def check_assets():
    problems = []
    preview = WORKSHOP / "preview.png"
    if not preview.exists():
        problems.append("missing workshop/preview.png")
    else:
        size = png_size(preview)
        if size != (512, 512):
            problems.append(f"preview.png must be 512x512 (got {size})")
    for name in ("DESCRIPTION_TH.md", "DESCRIPTION_EN.md"):
        if not (WORKSHOP / name).exists():
            problems.append(f"missing workshop/{name}")
    shots = (
        [
            p
            for p in (WORKSHOP / "screenshots").glob("*")
            if p.suffix.lower() in (".png", ".jpg", ".jpeg")
        ]
        if (WORKSHOP / "screenshots").exists()
        else []
    )
    if len(shots) < 3:
        problems.append(f"workshop/screenshots needs >= 3 images (got {len(shots)})")
    return problems


def run_self_test() -> bool:
    all_ok = True

    csproj = "<Version>1.2.3</Version>"
    plugin = '[assembly: MelonInfo(typeof(P), "FF Thai Translation 2", "1.2.3", "M")]\nModLog.Raw("FF Thai Translation 2 v1.2.3");'
    ok, got = versions_consistent(csproj, plugin)
    print(f"[G6-selftest] versions match: {'PASS' if ok else f'FAIL {got}'}")
    all_ok &= ok

    ok, got = versions_consistent("<Version>1.2.4</Version>", plugin)
    print(
        f"[G6-selftest] version mismatch detected: {'PASS' if not ok else f'FAIL {got}'}"
    )
    all_ok &= not ok

    tmp = ROOT / "dump" / "_selftest_hashes"
    tmp.mkdir(parents=True, exist_ok=True)
    a, b = tmp / "a.bin", tmp / "b.bin"
    a.write_bytes(b"same")
    b.write_bytes(b"same")
    eq = hashes_equal(a, b)
    b.write_bytes(b"other")
    neq = not hashes_equal(a, b)
    print(f"[G6-selftest] hash equal/mismatch: {'PASS' if eq and neq else 'FAIL'}")
    all_ok &= eq and neq
    a.unlink()
    b.unlink()
    tmp.rmdir()

    png = ROOT / "dump" / "_selftest_preview.png"
    png.write_bytes(
        b"\x89PNG\r\n\x1a\n"
        + b"\x00\x00\x00\rIHDR"
        + struct.pack(">II", 512, 512)
        + b"\x08\x06\x00\x00\x00"
        + b"\x00" * 4
    )
    size_ok = png_size(png) == (512, 512)
    print(f"[G6-selftest] png size parse: {'PASS' if size_ok else 'FAIL'}")
    all_ok &= size_ok
    png.unlink()

    sample = (
        '<Exec Command="python -X utf8 tools\\check_embedded.py a.json b.json c.ttf" />'
    )
    resources_ok = expected_resource_count(sample) == 3
    print(f"[G6-selftest] resource count parse: {'PASS' if resources_ok else 'FAIL'}")
    all_ok &= resources_ok

    log = ROOT / "dump" / "_selftest_build.log"
    log.write_bytes("[G-03] build completeness OK (13 resource(s))".encode("utf-16"))
    log_ok = "[G-03] build completeness OK (13 resource(s))" in read_build_log(log)
    log.write_bytes("[G-03] build completeness OK (13 resource(s))".encode("utf-8"))
    log_ok &= "[G-03] build completeness OK (13 resource(s))" in read_build_log(log)
    print(f"[G6-selftest] build log UTF-16/UTF-8: {'PASS' if log_ok else 'FAIL'}")
    all_ok &= log_ok
    log.unlink()

    return all_ok


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mods-dir", type=Path, default=DEFAULT_MODS_DIR)
    ap.add_argument("--deployed-name", default="FFThaiTranslation2.dll")
    ap.add_argument("--build-output", type=Path, default=None)
    ap.add_argument("--skip-assets", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()

    if args.self_test:
        sys.exit(0 if run_self_test() else 1)

    results = []

    def record(label, ok, detail=""):
        results.append(ok)
        print(
            f"[G6] {'OK  ' if ok else 'FAIL'} {label}"
            + (f" — {detail}" if detail else "")
        )

    csproj_text = CSPROJ.read_text(encoding="utf-8")
    resources = expected_resource_count(csproj_text)

    if args.build_output:
        if not args.build_output.exists():
            print(f"[G6] build log not found: {args.build_output}")
            sys.exit(2)
        build_out = read_build_log(args.build_output)
        build_rc_ok = True
        record("G1 build-output (given)", True, str(args.build_output))
    else:
        proc = run(["dotnet", "build", "-c", "Release"])
        build_out = proc.stdout + proc.stderr
        build_rc_ok = proc.returncode == 0
    record(
        "G1 build succeeded / 0 warnings / G-03",
        build_rc_ok
        and "Build succeeded" in build_out
        and "0 Warning(s)" in build_out
        and resources is not None
        and f"[G-03] build completeness OK ({resources} resource(s))" in build_out,
        f"G-03 expects {resources} resources"
        if resources
        else "resource list not found",
    )

    if not DLL.exists():
        print(f"[G6] DLL not found after build: {DLL}")
        sys.exit(2)

    for step, cmd in (
        (
            "G2' encoder parity",
            [sys.executable, "-X", "utf8", "tools/check_encoder_parity.py"],
        ),
        (
            "G2' cluster parity",
            [sys.executable, "-X", "utf8", "tools/check_cluster_parity.py", "--all"],
        ),
        (
            "G3 check_translations",
            [sys.executable, "-X", "utf8", "tools/check_translations.py"],
        ),
        (
            "G3 glossary_check",
            [sys.executable, "-X", "utf8", "tools/glossary_check.py"],
        ),
        (
            "G3 ingest_non_i2",
            [sys.executable, "-X", "utf8", "tools/ingest_non_i2.py", "--check"],
        ),
        (
            "G4' font collisions",
            [
                sys.executable,
                "-X",
                "utf8",
                "tools/check_font_collisions.py",
                "--weight",
                "all",
            ],
        ),
    ):
        proc = run(cmd)
        out = (proc.stdout + proc.stderr).strip().splitlines()
        record(step, proc.returncode == 0, out[-1] if out else "")

    deployed = args.mods_dir / args.deployed_name
    record(
        "deploy hash matches bin/Release",
        hashes_equal(DLL, deployed),
        sha256(DLL) if DLL.exists() else "",
    )

    plugin_text = PLUGIN.read_text(encoding="utf-8")
    ok, got = versions_consistent(csproj_text, plugin_text)
    record("version 3 จุดตรงกัน", ok, str(got))

    if args.skip_assets:
        print("[G6] assets check SKIPPED (--skip-assets dry-run; ต้องผ่านก่อนอัปโหลดจริง)")
    else:
        problems = check_assets()
        record("workshop assets", not problems, "; ".join(problems))

    ok = all(results)
    print("[G6] PASS — พร้อม tag/อัปโหลด" if ok else "[G6] FAIL — ยังไม่พร้อม release")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
