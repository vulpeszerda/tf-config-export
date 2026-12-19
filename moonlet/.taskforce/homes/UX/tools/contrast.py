"""WCAG 대비 비율 계산. 사용: python3 tools/contrast.py FG BG [FG BG ...] (hex, # 없이)."""
import sys


def lum(h: str) -> float:
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    c = [x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]


def ratio(a: str, b: str) -> float:
    la, lb = lum(a), lum(b)
    return (max(la, lb) + 0.05) / (min(la, lb) + 0.05)


args = sys.argv[1:]
for fg, bg in zip(args[::2], args[1::2]):
    print(f"{fg} on {bg}: {ratio(fg, bg):.2f}:1")
