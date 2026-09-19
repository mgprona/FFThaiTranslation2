"""Python reference implementation of ThaiTextShaper (C#).

Fresh implementation of the behavior pinned in BEHAVIOR_SPEC.md B-59..B-70.
The C# side is production truth; this reference exists so the parity gate
(tools/check_shaper_parity.py) can catch drift in either implementation.

Rule note (B-63): when an ascender base + tone is followed by SARA AM (U+0E33),
the C# for-loop consumes the SARA AM via `i += 1; continue;` — meaning the loop
increment skips two characters total. This port mirrors that with `i += 2`.
"""


def contains_thai(s: str) -> bool:
    return any("\u0e00" <= c <= "\u0e7f" for c in s)


def already_adjusted(s: str) -> bool:
    return any("\uf700" <= c <= "\uf71a" for c in s)


def is_base(c: str) -> bool:
    return ("\u0e01" <= c <= "\u0e2f") or c in "\u0e30\u0e40\u0e41"


def is_base_desc(c: str) -> bool:
    return c in "\u0e0e\u0e0f\u0e0d\u0e10"


def is_base_asc(c: str) -> bool:
    return c in "\u0e1b\u0e1d\u0e1f\u0e2c"


def is_top(c: str) -> bool:
    return "\u0e48" <= c <= "\u0e4c"


def is_lower(c: str) -> bool:
    return "\u0e38" <= c <= "\u0e3a"


def is_upper(c: str) -> bool:
    return c in "\u0e31\u0e34\u0e35\u0e36\u0e37\u0e47\u0e4d"


UPPER_MAP = {
    "\u0e31": "\uf710",
    "\u0e34": "\uf701",
    "\u0e35": "\uf702",
    "\u0e36": "\uf703",
    "\u0e37": "\uf704",
    "\u0e4d": "\uf711",
    "\u0e47": "\uf712",
}


def adjust(text: str) -> str:
    if not contains_thai(text):
        return text

    length = len(text)
    out = []
    i = 0
    while i < length:
        c = text[i]
        if is_top(c) and i > 0:
            b = text[i - 1]
            if is_lower(b) and i > 1:
                b = text[i - 2]

            if is_base(b):
                fn = i < length - 1 and text[i + 1] in "\u0e33\u0e4d"
                if is_base_asc(b):
                    if fn:
                        c = chr(ord(c) + (0xF713 - 0x0E48))
                        out.append("\uf711")
                        out.append(c)
                        if text[i + 1] == "\u0e33":
                            out.append("\u0e32")
                        i += 2  # consume SARA AM/NIKHAHIT (mirrors C# for-loop extra increment)
                        continue
                    c = chr(ord(c) + (0xF705 - 0x0E48))
                elif not fn:
                    c = chr(ord(c) + (0xF70A - 0x0E48))

            if i > 1 and is_upper(text[i - 1]) and is_base_asc(text[i - 2]):
                c = chr(ord(c) + (0xF713 - 0x0E48))
        elif is_upper(c) and i > 0 and is_base_asc(text[i - 1]):
            c = UPPER_MAP.get(c, c)
        elif is_lower(c) and i > 0 and is_base_desc(text[i - 1]):
            c = chr(ord(c) + (0xF718 - 0x0E38))
        elif c == "\u0e0d" and i < length - 1 and is_lower(text[i + 1]):
            c = "\uf70f"
        elif c == "\u0e10" and i < length - 1 and is_lower(text[i + 1]):
            c = "\uf700"

        out.append(c)
        i += 1
    return "".join(out)
