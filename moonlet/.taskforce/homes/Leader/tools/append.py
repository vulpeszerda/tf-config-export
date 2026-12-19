"""장부 덧붙이기: python3 tools/append.py <원본> <장부> [<장부> ...]

원본 파일 내용을 홈 notes/ 아래 장부 끝에 덧붙인다(LEADER-833).
`cat … >> notes/…`는 리디렉션이라 무인 실행 허용 목록에 막혀, 이 스크립트 한 꼴만 연다.
장부는 홈 notes/ 아래 .md만 받는다.
"""
import os
import sys

HOME = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NOTES = os.path.join(HOME, "notes")


def resolve(p):
    return os.path.realpath(p if os.path.isabs(p) else os.path.join(HOME, p))


def main(argv):
    if len(argv) < 3:
        print(__doc__.strip(), file=sys.stderr)
        return 2
    src = resolve(argv[1])
    text = open(src, encoding="utf-8").read()
    if text and not text.endswith("\n"):
        text += "\n"
    dsts = [resolve(p) for p in argv[2:]]
    for d in dsts:
        if not d.startswith(NOTES + os.sep) or not d.endswith(".md"):
            print(f"거절: 장부는 notes/ 아래 .md만 — {d}", file=sys.stderr)
            return 2
    for d in dsts:
        with open(d, "a", encoding="utf-8") as f:
            f.write(text)
        print(f"덧붙임: {os.path.relpath(d, HOME)} (+{len(text)}자)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
