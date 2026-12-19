"""DV-1057: 화면 스냅샷 PNG에서 두 점의 색을 재서 의도한 효과(구분·대비)가 났는지 숫자로 본다.

  px <png> <x,y> <x,y> [<x,y> ...]
    점 대신 x1,y1:x2,y2를 주면 그 네모 안에서 첫 점과 휘도 차가 가장 큰 점(글자 획)을 잰다.
    점마다 #RRGGBB를 찍고, 첫 점과 나머지 점마다
      · 채널 차(R·G·B 차이 중 가장 큰 값, 0~255)
      · 대비비(WCAG 상대 휘도 비, 1.00~21.00)
      · ΔL*(CIE 명도 차 — 다크 면끼리 구분, DV-1419)
    를 찍는다. 좌표는 PNG 픽셀(스냅샷 배율 그대로). 종료 0 · 2 인자 틀림 · 1 읽기 실패.
  외부 라이브러리 없이 표준 zlib로 8비트 RGB·RGBA·회색 PNG(비월 아님)만 읽는다.
  "충분히 다른가"는 판정하지 않는다 — 명세의 최소 차이와 견주는 것은 Claude 몫.
"""
import struct
import sys
import zlib


def read_png(path):
    with open(path, "rb") as f:
        data = f.read()
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError("PNG 아님")
    pos, idat = 8, b""
    while pos < len(data):
        n, typ = struct.unpack(">I4s", data[pos:pos + 8])
        body = data[pos + 8:pos + 8 + n]
        if typ == b"IHDR":
            w, h, depth, ctype, _, _, inter = struct.unpack(">IIBBBBB", body)
        elif typ == b"IDAT":
            idat += body
        elif typ == b"IEND":
            break
        pos += 12 + n
    chans = {0: 1, 2: 3, 4: 2, 6: 4}.get(ctype)
    if depth != 8 or chans is None or inter:
        raise ValueError(f"못 읽는 꼴(depth={depth} color={ctype} interlace={inter})")
    raw, stride = zlib.decompress(idat), w * chans
    rows, prev, i = [], bytearray(stride), 0
    for _ in range(h):
        ft, line = raw[i], bytearray(raw[i + 1:i + 1 + stride])
        i += 1 + stride
        for x in range(stride):
            a = line[x - chans] if x >= chans else 0
            b, c = prev[x], prev[x - chans] if x >= chans else 0
            if ft == 1:
                line[x] = (line[x] + a) & 255
            elif ft == 2:
                line[x] = (line[x] + b) & 255
            elif ft == 3:
                line[x] = (line[x] + (a + b) // 2) & 255
            elif ft == 4:
                p = a + b - c
                pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
                line[x] = (line[x] + (a if pa <= pb and pa <= pc else b if pb <= pc else c)) & 255
        rows.append(line)
        prev = line
    return w, h, chans, rows


def pixel(img, x, y):
    w, h, chans, rows = img
    if not (0 <= x < w and 0 <= y < h):
        raise ValueError(f"({x},{y})가 그림 밖(크기 {w}x{h})")
    p = rows[y][x * chans:(x + 1) * chans]
    return (p[0],) * 3 if chans <= 2 else tuple(p[:3])


def luminance(rgb):
    def lin(v):
        v /= 255
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    r, g, b = (lin(v) for v in rgb)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def main(a):
    if len(a) < 3:
        print(__doc__)
        return 2
    try:
        img = read_png(a[0])
        pts = [tuple(int(v) for v in s.split(",")) for s in a[1:] if ":" not in s]
        for s in a[1:]:  # x1,y1:x2,y2 — 그 네모 안에서 첫 점과 휘도 차가 가장 큰 점(글자 획 한가운데, DV-1872)
            if ":" in s:
                (x1, y1), (x2, y2) = (tuple(int(v) for v in p.split(",")) for p in s.split(":"))
                base = luminance(pixel(img, *pts[0]))
                pts.append(max(((x, y) for y in range(y1, y2) for x in range(x1, x2)),
                               key=lambda p: abs(luminance(pixel(img, *p)) - base)))
        cols = [pixel(img, x, y) for x, y in pts]
    except (OSError, ValueError) as e:
        print(f"실패: {e}")
        return 1
    for (x, y), c in zip(pts, cols):
        print(f"({x},{y}) #{c[0]:02X}{c[1]:02X}{c[2]:02X}")
    for (x, y), c in zip(pts[1:], cols[1:]):
        l1, l2 = sorted((luminance(cols[0]), luminance(c)), reverse=True)
        diff = max(abs(p - q) for p, q in zip(cols[0], c))
        dl = abs(lstar(cols[0]) - lstar(c))
        print(f"{pts[0]} 대 ({x},{y}): 채널 차 {diff}/255 · 대비비 {(l1 + 0.05) / (l2 + 0.05):.2f} · ΔL* {dl:.1f}")
    return 0


def lstar(rgb):
    """CIE L*(0~100) — 다크 면 구분 기준 'ΔL* 5 이상'(DV-1419)을 재려고."""
    y = luminance(rgb)
    return 903.3 * y if y <= 0.008856 else 116 * y ** (1 / 3) - 16
