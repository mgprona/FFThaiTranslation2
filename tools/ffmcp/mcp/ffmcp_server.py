#!/usr/bin/env python3
"""FFMcp — MCP stdio server for the Farthest Frontier in-game bridge.

Zero dependencies. Speaks MCP (JSON-RPC 2.0, newline-delimited) on stdin/stdout and
forwards tool calls to FFMCPBridge_FF.dll inside the game over loopback TCP.

Bridge line protocol:  "<token>|<verb>|<arg>\n"  ->  one JSON line back.
"""

from __future__ import annotations

import json
import os
import re
import socket
import sys

DEFAULT_MONO = r"C:\Program Files (x86)\Steam\steamapps\common\Farthest Frontier\Farthest Frontier (Mono)"
SERVER_INFO = {"name": "ffmcp", "version": "0.1.0"}
PROTOCOL_VERSION = "2024-11-05"


def cfg_path() -> str:
    mono = os.environ.get("FFMCP_MONO_DIR", DEFAULT_MONO)
    return os.path.join(mono, "UserData", "MelonPreferences.cfg")


def load_bridge_config() -> tuple[str, int]:
    """Read token/port from the game's MelonPreferences.cfg; env vars win."""
    token = os.environ.get("FFMCP_TOKEN", "")
    port = int(os.environ.get("FFMCP_PORT", "47821"))
    path = cfg_path()
    try:
        with open(path, "r", encoding="utf-8-sig") as fh:
            section = None
            for line in fh:
                line = line.strip()
                if line.startswith("[") and line.endswith("]"):
                    section = line[1:-1]
                    continue
                if section != "FFMcp" or "=" not in line:
                    continue
                key, _, value = line.partition("=")
                key, value = key.strip(), value.strip().strip('"')
                if key == "Token" and not token:
                    token = value
                elif key == "Port" and "FFMCP_PORT" not in os.environ:
                    port = int(value)
    except OSError:
        pass
    return token, port


def bridge(verb: str, arg: str = "") -> dict:
    token, port = load_bridge_config()
    if not token:
        return {"ok": False, "error": f"no bridge token; is FFMCPBridge_FF installed and the game running? ({cfg_path()})"}
    try:
        with socket.create_connection(("127.0.0.1", port), timeout=20) as sock:
            sock.sendall(f"{token}|{verb}|{arg}\n".encode("utf-8"))
            buf = b""
            while not buf.endswith(b"\n"):
                chunk = sock.recv(65536)
                if not chunk:
                    break
                buf += chunk
        return json.loads(buf.decode("utf-8", "replace") or "{}")
    except (OSError, ValueError) as exc:
        return {"ok": False, "error": f"bridge unreachable on 127.0.0.1:{port}: {exc}"}


TOOLS = [
    {
        "name": "ff_ping",
        "description": "Check that the in-game bridge is alive. Returns mod version, whether a map is loaded, and the port.",
        "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
    },
    {
        "name": "ff_state",
        "description": "Read game state: year, month, day, dayOfYear, paused, villagers, peakPopulation, gold.",
        "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
    },
    {
        "name": "ff_console",
        "description": "Developer console control. action=status reports the open key and command count; action=exec runs a console line such as 'Frontier.AddVillagers 2'; open/close/toggle do not need any keypress.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "action": {"type": "string", "enum": ["status", "open", "close", "toggle", "exec"]},
                "line": {"type": "string", "description": "Console command line, only for action=exec."},
            },
            "required": ["action"],
            "additionalProperties": False,
        },
    },
    {
        "name": "ff_cheat",
        "description": "Call a CheatManager method: pass 'Name' to invoke a no-arg method, 'Name|a|b' for arguments, or nothing to list all methods. Debug/test use only.",
        "inputSchema": {
            "type": "object",
            "properties": {"call": {"type": "string", "description": "Method name with optional pipe-separated args."}},
            "additionalProperties": False,
        },
    },
    {
        "name": "ff_dump",
        "description": "Reflect-dump a live singleton's fields (e.g. HappinessManager, TradeManager, TerrainGeneratorController). Use to read tuning values that are not in code.",
        "inputSchema": {
            "type": "object",
            "properties": {"type": {"type": "string"}},
            "required": ["type"],
            "additionalProperties": False,
        },
    },
    {
        "name": "ff_log",
        "description": "Tail the MelonLoader log (default 40 lines, max 500).",
        "inputSchema": {
            "type": "object",
            "properties": {"lines": {"type": "integer"}},
            "additionalProperties": False,
        },
    },
    {
        "name": "ff_time",
        "description": "Game clock control. action=status shows the current date and whether it is fast-forwarding; action=advance days=N [speed=X] speeds the real simulation until N days pass (day/month/year events still fire); action=reset restores normal speed.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "action": {"type": "string", "enum": ["status", "advance", "reset"]},
                "days": {"type": "integer"},
                "speed": {"type": "number", "description": "Multiplier applied to the last time-scale slot, default 20."},
            },
            "required": ["action"],
            "additionalProperties": False,
        },
    },
    {
        "name": "ff_screenshot",
        "description": "Save a PNG of the game backbuffer (works while the window is behind others) and return its path.",
        "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
    },
    {
        "name": "ff_load",
        "description": "Load a saved game from the main menu without touching the UI. Omit 'save' to continue the last save used; otherwise pass a save folder/name (e.g. 'Eruland_20262111073207/Eruland') or a full path to the .sav.",
        "inputSchema": {
            "type": "object",
            "properties": {"save": {"type": "string"}},
            "additionalProperties": False,
        },
    },
    {
        "name": "ff_lqa",
        "description": "Inspect all active TMP_Text components in the running game for Thai LQA (language, PUA encoding, unencoded raw Thai leaks, and truncated/overflowing text).",
        "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
    },
]


def call_tool(name: str, args: dict) -> tuple[str, bool]:
    if name == "ff_ping":
        result = bridge("ping")
    elif name == "ff_state":
        result = bridge("state")
    elif name == "ff_console":
        action = args.get("action", "status")
        arg = f"{action} {args.get('line', '')}".strip()
        result = bridge("console", arg)
    elif name == "ff_cheat":
        result = bridge("cheat", args.get("call", ""))
    elif name == "ff_dump":
        result = bridge("dump", args.get("type", ""))
    elif name == "ff_log":
        result = bridge("log", str(args.get("lines", 40)))
    elif name == "ff_time":
        action = args.get("action", "status")
        if action == "advance":
            parts = ["advance", str(args.get("days", 1))]
            if args.get("speed") is not None:
                parts.append(str(args["speed"]))
            result = bridge("time", " ".join(parts))
        else:
            result = bridge("time", action)
    elif name == "ff_screenshot":
        result = bridge("screenshot")
    elif name == "ff_load":
        result = bridge("load", args.get("save", ""))
    elif name == "ff_lqa":
        result = bridge("lqa")
    else:
        return f"unknown tool: {name}", True
    return json.dumps(result, ensure_ascii=False), not result.get("ok", False)


def reply(msg_id, result=None, error=None) -> None:
    payload = {"jsonrpc": "2.0", "id": msg_id}
    if error is not None:
        payload["error"] = error
    else:
        payload["result"] = result
    sys.stdout.write(json.dumps(payload) + "\n")
    sys.stdout.flush()


def main() -> None:
    for raw in sys.stdin:
        raw = raw.strip()
        if not raw:
            continue
        try:
            msg = json.loads(raw)
        except ValueError:
            reply(None, error={"code": -32700, "message": "parse error"})
            continue

        method = msg.get("method")
        msg_id = msg.get("id")

        if method == "initialize":
            reply(msg_id, {
                "protocolVersion": PROTOCOL_VERSION,
                "capabilities": {"tools": {}},
                "serverInfo": SERVER_INFO,
            })
        elif method in ("notifications/initialized", "notifications/cancelled"):
            continue
        elif method == "ping":
            reply(msg_id, {})
        elif method == "tools/list":
            reply(msg_id, {"tools": TOOLS})
        elif method == "tools/call":
            params = msg.get("params") or {}
            text, is_error = call_tool(params.get("name", ""), params.get("arguments") or {})
            reply(msg_id, {"content": [{"type": "text", "text": text}], "isError": is_error})
        elif msg_id is not None:
            reply(msg_id, error={"code": -32601, "message": f"method not found: {method}"})


if __name__ == "__main__":
    main()
