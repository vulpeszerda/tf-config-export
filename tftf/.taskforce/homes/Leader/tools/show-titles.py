"""티켓 여러 개의 from·kind·title·결과 첫 줄을 한 줄씩 낸다. 사용: python3 tools/show-titles.py <ID> [<ID> ...]"""
import json
import subprocess
import sys

for tid in sys.argv[1:]:
    out = subprocess.run(["tf", "show", tid, "--json"], capture_output=True, text=True)
    if out.returncode != 0:
        out = subprocess.run(["tf", "show", tid], capture_output=True, text=True)
    try:
        t = json.loads(out.stdout)
    except Exception:
        print(tid, "파싱 실패", out.stdout[:120].replace("\n", " "))
        continue
    res = (t.get("result") or "").split("\n")[0][:200]
    print(json.dumps({"id": tid, "from": t.get("from_addr"), "kind": t.get("kind"),
                      "title": t.get("title"), "result": res}, ensure_ascii=False))
