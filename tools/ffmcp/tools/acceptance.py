"""Acceptance checks for the FFMCP bridge (docs/08 §2.2). Run with the game on a loaded map.

    python tools/acceptance.py

Prints one line per check and exits non-zero if any fails.
"""

from __future__ import annotations

import json
import os
import socket
import sys
import time

HOST, PORT = "127.0.0.1", 47821
MONO = os.environ.get(
    "FFMCP_MONO_DIR",
    r"C:\Program Files (x86)\Steam\steamapps\common\Farthest Frontier\Farthest Frontier (Mono)",
)
CFG = os.path.join(MONO, "UserData", "MelonPreferences.cfg")

failures: list[str] = []


def token() -> str:
    with open(CFG, "r", encoding="utf-8-sig") as fh:
        section = None
        for line in fh:
            line = line.strip()
            if line.startswith("[") and line.endswith("]"):
                section = line[1:-1]
            elif section == "FFMcp" and line.startswith("Token"):
                return line.split("=", 1)[1].strip().strip('"')
    raise SystemExit("no token in MelonPreferences.cfg")


TOKEN = token()


def raw(payload: str) -> dict:
    with socket.create_connection((HOST, PORT), timeout=30) as s:
        s.sendall(payload.encode())
        buf = b""
        while not buf.endswith(b"\n"):
            chunk = s.recv(65536)
            if not chunk:
                break
            buf += chunk
    return json.loads(buf.decode("utf-8"))


def call(verb: str, arg: str = "") -> dict:
    return raw(f"{TOKEN}|{verb}|{arg}\n")


def check(name: str, ok: bool, detail: str = "") -> None:
    print(f"{'PASS' if ok else 'FAIL'}  {name}  {detail}")
    if not ok:
        failures.append(name)


def a6_load_from_menu(settle: int = 30) -> bool:
    """Load the last used save with the verb alone. Returns True when a map is ready."""
    if call("ping").get("body", {}).get("inGame"):
        print("SKIP  A6 load from menu  (already in a map)")
        return True

    r = call("load")
    if not r.get("ok"):
        check("A6 load from menu", False, r.get("error", ""))
        return False

    deadline = time.time() + 240
    state = {}
    while time.time() < deadline:
        state = call("state").get("body", {})
        if state.get("inGame") and state.get("dayOfYear", 0) > 0:
            break
        time.sleep(2)
    ok = bool(state.get("inGame")) and state.get("dayOfYear", 0) > 0
    check("A6 load from menu", ok, f"{state.get('year')}-{state.get('month')}-{state.get('day')} villagers={state.get('villagers')}")
    if ok:
        time.sleep(settle)  # scene building keeps the main thread busy and skews A1
    return ok


def a1_latency() -> None:
    # Steady state only: right after a map loads the main thread is still building the scene.
    for verb, lim in (("ping", 100), ("state", 300)):
        deadline = time.time() + 30
        while time.time() < deadline:
            t0 = time.perf_counter()
            call(verb)
            if (time.perf_counter() - t0) * 1000 < lim / 2:
                break
            time.sleep(1)

    for verb, lim in (("ping", 100), ("state", 300)):
        times = []
        for _ in range(20):
            t0 = time.perf_counter()
            call(verb)
            times.append((time.perf_counter() - t0) * 1000)
        check(
            f"A1 {verb} latency",
            max(times) < lim,
            f"min={min(times):.1f} avg={sum(times) / len(times):.1f} max={max(times):.1f} ms (limit {lim})",
        )


def a2_stability() -> None:
    verbs = ["ping", "state", "time|status", "console|status", "dump|TimeManager"]
    errors = 0
    t0 = time.perf_counter()
    for i in range(500):
        verb, _, arg = verbs[i % len(verbs)].partition("|")
        r = call(verb, arg)
        if not r.get("ok"):
            errors += 1
    check("A2 500 mixed calls", errors == 0, f"{errors} failed in {time.perf_counter() - t0:.1f}s")


def a5_time() -> None:
    before = float(call("time", "status").get("body", {}).get("absDay", "nan"))
    start = call("time", "advance 3 20")
    if not start.get("ok"):
        check("A5 time.advance", False, start.get("error", "advance refused"))
        return
    target = float(start["body"]["targetAbsDay"])
    status = {}
    deadline = time.time() + 90
    while time.time() < deadline:
        status = call("time", "status").get("body", {})
        if status and not status["advancing"]:
            break
        time.sleep(0.5)
    landed = float(status.get("absDay", "nan"))
    requested = target - before
    check(
        "A5 time.advance 3 days",
        abs(requested - 3) < 0.01 and abs(landed - target) < 0.1,
        f"{before} + {requested} -> target {target}, landed {landed} ({status.get('date')})",
    )


def a7_screenshot() -> None:
    r = call("screenshot")
    path = r.get("body", {}).get("path", "")
    size = 0
    deadline = time.time() + 10  # CaptureScreenshot writes at the end of the frame
    while time.time() < deadline and size == 0:
        if path and os.path.exists(path):
            size = os.path.getsize(path)
            if size:
                break
        time.sleep(0.2)
    check("A7 screenshot", size > 10_000, f"{size} bytes {path}")


def a8_a9_a10() -> None:
    bad = raw(f"wrong-token|ping|\n")
    check("A8 bad token", bad.get("ok") is False and "token" in str(bad.get("error", "")), json.dumps(bad)[:80])

    unknown = call("nonsense")
    alive = call("ping")
    check("A9 unknown verb", unknown.get("ok") is False and alive.get("ok") is True, unknown.get("error", ""))

    missing = call("call", "TimeManager|NoSuchMethod|")
    alive = call("ping")
    check("A10 missing method", missing.get("ok") is False and alive.get("ok") is True, missing.get("error", ""))


def extras() -> None:
    log = call("log", "5")
    check("log verb", log.get("ok") is True, str(log.get("error", ""))[:90])

    dump = call("dump", "HappinessManager")
    check("dump singleton", dump.get("ok") is True, str(dump.get("error", ""))[:60])

    st = call("state")["body"]
    check("state populated", st["villagers"] > 0 and st["year"] > 0, json.dumps(st))


if __name__ == "__main__":
    if not a6_load_from_menu():
        sys.exit(1)
    a1_latency()
    a2_stability()
    a5_time()
    a7_screenshot()
    a8_a9_a10()
    extras()
    print()
    print("ALL PASS" if not failures else f"{len(failures)} FAILED: {', '.join(failures)}")
    sys.exit(1 if failures else 0)
