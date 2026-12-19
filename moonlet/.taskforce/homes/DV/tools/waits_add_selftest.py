"""DV-11038: waits add가 block 전에 progress를 쓰는지(가짜 tf로, 파일은 임시 경로)."""
import os
import sys
import tempfile

DV = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, f"{DV}/bin")
import dvops_waits as w  # noqa: E402

calls = []
w.FILE = os.path.join(tempfile.mkdtemp(), "waits.json")
w._tf = lambda *a: calls.append(a) or ""
for st in ("doing", "todo"):
    calls.clear()
    w._show = lambda tid, st=st: {"id": tid, "status": "paused" if "HUB" in tid else st}
    w._load = lambda: {"hub": "moonlet.HUB-1", "waits": []}
    w.add(["moonlet.DV-1", "--until", "2027-01-08 07:40", "--why", "노드 0개", "--then", "notes 절차대로", "--", "vpn-nodes", "0"])
    print(st, [c[:2] + ((c[2][:200],) if c[0] == "progress" else ()) for c in calls])
    if st == "doing":
        assert calls[0][0] == "progress" and calls[1][0] == "block" and len(calls[0][2]) <= 200, calls
    else:
        assert calls[0][0] == "block", calls
print("ok")
