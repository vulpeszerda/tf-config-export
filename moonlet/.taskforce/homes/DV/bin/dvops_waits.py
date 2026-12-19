"""DV-1848: 언제 될지 모르는 조건을 실행 자리 없이 기다린다(tf await는 기다리는 내내 층 실행 자리 하나를 쓴다).

  waits add <티켓> --until "YYYY-MM-DD HH:MM" [--at "YYYY-MM-DD HH:MM"] --then "<깨어나면 할 일>" [--why "<지금 판정>"] [--from AW-n] -- <dvops 하위 명령…>
      — 티켓을 대기 자리(paused 티켓 HUB)에 블로커로 걸고 work/waits.json에 적는다. 부른 뒤 실행을 끝낸다.
        걸기 직전에 progress를 "<판정> — <기한>까지 조건(…) 대기 · 깨어나면: …"으로 바꾼다(DV-11038, 기한을 늘려 다시 걸 때도).
        명령은 한 번 보고 바로 끝나는 꼴(기다리는 초 = 0)로 준다: 0이면 깨움, 1이면 아직. --at 전에는 돌리지 않는다.
        --from: 그 await를 대신한다(블로커 풀기 → 취소 → 돌고 있으면 프로세스 끄기)
  waits list                — 무엇을 보나 · 어느 티켓을 깨우나 · 기한 · 마지막으로 본 때
  waits sweep               — 타이머 cond-watch의 [gates](10분마다). 조건이 됐거나 기한이 지난 티켓에 note를 남기고 깨운다.
                              0 정상 · 1 깨우지 못함, 또는 30분 넘게 늦은 게이트(dvops_gatelog.alarm)가 있음(claude가 이어받는다)
  waits await-kill <AW-n>   — 취소를 요청한 내 await의 프로세스를 끈다(엔진이 취소를 안 봄, DV-1844). 기다리는 티켓이 남았으면 거절
"""
import fcntl
import json
import os
import re
import signal
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime

DV = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FILE = f"{DV}/work/waits.json"  # {"hub": ID, "waits": [...]}
FMT = "%Y-%m-%d %H:%M"
TERMINAL = ("done", "dropped", "cancelled")


def _tf(*args):
    p = subprocess.run(["tf", *args], cwd=DV, capture_output=True, text=True, timeout=60)
    if p.returncode:
        raise RuntimeError(f"tf {' '.join(args[:3])} 실패: {(p.stdout + p.stderr).strip()[-400:]}")
    return p.stdout


def _show(tid):
    return json.loads(_tf("show", tid))


def _open(t):
    return [b["blocker_id"] for b in t.get("blockers", []) if not b.get("resolved_at")]


def _load():
    if not os.path.exists(FILE):
        return {"hub": None, "waits": []}
    with open(FILE) as f:
        return json.load(f)


class _Edit:
    """work/waits.json을 잠그고 고친다(실행 여럿이 함께 써도 줄을 잃지 않게)."""

    def __enter__(self):
        self.lock = open(FILE + ".lock", "w")
        fcntl.flock(self.lock, fcntl.LOCK_EX)
        self.d = _load()
        return self.d

    def __exit__(self, exc, *_):
        if exc is None:
            with open(FILE + ".tmp", "w") as f:
                json.dump(self.d, f, ensure_ascii=False, indent=1)
            os.replace(FILE + ".tmp", FILE)
        self.lock.close()


def hub_id():
    return _load()["hub"]


def waiting_for(tid):
    """이 티켓이 기다리는 명령(배열) — 대기 목록에 없으면 None."""
    short = tid.split(".")[-1]
    return next((w["cmd"] for w in _load()["waits"] if w["ticket"].split(".")[-1] == short), None)


def _hub(d):
    if d["hub"] and _show(d["hub"])["status"] == "paused":
        return d["hub"]
    body = ("조건을 며칠씩 기다리는 /DV 티켓들이 블로커로 걸어 두는 자리다. 일이 아니다 — 이 티켓을 다시 진행(resume)하거나 취소하면 "
            "기다리던 티켓이 조건 없이 한꺼번에 깨어난다.\n\n"
            "## 배경\n`tf await`는 기다리는 내내 층 실행 자리 하나를 쓴다(DV-1848). 그래서 조건은 DV 타이머 `cond-watch`가 10분마다 보고, "
            "된 티켓만 이 블로커에서 풀어 깨운다.\n\n## 확인\n- 목록: DV 홈 `work/waits.json`, `python3 bin/dvops.py waits list`")
    data = json.dumps({"action": "대기 자리(일 아님)", "target": "DV 홈 work/waits.json"}, ensure_ascii=False)
    f = f"{DV}/work/waits-hub.md"
    with open(f, "w") as fh:
        fh.write(body)
    cur = "moonlet.DV-1848"  # 멈추기 전에 꺼내지 않게 열린 티켓 뒤에 세운다(이미 끝났으면 바로 뒤의 pause가 막는다)
    out = json.loads(_tf("send", "/DV", "ops", "--title", "[대기 자리] 조건을 기다리는 DV 티켓들의 블로커 — 일 아님, 닫지 않기",
                         "--body-file", f, "--data", data, "--priority", "P2", "--after", cur, "--allow-duplicate"))
    d["hub"] = out if isinstance(out, str) else out["id"]
    _tf("ticket", "pause", d["hub"], "--reason", "대기 자리라 꺼내지 않는다(DV-1848)")
    return d["hub"]


def add(a):
    if "--" not in a:
        print(__doc__)
        return 2
    i = a.index("--")
    head, cmd = a[:i], a[i + 1:]
    opt = {head[k][2:]: head[k + 1] for k in range(1, len(head) - 1, 2)}
    if not (head and cmd and opt.get("until") and opt.get("then")) or set(opt) - {"until", "at", "then", "from", "why"}:
        print(__doc__)
        return 2
    for k in ("until", "at"):
        if opt.get(k):
            datetime.strptime(opt[k], FMT)
    t = _show(head[0])
    if t["status"] == "doing":  # DV-11038: 걸면 todo로 내려가 progress를 못 쓰니, 거는 직전에 지금 판정·기한을 쓴다(DV-11015: 옛 기한이 남아 Leader가 판정을 다시 시킴)
        msg = f"{opt['why'] + ' — ' if opt.get('why') else ''}{opt['until']}까지 조건({' '.join(cmd)[:50]}) 대기 · 깨어나면: {opt['then']}"
        _tf("progress", t["id"], " ".join(msg.split())[:200])
    else:
        print(f"progress 못 씀: {t['id']} {t['status']}(doing 아님) — 옛 progress가 남는다")
    with _Edit() as d:
        hub = _hub(d)
        d["waits"] = [w for w in d["waits"] if w["ticket"] != t["id"]]
        _tf("block", t["id"], hub)
        d["waits"].append({"ticket": t["id"], "cmd": cmd, "until": opt["until"], "at": opt.get("at"), "then": opt["then"],
                           "from": opt.get("from"), "added": time.strftime(FMT), "errors": 0})
    print(f"{t['id']} → 대기 자리 {hub} · 기한 {opt['until']}")
    if opt.get("from"):
        aw = _show(opt["from"])
        _tf("unblock", t["id"], aw["id"])
        if aw["status"] not in TERMINAL:
            _tf("cancel", aw["id"], f"자리를 쓰지 않는 waits로 옮김({t['id']}, DV-1848)")
        if aw["status"] == "doing":
            return await_kill(aw["id"])
        print(f"{aw['id']} {aw['status']} → {_show(aw['id'])['status']}")
    return 0


def await_kill(tid):
    t = _show(tid)
    if t["from_addr"] != "/DV" or t["to_addr"] != "@await" or t["status"] != "doing":
        print(f"거절: {t['id']} {t['from_addr']} → {t['to_addr']} {t['status']} — 내가 맡긴 doing await만")
        return 2
    if not any(x["type"] == "cancel_request" for x in t["log"]):
        print(f"거절: {t['id']}는 취소를 요청하지 않았다")
        return 2
    held = [x["id"] for x in json.loads(_tf("inbox")) if t["id"] in x.get("blocked_by", [])]
    if held:
        print(f"거절: {held}가 아직 기다린다")
        return 2
    want = " ".join(t["data"]["command"][1:])  # 첫 토큰(python3)은 ps에서 실제 경로로 바뀐다
    ps = subprocess.run(["ps", "-axo", "pid=,ppid=,args="], capture_output=True, text=True).stdout.splitlines()
    rows = [m.groups() for m in (re.match(r"\s*(\d+)\s+(\d+)\s+(.*)", l) for l in ps) if m]
    args = {p: x for p, _, x in rows}
    hit = [(int(p), pp) for p, pp, x in rows if x.endswith(" " + want) and "taskforce" in args.get(pp, "")
           and "python" in x.split(" bin/")[0].lower()]
    if len(hit) != 1:
        print(f"거절: 맞는 프로세스가 {len(hit)}개 {hit} — '{want}'")
        return 2
    pid = hit[0][0]
    if os.getpgid(pid) != pid:
        print(f"거절: pid {pid}가 자기 그룹의 머리가 아니다")
        return 2
    print(f"끔: pid {pid} (부모 {hit[0][1]} {args[hit[0][1]][:120]})")
    os.killpg(pid, signal.SIGTERM)
    for _ in range(30):
        time.sleep(1)
        s = _show(t["id"])["status"]
        if s != "doing":
            print(f"{t['id']} doing → {s}")
            return 0
    print(f"{t['id']}가 30초 안에 안 닫힘")
    return 1


def _run(w):
    if w.get("at") and datetime.now() < datetime.strptime(w["at"], FMT):
        return 1, f"{w['at']} 전"
    try:
        p = subprocess.run([sys.executable, "bin/dvops.py", *w["cmd"]], cwd=DV, capture_output=True, text=True, timeout=200)
    except subprocess.TimeoutExpired:
        return 124, "200초 안에 안 끝남"
    out = (p.stdout + p.stderr).strip()
    return (70 if p.returncode == 1 and "Traceback (most recent" in out else p.returncode), out


def sweep():
    d = _load()
    if not d["waits"]:
        print("기다리는 것 없음")
        return 0
    with ThreadPoolExecutor(8) as ex:
        res = list(ex.map(_run, d["waits"]))
    bad, gone, seen = 0, [], {}
    for w, (rc, out) in zip(d["waits"], res):
        tid, why = w["ticket"], None
        err = w.get("errors", 0) + 1 if rc not in (0, 1) else 0
        seen[tid] = {"last": time.strftime(FMT), "rc": rc, "errors": err}
        if rc == 0:
            why = "조건이 됐다(종료 0)"
        elif err >= 3:
            why = f"확인 명령이 3번 이어 실패했다(종료 {rc})"
        elif datetime.now() > datetime.strptime(w["until"], FMT):
            why = f"기한 {w['until']}이 지났다(마지막 종료 {rc})"
        print(f"{tid} rc {rc} {why or '아직'} · {(out.splitlines() or [''])[0][:120]}")
        if not why:
            continue
        try:
            t = _show(tid)
            if t["status"] not in TERMINAL and d["hub"] in _open(t):
                f = f"{DV}/work/waits-note-{tid.split('.')[-1]}.md"
                with open(f, "w") as fh:
                    fh.write(f"기다리던 조건의 확인이 끝나 깨웠다: {why}\n깨어나면 할 일: {w['then']}\n\n"
                             f"- 명령: `python3 bin/dvops.py {' '.join(w['cmd'])}`\n- 본 때: {time.strftime(FMT)} · 기한 {w['until']}\n\n"
                             f"```\n{out[-2800:]}\n```")
                _tf("note", tid, "--text-file", f)
                _tf("unblock", tid, d["hub"])
            gone.append((tid, w["added"]))
        except (RuntimeError, ValueError, subprocess.TimeoutExpired) as e:
            bad = 1
            print(f"  깨우지 못함: {e} — note를 남기고 `tf unblock {tid} {d['hub']}` 한 뒤 work/waits.json에서 그 줄을 지운다")
    with _Edit() as d:  # 그 사이 add된 줄은 그대로 둔다
        d["waits"] = [dict(w, **seen.get(w["ticket"], {})) for w in d["waits"] if (w["ticket"], w["added"]) not in gone]
    return bad


def main(a):
    if a[:1] == ["add"]:
        return add(a[1:])
    if a == ["sweep"]:
        import dvops_gatelog
        bad = sweep()
        return dvops_gatelog.alarm() or bad
    if a[:1] == ["await-kill"] and len(a) == 2:
        return await_kill(a[1])
    if a == ["list"]:
        d = _load()
        print(f"대기 자리 {d['hub']} · {len(d['waits'])}건")
        for w in d["waits"]:
            print(f"{w['ticket']} | {' '.join(w['cmd'])}{' (' + w['at'] + '부터)' if w.get('at') else ''} | 기한 {w['until']} | "
                  f"마지막 {w.get('last', '-')} rc {w.get('rc', '-')} | {w['then'][:80]}")
        return 0
    print(__doc__)
    return 2
