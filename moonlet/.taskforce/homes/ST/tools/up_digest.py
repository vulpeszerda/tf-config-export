"""결정 티켓 여러 개의 질문·추천·근거·답만 뽑아 본다. 볼 수 없는 것은 '못 봄'으로 적는다.
쓰기: python3 tools/up_digest.py UP-284 UP-304 ...
"""
import json
import subprocess
import sys
import time

for tid in sys.argv[1:]:
    p = subprocess.run(["tf", "show", tid], capture_output=True, text=True)
    if p.returncode:
        print(f"== {tid} 못 봄: {(p.stderr or p.stdout).strip()[:60]}")
        continue
    t = json.loads(p.stdout)
    d = t.get("data") or {}
    day = time.strftime("%Y-%m-%d", time.localtime(t["updated_at"]))
    print(f"== {tid} [{day}] {t['title']}")
    print(f"   추천: {d.get('recommendation')} / 근거: {d.get('reasons')}")
    for o in d.get("options") or []:
        print(f"   - {o.get('id')}: {o.get('label')} — {o.get('effect')}{' (추천)' if o.get('recommended') else ''}")
    print(f"   답: {t.get('result')}")
    hits = [ln.strip()[:160] for ln in (t.get("body") or "").splitlines() if "번거" in ln]
    print(f"   본문의 '번거': {hits or '없음'}")
