"""DV-1831: 세션마다 atis-latch 값이 비었는지와 요청 모양·첫 요청 설정이 같은지 본다(읽기 전용)."""
import collections
import datetime
import difflib
import glob
import hashlib
import json
import os

KST = datetime.timezone(datetime.timedelta(hours=9))
texts = {}
for f in sorted(glob.glob(os.path.expanduser("~/.claude/projects/-Users-stella-workspace-moonlet--taskforce-homes-*/*.jsonl")),
                key=os.path.getmtime):
    atis, shapes, params, first, sysmsg = collections.Counter(), set(), set(), None, None
    ids, tools = set(), 0
    for line in open(f, errors="replace"):
        try:
            e = json.loads(line)
        except ValueError:
            continue
        t = e.get("type")
        if t == "atis-latch":
            atis["빈값" if not e.get("atis") else hashlib.sha1(e["atis"].encode()).hexdigest()[:6]] += 1
        elif t == "api-request-shape":
            shapes.add(e["shapeHash"][:6])
        elif t == "api-request":
            params.add(hashlib.sha1(json.dumps(e["params"], sort_keys=True).encode()).hexdigest()[:6])
        elif t == "api-request-blob" and e["message"].get("role") == "system" and sysmsg is None:
            sysmsg = "\n".join(c.get("text", "") for c in e["message"]["content"] if isinstance(c, dict))
        elif t == "assistant":
            m = e["message"]
            ids.add(m.get("id"))
            tools += sum(1 for b in m.get("content") or [] if isinstance(b, dict) and b.get("type") == "tool_use")
        if e.get("timestamp") and not first:
            first = datetime.datetime.fromisoformat(e["timestamp"].replace("Z", "+00:00")).astimezone(KST)
    name = os.path.basename(f)[:8]
    texts[name] = sysmsg or ""
    print(f.split("homes-")[1].split("/")[0], name, f"{first:%m-%d %H:%M}" if first else "?",
          f"tool/api={tools / max(len(ids), 1):.2f}", "atis", dict(atis), "shape", sorted(shapes), "params", sorted(params))
print("--- 시스템 메시지 차이 def968ff → 5df682be")
for d in difflib.unified_diff(texts.get("def968ff", "").splitlines(), texts.get("5df682be", "").splitlines(), lineterm="", n=0):
    print(d[:200])
