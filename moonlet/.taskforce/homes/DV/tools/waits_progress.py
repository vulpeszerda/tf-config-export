"""DV-11038: 대기 중인 티켓의 progress가 실제 기한과 맞는지 한 번 본다(읽기만)."""
import json
import os
import subprocess
import sys

DV = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, f"{DV}/bin")
import dvops_waits  # noqa: E402

for w in dvops_waits._load()["waits"]:
    t = json.loads(subprocess.run(["tf", "show", w["ticket"]], cwd=DV, capture_output=True, text=True).stdout)
    keys = [k for k in t if "progress" in k.lower()]
    prog = {k: t[k] for k in keys}
    print(f"{w['ticket']} | {t['status']} | 기한 {w['until']} | {json.dumps(prog, ensure_ascii=False)[:220]}")
