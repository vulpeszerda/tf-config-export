"""daily-report 집계: 스킬 daily-report의 "모을 것" 중 명령으로 나오는 값을 한 번에 짧게 낸다(LEADER-1303).
쓰는 법: python3 tools/daily-collect.py <since> <work 폴더>
원본은 <work 폴더>/stats.json·events.json·transitions.json에 남는다 — 더 볼 칸이 있으면 그 파일을 jq로.
판단(무엇을 실을지, 줄일 곳)은 하지 않는다. complexity 줄은 notes/complexity-trend.md 형식의 앞부분만 만든다."""
import json
import os
import subprocess
import sys

since, out = sys.argv[1], sys.argv[2]
os.makedirs(out, exist_ok=True)
HOME = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def run(args, name):
    path = os.path.join(out, name)
    with open(path, "w") as f:
        subprocess.run(["tf", *args], stdout=f, check=True)
    return json.load(open(path))


def line(k, v):
    print(k, json.dumps(v, ensure_ascii=False, separators=(",", ":")))


s = run(["observe", "--stats", "--since", since], "stats.json")
ev = run(["observe", "--type", "module.", "--since", since, "--limit", "3000"], "events.json")
ev += run(["observe", "--type", "engine.upgrade", "--since", since, "--limit", "3000"], "engine.json")
tr = run(["observe", "--type", "ticket.transition", "--since", since, "--limit", "3000"], "transitions.json")

line("total", {k: v for k, v in s["total"].items() if k != "usage"})
print("## groups (받은 것·열린 것이 있는 종류만, EW watch 제외)")
for g in s["groups"]:
    if (g["received"] or g["open"]) and not (g["to"] == "/EW" and g["kind"] == "watch"):
        line("-", {k: g[k] for k in ("to", "kind", "received", "open", "rewakes", "outcomes", "rejected") if g.get(k)})
ew = next((g for g in s["groups"] if g["to"] == "/EW" and g["kind"] == "watch"), None)
if ew:
    line("EW watch", {"received": ew["received"], "outcomes": ew["outcomes"]})

print("## 변경·업그레이드 이벤트 (backoff 제외)")
for e in ev:
    if e["type"].startswith("module.backoff"):
        continue
    keep = {k: e[k] for k in ("at", "type", "module", "by", "ticket", "summary", "files", "reason", "rolled_back") if k in e}
    for k in ("installed", "base"):
        if k in e:
            keep[k] = e[k][:7]
    keep["at"] = keep["at"][5:16]
    line("-", keep)
backoff = [e for e in ev if e["type"] == "module.backoff"]
if backoff:
    line("backoff", [{"module": e["module"], "failure": e.get("failure"), "at": e["at"][5:16]} for e in backoff])

print("## DV가 done 한 티켓")
for tid in dict.fromkeys(e["ticket"] for e in tr if e.get("by") == "/DV" and e.get("to") == "done"):
    t = run(["show", tid], "show.json")
    res = str(t.get("result") or "").strip().splitlines()
    line("-", {"ticket": tid, "kind": t["kind"], "title": t["title"][:60], "result": (res[0] if res else "")[:120]})

# 순 복잡도: 층 규칙 글자 수 · 모듈별 prompt(기준선 대비 %) · tf 코드 줄 수
sz = s.get("sizes") or {}
base_path = os.path.join(os.path.dirname(HOME), "AU", "notes", "prompt-baseline.json")
base = json.load(open(base_path))["modules"] if os.path.exists(base_path) else {}
order = ["/Leader", "/DV", "/LN", "/AR", "/AU", "/ST", "/EW"]
parts = []
for m in order:
    p = (sz.get("modules") or {}).get(m, {}).get("prompt")
    b = base.get(m, {}).get("prompt")
    if p is None:
        continue
    parts.append(f"{p:,}" + (f"({round(100 * (p - b) / b):+d}%)" if b else ""))
pc = "·".join(f"{m[1:]} {v['last']:,}" for m, v in (s.get("prompt_chars") or {}).items())
line("complexity", {"rules_local": (sz.get("rules") or {}).get("local"), "prompt": "/".join(parts),
                    "prompt_chars": pc, "code_lines": sz.get("code_lines")})

print("## notes")
dec = [ln.rstrip() for ln in open(os.path.join(HOME, "notes", "decisions.md")) if ln.startswith("## ")]
line("decisions.md 제목", dec)
pend = open(os.path.join(HOME, "notes", "pending.md")).read().split("\n## ")
sec = next((p for p in pend if p.startswith("daily-report에 넣을 것")), "")
line("pending 넣을 것", [ln for ln in sec.splitlines()[1:] if ln.strip()])
