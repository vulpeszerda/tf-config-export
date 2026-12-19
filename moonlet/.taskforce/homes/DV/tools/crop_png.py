"""PNG에서 (x,y,w,h) CSS px 칸을 sips로 오려낸다. scale = PNG px / CSS px(capture 기본 2).
쓰는 법: python3 tools/crop_png.py <src.png> <out.png> <scale> <x> <y> <w> <h>
dvops.py crop은 x=0·전체 폭만 되어서, 나란히 놓인 시안 칸을 따로 오릴 때 쓴다(DV-2220)."""
import os
import subprocess
import sys

src, out, scale = sys.argv[1], sys.argv[2], float(sys.argv[3])
x, y, w, h = (int(round(float(v) * scale)) for v in sys.argv[4:8])
# sips는 cropOffset 0을 '가운데 자르기'로 읽는다(DV-1415) — 0 대신 1px.
p = subprocess.run(["sips", "--cropOffset", str(max(y, 1)), str(max(x, 1)), "--cropToHeightWidth", str(h), str(w),
                    src, "--out", out], capture_output=True, text=True)
if p.returncode != 0 or not os.path.isfile(out):
    print(p.stdout + p.stderr)
    sys.exit(1)
print(out, os.path.getsize(out))
