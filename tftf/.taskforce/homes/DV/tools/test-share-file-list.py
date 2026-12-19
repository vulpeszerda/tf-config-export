#!/usr/bin/env python3
"""share-file-list.py 시험(DV-472·473): 가짜 SHARE_DIR·목록 25개로 세 갈래를 본다."""
import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HELPER = Path(__file__).with_name("share-file-list.py")


def run(data, share, *args):
    env = dict(os.environ, SHARE_DIR=str(share))
    p = subprocess.run([sys.executable, "-I", str(HELPER), *args], input=json.dumps(data),
                       capture_output=True, text=True, env=env, check=True)
    return p.stdout.splitlines()


with tempfile.TemporaryDirectory() as d:
    share = Path(d)
    data = {}
    for i in range(25):
        h = f"{i:02d}" + "a" * 62
        data[h] = {"name": f"report-{i:02d}.html" if i % 2 else f"Photo-{i:02d}.jpg"}
        (share / h).write_text("x")
        os.utime(share / h)
        time.sleep(0.01)  # ctime 순서를 만든다

    out = run(data, share)
    assert len(out) == 21, out
    assert out[0].startswith("24"), out[0]  # 가장 최근이 맨 위
    assert "전체 25개" in out[-1], out[-1]

    out = run(data, share, "--all")
    assert len(out) == 25, len(out)

    out = run(data, share, "photo")  # 대소문자 무시, 파일명
    assert len(out) == 13 and all("Photo" in l for l in out), out
    out = run(data, share, "07a")  # hash 앞자리
    assert out == [f"07{'a' * 62}\treport-07.html"], out
    assert run(data, share, "zzz") == ["(일치 없음: zzz)"]
    assert run({}, share) == ["(no files)"]
print("ok test-share-file-list")
