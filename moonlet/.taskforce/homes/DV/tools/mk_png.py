"""작은 시험 PNG 하나를 만든다: python3 tools/mk_png.py <출력.png> [가로] [세로]"""
import struct
import sys
import zlib


def png(w: int, h: int) -> bytes:
    raw = b"".join(b"\x00" + bytes(v for x in range(w) for v in (x * 7 % 256, y * 5 % 256, 128)) for y in range(h))

    def chunk(kind: bytes, data: bytes) -> bytes:
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))


if __name__ == "__main__":
    w = int(sys.argv[2]) if len(sys.argv) > 2 else 400
    h = int(sys.argv[3]) if len(sys.argv) > 3 else 300
    with open(sys.argv[1], "wb") as f:
        f.write(png(w, h))
