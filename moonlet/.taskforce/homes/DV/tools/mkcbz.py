"""그림 파일 여러 개를 cbz(만화 zip)로 묶는다 — 뷰어 시험용(DV-9976). 사용: python3 tools/mkcbz.py <출력.cbz> <그림...>"""
import os
import sys
import zipfile

out, imgs = sys.argv[1], sys.argv[2:]
with zipfile.ZipFile(out, "w") as z:
    for i, p in enumerate(imgs):
        z.write(p, f"{i + 1:03d}{os.path.splitext(p)[1]}")
print(out, os.path.getsize(out))
