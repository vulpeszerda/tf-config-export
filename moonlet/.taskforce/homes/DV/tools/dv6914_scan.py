"""DV-6914: ~/.claude/projects 대화 기록에서 Claude 인증 실패 줄의 시각·위치만 뽑는다(읽기 전용, 대화 내용은 안 찍음).

python3 tools/dv6914_scan.py [시작 'YYYY-MM-DD'(UTC)]
"""
import json
import pathlib
import re
import sys

PAT = re.compile(r"could not be refreshed|OAuth token has expired|Please run /login|authentication_error|401")
root = pathlib.Path.home() / ".claude" / "projects"
since = sys.argv[1] if len(sys.argv) > 1 else "2026-12-01"
rows = []
for f in root.rglob("*.jsonl"):
    try:
        lines = f.read_text(errors="replace").splitlines()
    except OSError:
        continue
    for ln in lines:
        if not PAT.search(ln):
            continue
        try:
            d = json.loads(ln)
        except ValueError:
            continue
        ts = d.get("timestamp", "")
        if ts < since:
            continue
        # 진짜 API 오류 줄만(대화 속 글로 언급된 것 제외)
        if not (d.get("isApiErrorMessage") or d.get("error") or d.get("type") == "system"):
            continue
        msg = d.get("message") or {}
        text = ""
        if isinstance(msg, dict):
            c = msg.get("content")
            if isinstance(c, list) and c and isinstance(c[0], dict):
                text = c[0].get("text", "")
            elif isinstance(c, str):
                text = c
        text = text or str(d.get("content") or d.get("error") or "")
        m = PAT.search(text)
        if not text and d.get("type") == "system":
            text = f"{d.get('subtype')} {d.get('level', '')} " + json.dumps(d.get("error") or d.get("content") or "", ensure_ascii=False)[:160]
        rows.append((ts, f.parent.name[-45:], d.get("type"), d.get("version", ""), d.get("entrypoint", ""),
                     text[max(0, (m.start() if m else 0) - 40):(m.end() if m else 0) + 40].replace("\n", " ")))
for r in sorted(rows):
    print(" | ".join(str(x) for x in r))
print(f"{len(rows)}줄")
