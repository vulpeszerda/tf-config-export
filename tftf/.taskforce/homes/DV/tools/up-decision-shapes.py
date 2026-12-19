"""@up decision의 data 모양을 센다(issue #504 — 새 검사가 실제 경로를 막는지). 인자: 티켓 DB 경로(읽기 전용으로 연다)."""
import collections
import json
import sqlite3
import sys

db = sqlite3.connect(f"file:{sys.argv[1]}?mode=ro", uri=True)
c = collections.Counter()
bad = []
for tid, data, title in db.execute("SELECT id, data, title FROM tickets WHERE to_addr='@up' AND kind='decision'"):
    d = json.loads(data or "{}") if data else {}
    d = d if isinstance(d, dict) else {}
    opts = d.get("options")
    ok_opts = isinstance(opts, list) and len(opts) >= 2
    key = ("options" if ok_opts else "") + ("+human_task" if d.get("human_task") else "") + ("+question" if d.get("question") else "")
    c[key or "NONE"] += 1
    if not (ok_opts or d.get("human_task") or d.get("question")):
        bad.append((tid, sorted(d), title[:60]))
    if d.get("human_task") and d.get("instance"):
        bad.append((tid, "human_task+instance", title[:60]))
print(dict(c))
for b in bad[-15:]:
    print(b)
print("bad", len(bad))
