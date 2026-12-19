"""DV-1874: 타이머 게이트가 언제 돌았나 — 엔진 #464(한도 쉼 중에도 게이트가 돈다)를 운영에서 확인한다.

  (alarm)                 — cond-watch 게이트(waits sweep) 끝에 늘 돈다: 새로 30분 넘게 늦은 게이트가 있으면 1 → claude가 이어받는다. 티켓이 닫혀도 남는다
  gatelog report [개수]   — 줄마다 생김·시작·지연·쉼 중인지·그때 DV doing 수(기본: 쉼 중인 줄과 5분 넘게 늦은 줄 전부, 개수를 주면 최근 그만큼)
  gatelog selftest        — alarm 판정·기록 시험(운영 기록은 안 건드림)
DV-1874(12-02 닫음)에 쓴 check·busy는 걷었다.

기록은 dvops.py main이 게이트로 불렸을 때(SDK가 TF_TICKET_ID를 줌) work/gatelog.jsonl에 한 줄씩 남긴다.
쉼 중이면 엔진이 TF_GATE_ONLY를 준다(runner.py). pending = 새 설치본으로 다시 뜨기를 기다리는 중(upgrade.json이 있음).
"""
import json
import os
import subprocess
import time

DV = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOG = f"{DV}/work/gatelog.jsonl"
MARK = "/Users/stella/workspace/moonlet/.taskforce/upgrade.json"
GATES = {("media", "gpu-watch"): "gpu-watch", ("waits", "sweep"): "cond-watch", ("release-gate",): "release-batch", ("build", "clean"): "build-clean",
         ("screens", "gate"): "screen-verify"}


def _tf(*a):
    return json.loads(subprocess.run(["tf", *a], cwd=DV, capture_output=True, text=True, timeout=15).stdout)


def record(a):
    """게이트로 불렸으면 한 줄 적는다. 기록이 실패해도 게이트는 그대로 돈다."""
    kind, tid = GATES.get(tuple(a)), os.environ.get("TF_TICKET_ID")
    if not kind or not tid:
        return
    row = {"at": time.time(), "kind": kind, "ticket": tid, "rest": bool(os.environ.get("TF_GATE_ONLY")), "pending": os.path.exists(MARK)}
    try:
        row["doing"] = sum(t["status"] == "doing" for t in _tf("inbox"))  # inbox만(타이머 실행은 빠진다)
    except Exception:
        row["doing"] = None
    try:
        row["made"] = _tf("show", tid)["created_at"]
    except Exception:
        row["made"] = None
    try:
        with open(LOG, "a") as f:
            f.write(json.dumps(row) + "\n")
    except OSError:
        pass


def rows():
    if not os.path.exists(LOG):
        return []
    with open(LOG) as f:
        return [json.loads(x) for x in f if x.strip()]


def timed(rs):
    """지연을 잴 줄: 티켓마다 첫 게이트만(쉼 중 0이 아니게 끝나면 쉼 뒤에 다시 돌아 늦어 보인다), 쉼 중·옛 엔진 줄은 뺀다."""
    first = {}
    for r in rs:
        first.setdefault(r.get("ticket") or id(r), r)
    return [r for r in first.values() if r.get("made") and not r["rest"] and not r["pending"]]


def fresh_late(rs, tid):
    """앞선 cond-watch 티켓 뒤로 새로 생긴, 30분 넘게 늦은 줄 — 한 번 늦은 것은 cond-watch 한 번만 알린다."""
    prev = max((i for i, r in enumerate(rs) if r["kind"] == "cond-watch" and r["ticket"] != tid
                and not any(x["ticket"] == tid for x in rs[:i])), default=-1)
    return [r for r in timed(rs) if r["at"] - r["made"] > 1800 and not any(r is x for x in rs[:prev + 1])]


def alarm():
    """waits sweep(cond-watch 게이트) 끝에 부른다. 1 = 새로 30분 넘게 늦은 게이트가 있다 → claude가 이어받는다(DV-1874가 닫힌 뒤에도 본다)."""
    tid = os.environ.get("TF_TICKET_ID")
    if not tid:
        return 0
    late = fresh_late(rows(), tid)
    for r in late:
        print(f"[게이트 늦음] {r['kind']} {r['ticket']} {(r['at'] - r['made']) / 60:.0f}분 (시작 "
              f"{time.strftime('%m-%d %H:%M', time.localtime(r['at']))}, DV doing {r['doing']})")
    if late:
        print("→ 엔진 #464 2번(실행 자리·순서, 보류)의 다시 볼 조건이다. notes/dv1874-timer-gates.md로 원인(자리·엔진이 꺼져 있었음·내려놓고 산 실행)을 "
              "가르고, 자리·순서 때문이면 /Leader decision(engine-issue로 올릴지), 아니면 이 티켓 결과에만 적고 done.")
    elif os.path.exists(LOG) and os.path.getsize(LOG) > 1_000_000:
        os.replace(LOG, LOG + ".1")
    return 1 if late else 0


def report(n=None):
    rs = rows()
    hm = lambda t: time.strftime("%m-%d %H:%M:%S", time.localtime(t))
    print(f"기록 {len(rs)}줄 · {hm(rs[0]['at']) + '부터' if rs else '없음'} · 쉼 중 {sum(r['rest'] for r in rs)}줄")
    for r in (rs[-n:] if n else rs):
        try:
            made = _tf("show", r["ticket"])["created_at"]
        except Exception:
            made = None
        late = r["at"] - made if made else None
        if n or r["rest"] or late is None or late > 300:
            print(f"| {r['kind']} {r['ticket'].split('.')[-1]} | 생김 {hm(made) if made else '모름'} | 시작 {hm(r['at'])} | "
                  f"{'지연 %.1f분' % (late / 60) if late is not None else '지연 모름'} | {'쉼 중' if r['rest'] else '평소'} | "
                  f"doing {r['doing']}+이 실행 | {'옛 엔진' if r['pending'] else '새 엔진'} |")
    return 0


def selftest():
    bad = []
    def g(tid, late, kind="cond-watch", rest=False):
        return {"at": 1e6 + late, "made": 1e6, "kind": kind, "ticket": tid, "rest": rest, "pending": False, "doing": 0}
    for n, rs, want in [("이번에 새로 늦음", [g("a", 0), g("b", 1900, "gpu-watch"), g("c", 0)], ["b"]),
                        ("cond-watch 자신이 늦음", [g("a", 0), g("c", 1900)], ["c"]),
                        ("앞 cond-watch가 이미 본 것", [g("b", 1900, "gpu-watch"), g("a", 0), g("c", 0)], []),
                        ("쉼 중 돌고 쉼 뒤 다시 돎", [g("a", 0), g("c", 0, rest=True), g("c", 1900)], []),
                        ("알린 티켓의 게이트가 다시 돎", [g("a", 0), g("b", 1900, "gpu-watch"), g("c", 0), g("c", 60)], ["b"]),
                        ("뒤 cond-watch가 먼저 돎", [g("a", 0), g("b", 1900, "gpu-watch"), g("c", 0), g("d", 0), g("c", 60)], ["b"]),
                        ("29분", [g("c", 1740)], [])]:
        if [r["ticket"] for r in fresh_late(rs, "c")] != want:
            bad.append(n)
    global LOG
    LOG = LOG + ".test"
    os.environ.update(TF_TICKET_ID="moonlet.DV-0", TF_GATE_ONLY="moonlet.DV-0")
    record(["waits", "list"])  # 게이트가 아니면 안 적는다
    record(["waits", "sweep"])
    got = rows()
    print(got)
    if os.path.exists(LOG):
        os.remove(LOG)
    if len(got) != 1 or not got[0]["rest"] or got[0]["kind"] != "cond-watch" or got[0]["doing"] is None:
        bad.append("기록")
    print("통과" if not bad else f"틀림 {bad}")
    return 1 if bad else 0


def main(a):
    if a[:1] == ["report"]:
        return report(int(a[1]) if len(a) > 1 else None)
    if a == ["selftest"]:
        return selftest()
    print(__doc__)
    return 2
