"""DV-3793: 엔진 DB(읽기 전용)에서 노바 세션 하나의 턴 글·답을 찍는다."""
import sqlite3
import sys

sid = int(sys.argv[1])
cc = sqlite3.connect("file:/Users/stella/srv/moonlet/data/cc/engine.db?mode=ro", uri=True)
for tbl in ("cc_turns", "cc_sessions", "cc_session_scopes"):
    print(tbl, [r[1] for r in cc.execute(f"PRAGMA table_info({tbl})")])
cols = [r[1] for r in cc.execute("PRAGMA table_info(cc_turns)")]
for r in cc.execute("SELECT * FROM cc_turns WHERE session_id=? ORDER BY id", (sid,)):
    d = dict(zip(cols, r))
    print("---", {k: (str(v)[:1500] if v is not None else None) for k, v in d.items()})
for r in cc.execute("SELECT kind, data FROM cc_events WHERE session_id=? AND kind IN ('turn_end','user_text','message') ORDER BY seq", (sid,)):
    print("===", r[0], r[1][:2500])
