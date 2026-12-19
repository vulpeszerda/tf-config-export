"""DV-1830: 차트 계열 색 묶음의 대비와 이웃한 색 차이를 잰다.

  palette <바탕,바탕,...> <색,색,...> [견줄 색,...]
    · 색마다 바탕별 WCAG 대비비(3:1 미만이면 '!')
    · 이웃 쌍(마지막-첫째 포함)과 모든 쌍의 ΔE — 보통 눈 · 녹색약 · 적색약
      ΔE는 CIEDE2000(괄호 안은 OKLab 거리x100). 색약은 Machado 2009 정도 1.0(선형 RGB에 곱함).
    · 견줄 색(앱 키 컬러 등)과 색마다의 ΔE
  색은 RRGGBB(# 없이). 종료 0 · 2 인자 틀림. 판정은 Claude 몫.
"""
import math
import sys

import dvops_px

CVD = {
    "보통": None,
    "녹색약": ((0.367322, 0.860646, -0.227968), (0.280085, 0.672501, 0.047413), (-0.011820, 0.042940, 0.968881)),
    "적색약": ((0.152286, 1.052583, -0.204868), (0.114503, 0.786281, 0.099216), (-0.003882, -0.048116, 1.051998)),
}


def lin(h, m=None):
    v = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    v = [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in v]
    if m:
        v = [min(1, max(0, sum(a * b for a, b in zip(r, v)))) for r in m]
    return v


def lab(rgb):
    r, g, b = rgb
    xyz = ((0.4124564 * r + 0.3575761 * g + 0.1804375 * b) / 0.95047,
           0.2126729 * r + 0.7151522 * g + 0.0721750 * b,
           (0.0193339 * r + 0.1191920 * g + 0.9503041 * b) / 1.08883)
    f = [t ** (1 / 3) if t > 216 / 24389 else (24389 / 27 * t + 16) / 116 for t in xyz]
    return 116 * f[1] - 16, 500 * (f[0] - f[1]), 200 * (f[1] - f[2])


def de2000(p, q):
    (l1, a1, b1), (l2, a2, b2) = p, q
    cm = (math.hypot(a1, b1) + math.hypot(a2, b2)) / 2
    g = 0.5 * (1 - math.sqrt(cm ** 7 / (cm ** 7 + 25 ** 7)))
    a1, a2 = a1 * (1 + g), a2 * (1 + g)
    c1, c2 = math.hypot(a1, b1), math.hypot(a2, b2)
    h1, h2 = (math.degrees(math.atan2(b, a)) % 360 if a or b else 0 for a, b in ((a1, b1), (a2, b2)))
    dl, dc, dh = l2 - l1, c2 - c1, h2 - h1
    if c1 * c2 == 0:
        dh = 0
    elif dh > 180:
        dh -= 360
    elif dh < -180:
        dh += 360
    dH = 2 * math.sqrt(c1 * c2) * math.sin(math.radians(dh / 2))
    lm, cm = (l1 + l2) / 2, (c1 + c2) / 2
    if c1 * c2 == 0:
        hm = h1 + h2
    elif abs(h1 - h2) <= 180:
        hm = (h1 + h2) / 2
    else:
        hm = (h1 + h2 + 360) / 2 if h1 + h2 < 360 else (h1 + h2 - 360) / 2
    cos = lambda d: math.cos(math.radians(d))
    t = 1 - 0.17 * cos(hm - 30) + 0.24 * cos(2 * hm) + 0.32 * cos(3 * hm + 6) - 0.20 * cos(4 * hm - 63)
    sl = 1 + 0.015 * (lm - 50) ** 2 / math.sqrt(20 + (lm - 50) ** 2)
    sc, sh = 1 + 0.045 * cm, 1 + 0.015 * cm * t
    rt = -2 * math.sqrt(cm ** 7 / (cm ** 7 + 25 ** 7)) * math.sin(math.radians(60 * math.exp(-((hm - 275) / 25) ** 2)))
    x, y, z = dl / sl, dc / sc, dH / sh
    return math.sqrt(x * x + y * y + z * z + rt * y * z)


def oklab(rgb):
    r, g, b = rgb
    l, m, s = ((x * r + y * g + z * b) ** (1 / 3) for x, y, z in (
        (0.4122214708, 0.5363325363, 0.0514459929), (0.2119034982, 0.6806995451, 0.1073969566),
        (0.0883024619, 0.2817188376, 0.6299787005)))
    return (0.2104542553 * l + 0.7936177850 * m - 0.0040720468 * s, 1.9779984951 * l - 2.4285922050 * m + 0.4505937099 * s,
            0.0259040371 * l + 0.7827717662 * m - 0.8086757660 * s)


def diff(a, b, m):
    p, q = lin(a, m), lin(b, m)
    return de2000(lab(p), lab(q)), 100 * math.dist(oklab(p), oklab(q))


def ratio(a, b):
    x, y = sorted((dvops_px.luminance([int(h[i:i + 2], 16) for i in (0, 2, 4)]) for h in (a, b)), reverse=True)
    return (x + 0.05) / (y + 0.05)


def main(a):
    if len(a) not in (2, 3):
        print(__doc__)
        return 2
    # CIEDE2000 자체 점검(Sharma 2005 표 1행·7행·25행)
    for p, q, want in (((50, 2.6772, -79.7751), (50, 0, -82.7485), 2.0425), ((50, 0, 0), (50, -1, 2), 2.3669),
                       ((60.2574, -34.0099, 36.2677), (60.4626, -34.1751, 39.4387), 1.2644)):
        assert abs(de2000(p, q) - want) < 1e-3, (p, q, de2000(p, q))
    bgs, cols, refs = ([c.upper() for c in s.split(",")] for s in (a + [""])[:3])
    for c in cols:
        print(f"#{c} 대비 " + " · ".join(f"#{b} {ratio(c, b):.2f}{'!' if ratio(c, b) < 3 else ''}" for b in bgs))
    n = len(cols)
    near = [(i, (i + 1) % n) for i in range(n)]
    for title, pairs in (("이웃", near), ("모든 쌍", [(i, j) for i in range(n) for j in range(i + 1, n)])):
        for k, m in CVD.items():
            v = [(diff(cols[i], cols[j], m), f"{i + 1}-{j + 1}") for i, j in pairs]
            if title == "이웃":
                print(f"{title} {k}: " + " · ".join(f"{s} {d:.1f}({o:.1f})" for (d, o), s in v))
            (d, o), s = min(v)
            print(f"  {title} {k} 최소: {s} {d:.1f}({o:.1f})")
    for r in filter(None, refs):
        print(f"#{r}와: " + " · ".join(f"{i + 1} {k} {diff(c, r, m)[0]:.1f}" for i, c in enumerate(cols) for k, m in CVD.items()))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
