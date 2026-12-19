"""DV-3793: 운영 이용 기록(읽기 전용) — 두 KST 시각 사이 한 기기의 화면·동작을 시간순으로."""
import sqlite3
import sys

start, end, dev = sys.argv[1], sys.argv[2], sys.argv[3]
db = sqlite3.connect("file:/Users/stella/srv/moonlet/data/moonlet.db?mode=ro", uri=True)
cols = [r[1] for r in db.execute("PRAGMA table_info(usage_events)")]
print(cols)
for r in db.execute("SELECT datetime(at,'+9 hours'), * FROM usage_events WHERE datetime(at,'+9 hours') BETWEEN ? AND ? "
                    "AND device_id LIKE ? AND target NOT LIKE '/api/%' AND target != 'public' ORDER BY at", (start, end, dev + "%")):
    d = dict(zip(["kst"] + cols, r))
    d.pop("device_id", None)
    d.pop("user_id", None)
    print({k: (str(v)[:200] if v is not None else None) for k, v in d.items() if v not in (None, "")})
