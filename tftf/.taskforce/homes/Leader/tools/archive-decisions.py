"""daily-report 뒤 notes/decisions.md의 결정 항목(첫 `## 20` 제목부터 끝까지)을
notes/archive/decisions-<YYYY-MM>.md 끝으로 옮기고, decisions.md엔 머리말만 남긴다.
쓰는 법: python3 tools/archive-decisions.py <YYYY-MM> [보고 티켓]
"""
import sys, pathlib, re

month = sys.argv[1] if len(sys.argv) > 1 else ""
if not re.fullmatch(r"\d{4}-\d{2}", month):
    print(__doc__)
    sys.exit(2)
tag = sys.argv[2] if len(sys.argv) > 2 else ""
src = pathlib.Path("notes/decisions.md")
dst = pathlib.Path(f"notes/archive/decisions-{month}.md")
text = src.read_text()
i = text.find("\n## 20")
if i < 0:
    print("옮길 항목 없음")
    sys.exit(0)
head, body = text[: i + 1], text[i + 1 :].rstrip() + "\n"
note = f"\n<!-- {tag}에 실림 -->\n" if tag else "\n"
with dst.open("a") as f:
    f.write(note + body)
src.write_text(head)
print(f"옮김: {body.count(chr(10) + '## ') + 1}개 → {dst}")
