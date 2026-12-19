#!/usr/bin/env python3
"""share-file list 출력 거르기(DV-472·DV-473). stdin = ingress `--json file_list` 결과.

인자: [--all] [<문자열>]
- <문자열>: hash나 파일명에 그 문자열(대소문자 무시)이 든 줄만.
- --all: 전부.
- 아무것도 없으면: 최근 20줄 + 전체 개수.
"최근"은 공유 폴더(SHARE_DIR/<hash>) 하드링크의 ctime 순 — ingress 메타데이터엔 시각이 없다.
"""
import json
import os
import sys
from pathlib import Path

LIMIT = 20


def main(argv):
    show_all = "--all" in argv
    rest = [a for a in argv if a != "--all"]
    pattern = rest[0].lower() if rest else None
    data = json.load(sys.stdin) or {}
    share = Path(os.environ.get("SHARE_DIR") or Path.home() / "workspace/devops/.share")

    def ctime(h):
        try:
            return (share / h).stat().st_ctime
        except OSError:
            return 0.0

    if not data:
        print("(no files)")
        return 0
    rows = sorted(data.items(), key=lambda kv: ctime(kv[0]), reverse=True)  # 최근 것이 위
    if pattern:
        rows = [(h, m) for h, m in rows if pattern in h.lower() or pattern in str(m.get("name", "")).lower()]
        if not rows:
            print(f"(일치 없음: {rest[0]})")
            return 0
    total = len(rows)
    if not pattern and not show_all:
        rows = rows[:LIMIT]
    for h, m in rows:
        print(f"{h}\t{m.get('name', '')}")
    if not pattern and not show_all and total > LIMIT:
        print(f"-- 전체 {total}개 중 최근 {LIMIT}개. 거르기: share-file list <문자열> · 전부: share-file list --all")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
