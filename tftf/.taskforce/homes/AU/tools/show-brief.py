"""여러 티켓의 title·상태·결과 앞부분만 짧게 보여 준다(감사 근거 훑기용).

사용: python3 tools/show-brief.py <결과 길이> <티켓ID|@ID목록파일> [...]
(@파일: 공백으로 나뉜 티켓ID들 — 셸 치환을 못 쓰니 많은 ID는 파일로 넘긴다)
"""
import json
import subprocess
import sys

n = int(sys.argv[1])
ids = []
for a in sys.argv[2:]:
    ids += open(a[1:]).read().split() if a.startswith("@") else [a]
for tid in ids:
    p = subprocess.run(["tf", "show", tid], capture_output=True, text=True)
    try:
        t = json.loads(p.stdout)
    except Exception:
        print(f"== {tid} (show 실패: {p.stderr.strip()[:200]})")
        continue
    res = (t.get("result") or "").replace("\n", " ")[:n]
    print(f"== {t.get('id')} [{t.get('status')}] {t.get('from_addr')}→{t.get('to_addr', '')} {t.get('kind')}")
    print(f"  T: {t.get('title')}")
    print(f"  R: {res}")
