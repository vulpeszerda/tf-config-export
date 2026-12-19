"""두 스냅샷 png 폴더를 이름별 내용 해시로 견준다: 같음·바뀜·새로·빠짐 이름을 찍는다. 사용: python3 tools/snapcmp.py <before/png> <after/png>"""
import hashlib
import sys
from pathlib import Path


def hashes(d):
    return {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in Path(d).glob("*.png")}


a, b = hashes(sys.argv[1]), hashes(sys.argv[2])
same = [n for n in a if n in b and a[n] == b[n]]
changed = sorted(n for n in a if n in b and a[n] != b[n])
print(f"same {len(same)}")
print("changed", changed)
print("new", sorted(set(b) - set(a)))
print("gone", sorted(set(a) - set(b)))
