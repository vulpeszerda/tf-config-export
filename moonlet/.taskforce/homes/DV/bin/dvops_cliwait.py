"""DV-1467: 운영 그리핀 엔진이 쓰는 Claude Code CLI 버전이 기준보다 오를 때까지 기다린다.

  cli-wait <기준 버전> [최대 초=0] [간격 초=600]
      — /opt/homebrew/bin/claude --version이 <기준>보다 크면 그 버전을 찍고 0.
        최대 초 안에 안 오르면 지금 버전을 찍고 1(0이면 한 번만 보고 끝). tf await로 걸어 두는 용도.
"""
import re
import subprocess
import sys
import time

CLAUDE = "/opt/homebrew/bin/claude"


def _ver():
    try:
        out = subprocess.run([CLAUDE, "--version"], capture_output=True, text=True, timeout=60).stdout
    except (OSError, subprocess.TimeoutExpired) as e:
        return None, str(e)
    m = re.search(r"(\d+)\.(\d+)\.(\d+)", out)
    return (tuple(int(x) for x in m.groups()) if m else None), out.strip()


def main(a):
    if not a:
        print(__doc__)
        return 2
    base = tuple(int(x) for x in a[0].split("."))
    limit = int(a[1]) if len(a) > 1 else 0
    step = int(a[2]) if len(a) > 2 else 600
    end = time.time() + limit
    while True:
        v, raw = _ver()
        if v and v > base:
            print(f"CLI 올라감: {raw} (기준 {a[0]} 초과) {time.strftime('%Y-%m-%d %H:%M:%S')}")
            return 0
        if time.time() + step > end:
            print(f"아직 안 오름: {raw} (기준 {a[0]}) {time.strftime('%Y-%m-%d %H:%M:%S')}")
            return 1
        time.sleep(step)
