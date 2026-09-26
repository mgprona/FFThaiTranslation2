"""Shaper edge cases — moved from tools/check_shaper_parity.py (Task 6).

Keep in sync with the refactor-plan dry-run set (2026-09-19): every branch of
the old shaper plus whitespace/newline/PUA guards. Consumed by the cluster
parity gate and the collision gate.
"""

EDGE_CASES = [
    "",
    "Hello {0}",
    " น้ำ ",
    "น้ำ\nป้ำ",
    "กำ",
    "ก้",
    "ป้ำ",
    "ป่ำ",
    "ปํ่า",
    "ปิ่",
    "ปิ",
    "เก่ง",
    "ญุ",
    "ฐุ",
    "กิ\uf701",
    "ก\uf700",
]
