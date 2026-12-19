"""PNG 가장자리 픽셀 색을 본다(전체화면 틈 확인, DV-15204). 표준 라이브러리만.
쓰기: python3 tools/png_edges.py <png> [폭=8]
가장자리 띠(왼쪽 열·오른쪽 열·아래 행·위 행)마다 각 줄의 평균 RGB와 가장 밝은 값을 찍는다."""
import struct
import sys
import zlib


def read_png(path):
    data = open(path, "rb").read()
    assert data[:8] == b"\x89PNG\r\n\x1a\n"
    pos, idat, w = 8, b"", 0
    while pos < len(data):
        n, = struct.unpack(">I", data[pos:pos + 4])
        t = data[pos + 4:pos + 8]
        body = data[pos + 8:pos + 8 + n]
        if t == b"IHDR":
            w, h, bd, ct = struct.unpack(">IIBB", body[:10])
            assert bd == 8 and ct in (2, 6), (bd, ct)
            bpp = 3 if ct == 2 else 4
        elif t == b"IDAT":
            idat += body
        pos += 12 + n
    raw = zlib.decompress(idat)
    stride = w * bpp
    rows, prev = [], bytearray(stride)
    i = 0
    for _ in range(h):
        f = raw[i]; line = bytearray(raw[i + 1:i + 1 + stride]); i += 1 + stride
        for x in range(stride):
            a = line[x - bpp] if x >= bpp else 0
            b = prev[x]
            c = prev[x - bpp] if x >= bpp else 0
            if f == 1: line[x] = (line[x] + a) & 255
            elif f == 2: line[x] = (line[x] + b) & 255
            elif f == 3: line[x] = (line[x] + (a + b) // 2) & 255
            elif f == 4:
                p = a + b - c; pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
                pr = a if pa <= pb and pa <= pc else (b if pb <= pc else c)
                line[x] = (line[x] + pr) & 255
        rows.append(line); prev = line
    px = lambda x, y: tuple(rows[y][x * bpp:x * bpp + 3])
    return w, h, px


def stat(pts):
    n = len(pts)
    avg = tuple(sum(p[k] for p in pts) // n for k in range(3))
    mx = max(sum(p) for p in pts)
    return f"평균{avg} 최대합{mx}"


w, h, px = read_png(sys.argv[1])
k = int(sys.argv[2]) if len(sys.argv) > 2 else 8
print(f"크기 {w}x{h}")
for x in range(k):
    print(f"왼쪽 열 x={x}: {stat([px(x, y) for y in range(h)])}")
for x in range(w - k, w):
    print(f"오른쪽 열 x={x}: {stat([px(x, y) for y in range(h)])}")
for y in range(h - k, h):
    print(f"아래 행 y={y}: {stat([px(x, y) for x in range(w)])}")
