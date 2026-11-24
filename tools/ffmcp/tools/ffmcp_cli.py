"""Ad-hoc bridge client: python ffmcp_cli.py <verb> [arg]"""
import json
import socket
import sys

HOST, PORT = "127.0.0.1", 47821
CFG = r"C:\Program Files (x86)\Steam\steamapps\common\Farthest Frontier\Farthest Frontier (Mono)\UserData\MelonPreferences.cfg"


def token() -> str:
    with open(CFG, "r", encoding="utf-8-sig") as fh:
        section = None
        for line in fh:
            line = line.strip()
            if line.startswith("[") and line.endswith("]"):
                section = line[1:-1]
            elif section == "FFMcp" and line.startswith("Token"):
                return line.split("=", 1)[1].strip().strip('"')
    raise SystemExit("no token in cfg")


def call(verb: str, arg: str = "") -> dict:
    with socket.create_connection((HOST, PORT), timeout=15) as s:
        s.sendall(f"{token()}|{verb}|{arg}\n".encode())
        buf = b""
        while not buf.endswith(b"\n"):
            chunk = s.recv(65536)
            if not chunk:
                break
            buf += chunk
    return json.loads(buf.decode("utf-8"))


if __name__ == "__main__":
    verb = sys.argv[1]
    arg = sys.argv[2] if len(sys.argv) > 2 else ""
    print(json.dumps(call(verb, arg), ensure_ascii=False))
