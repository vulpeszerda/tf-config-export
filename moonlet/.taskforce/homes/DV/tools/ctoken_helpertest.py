"""DV-7999: dvops_ctoken._engine_cycled 시험 — 가짜 events.jsonl로 restarting·stopped 감지, 덜 쓴 줄, 파일 바뀜."""
import os
import sys
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "bin"))
import dvops_ctoken as c  # noqa: E402

d = tempfile.mkdtemp()
c.EVENTS = os.path.join(d, "events.jsonl")
with open(c.EVENTS, "w") as f:
    f.write('{"seq": 1, "type": "engine.restarting"}\n')  # 시작 전 기록은 무시돼야 한다
st = os.stat(c.EVENTS)
pos = (st.st_ino, st.st_size)
ok = True
seen, pos = c._engine_cycled(pos)
ok &= not seen
with open(c.EVENTS, "a") as f:
    f.write('{"seq": 2, "type": "run.started"}\n{"seq": 3, "type": "engine.restart')  # 덜 쓴 줄
seen, pos = c._engine_cycled(pos)
ok &= not seen
with open(c.EVENTS, "a") as f:
    f.write('ing", "by": "/DV"}\n')
seen, pos = c._engine_cycled(pos)
ok &= seen
# 파일 바꿔 끼움(작아짐) → 처음부터
os.unlink(c.EVENTS)
with open(c.EVENTS, "w") as f:
    f.write('{"seq": 9, "type": "engine.stopped", "signal": 15}\n')
seen, pos = c._engine_cycled(pos)
ok &= seen
print("OK" if ok else "FAIL")
sys.exit(0 if ok else 1)
