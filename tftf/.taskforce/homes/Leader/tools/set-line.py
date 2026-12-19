"""장부의 한 줄을 통째로 바꾼다: set-line.py <파일> <바꿀 줄의 시작 문자열> <새 줄이 든 파일>
시작 문자열로 시작하는 줄이 정확히 하나여야 한다(usage-report의 비교 기준 줄 바꿔 쓰기 등)."""
import sys

path, prefix, newfile = sys.argv[1:4]
lines = open(path, encoding="utf-8").read().split("\n")
hits = [i for i, l in enumerate(lines) if l.startswith(prefix)]
if len(hits) != 1:
    sys.exit(f"맞는 줄 {len(hits)}개 — 하나여야 함")
lines[hits[0]] = open(newfile, encoding="utf-8").read().rstrip("\n")
open(path, "w", encoding="utf-8").write("\n".join(lines))
print(f"{path}:{hits[0] + 1} 바꿈")
