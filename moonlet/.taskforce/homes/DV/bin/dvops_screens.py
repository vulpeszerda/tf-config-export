"""화면 검증 장부 — DV-5945(LEADER-1238, 집주인 2026-12-03 "모아서 별도 티켓에서 비정기적으로 검증").

moonlet-fix 한 건마다 찍던 전/후 스냅샷(`build snap` 한 번 583~866초)을 빼고, 앱이 그리는 것을 바꾼 머지를 장부에 적어
모아서 한 번에 본다(skills/screen-verify). 판단 없는 일(적기·조건 보기)만 한다.
  screens add <DV ID> <PR> <원 지시> <바뀐 화면(장면·route, 쉼표)> "<볼 점>" [--emu] [--now]
        — 머지된 PR 한 줄을 장부에 적는다(머지 날짜·커밋 7자는 gh로). --emu: 레이아웃·키보드라 에뮬레이터로 볼 줄
          --now: 집주인이 화면 문제를 지적한 일(재지적 등) — 다음 타이머에서 조건과 상관없이 검증
          0 적음(같은 PR이 이미 있으면 그대로 0) · 1 머지 안 됨·gh 실패
  screens now <내 ID> "<이유>"  — 검증 안 한 줄 모두에 now를 건다(집주인 화면 지적이 들어왔을 때)
  screens gate  — 타이머 screen-verify의 [gates](TF_TICKET_ID가 나). 검증 안 한 줄이 3건 이상 · 가장 오래된 줄 24시간 · now 줄이 있으면
          그 줄을 모두 내 것으로 잡고 1(claude가 검증), 아니면 0(claude 없이 끝). 다른 티켓이 6시간 안에 잡은 줄이 있으면 0
  screens list [내 ID]  — 장부 줄(ID를 주면 내가 잡은 줄만)과 지난 검증 그림 폴더(비교 기준)
  screens mark <내 ID> <줄 번호> ok | "<문제 → DV-…>"  — 검증 결과를 적는다
  screens base <내 ID> <png 폴더>  — 이번 검증 그림 폴더를 다음 비교 기준으로
  screens first-done  — DV-5946: 장부 첫 줄의 DV 티켓이 done인가(waits용). 0 끝남 · 1 아직
  screens line-done <줄> [초]  — DV-13627: 그 줄이 검증될 때까지 60초마다(tf await용). 0 검증됨(그림 폴더 출력) · 1 시간 끝
  screens first-kt-done  — DV-6932: client/의 .kt를 고친 첫 줄의 DV 티켓이 done인가(waits용). 0 끝남 · 1 아직·없음
장부: work/screen-ledger.jsonl(한 줄 = JSON 하나) · 기준: work/screen-verify.json
"""
import contextlib
import datetime as dt
import fcntl
import json
import os
import subprocess
import sys

HOME = "/Users/stella/workspace/moonlet/.taskforce/homes/DV"
LEDGER = os.environ.get("DV_SCREEN_LEDGER", f"{HOME}/work/screen-ledger.jsonl")  # 시험 때만 바꾼다
META = os.path.splitext(LEDGER)[0].replace("screen-ledger", "screen-verify") + ".json"
R = "vulpeszerda/moonlet"
BATCH = 3          # 이만큼 쌓이면 검증
MAX_AGE_H = 24     # 가장 오래된 줄이 이만큼 되면 검증
CLAIM_H = 6        # 잡은 실행이 끝나지 못하고 이만큼 지나면 다시 잡는다
KST = dt.timezone(dt.timedelta(hours=9))


def _now():
    return dt.datetime.now(KST)


def _short(tid):
    return (tid or "").removeprefix("moonlet.")


@contextlib.contextmanager
def _locked():
    os.makedirs(os.path.dirname(LEDGER), exist_ok=True)
    with open(LEDGER + ".lock", "w") as lk:
        fcntl.flock(lk, fcntl.LOCK_EX)
        rows = []
        if os.path.exists(LEDGER):
            with open(LEDGER) as f:
                rows = [json.loads(x) for x in f if x.strip()]
        box = {"rows": rows, "dirty": False}
        yield box
        if box["dirty"]:
            tmp = LEDGER + ".tmp"
            with open(tmp, "w") as f:
                for r in box["rows"]:
                    f.write(json.dumps(r, ensure_ascii=False) + "\n")
            os.replace(tmp, LEDGER)


def _line(r):
    flags = "".join([" ·에뮬레이터" if r.get("emu") else "", " ·지금" if r.get("now") else ""])
    st = r.get("status", "pending")
    if st == "claimed":
        st = f"잡음 {r.get('claimed_by')}"
    return (f"#{r['n']} {r['merged'][:16]} · PR #{r['pr']} {r['commit']} · {r['ticket']} · 원 지시 {r['origin']}"
            f" · 화면 {r['screens']} · 볼 점: {r['look']}{flags} → {st}")


def _open(r):
    return r.get("status", "pending") in ("pending", "claimed")


def add(tid, pr, origin, screens, look, flags=()):
    p = subprocess.run(["gh", "pr", "view", str(pr), "-R", R, "--json", "state,mergedAt,mergeCommit"],
                       capture_output=True, text=True)
    if p.returncode != 0:
        print(f"✘ gh pr view 실패: {p.stderr.strip()[:300]}")
        return 1
    info = json.loads(p.stdout)
    if info.get("state") != "MERGED":
        print(f"✘ PR #{pr}가 머지되지 않음({info.get('state')}) — 머지한 뒤 적는다")
        return 1
    merged = dt.datetime.fromisoformat(info["mergedAt"].replace("Z", "+00:00")).astimezone(KST)
    with _locked() as box:
        for r in box["rows"]:
            if str(r["pr"]) == str(pr):
                print(f"이미 있음: {_line(r)}")
                return 0
        r = {"n": max([x["n"] for x in box["rows"]] or [0]) + 1, "merged": merged.isoformat(timespec="seconds"),
             "pr": int(pr), "commit": (info.get("mergeCommit") or {}).get("oid", "")[:7], "ticket": _short(tid),
             "origin": origin, "screens": screens, "look": look, "emu": "--emu" in flags, "now": "--now" in flags,
             "status": "pending"}
        box["rows"].append(r)
        box["dirty"] = True
        print(f"적음: {_line(r)}")
    return 0


def now(tid, why):
    with _locked() as box:
        hit = [r for r in box["rows"] if r.get("status", "pending") == "pending"]
        for r in hit:
            r["now"] = True
            r["now_why"] = f"{_short(tid)}: {why}"
        box["dirty"] = bool(hit)
    print(f"지금 검증으로 바꿈: {len(hit)}줄" if hit else "검증 안 한 줄 없음 — 바꿀 것 없음")
    return 0


def gate():
    me = _short(os.environ.get("TF_TICKET_ID", ""))
    t = _now()
    with _locked() as box:
        rows = box["rows"]
        mine = [r for r in rows if r.get("status") == "claimed" and r.get("claimed_by") == me]
        if me and mine:
            print(f"{me}가 잡은 줄 {len(mine)}개 — claude가 이어 본다")
            return 1
        other = [r for r in rows if r.get("status") == "claimed"
                 and t - dt.datetime.fromisoformat(r["claimed_at"]) < dt.timedelta(hours=CLAIM_H)]
        if other:
            print(f"다른 검증이 진행 중({other[0]['claimed_by']}) — 다시 잡지 않음")
            return 0
        todo = [r for r in rows if _open(r)]  # 잡은 지 6시간 지난 줄도 다시 잡는다
        if not todo:
            print("검증 안 한 줄 없음")
            return 0
        oldest = min(dt.datetime.fromisoformat(r["merged"]) for r in todo)
        age_h = (t - oldest).total_seconds() / 3600
        why = ("지금 요청(집주인 화면 지적)" if any(r.get("now") for r in todo) else
               f"{len(todo)}건 쌓임" if len(todo) >= BATCH else
               f"가장 오래된 줄 {age_h:.0f}시간" if age_h >= MAX_AGE_H else None)
        if not why:
            print(f"아직 — {len(todo)}건(기준 {BATCH}) · 가장 오래된 줄 {age_h:.1f}시간(기준 {MAX_AGE_H})")
            return 0
        if not me:
            print(f"검증할 때({why}) — 그러나 TF_TICKET_ID가 없어 잡지 않음")
            return 1
        for r in todo:
            r.update(status="claimed", claimed_by=me, claimed_at=t.isoformat(timespec="seconds"))
        box["dirty"] = True
        print(f"화면 검증 시작({why}) — {me}가 {len(todo)}줄을 잡음")
        for r in todo:
            print(_line(r))
    return 1


def show(tid=None):
    me = _short(tid) if tid else None
    with _locked() as box:
        rows = [r for r in box["rows"] if not me or (r.get("claimed_by") == me and r.get("status") == "claimed")]
        for r in rows:
            print(_line(r))
        if not rows:
            print("줄 없음")
    base = json.load(open(META)).get("base") if os.path.exists(META) else None
    print(f"비교 기준(지난 검증 그림): {base or '없음 — 이번이 처음'}")
    return 0


def mark(tid, n, result):
    with _locked() as box:
        for r in box["rows"]:
            if str(r["n"]) == str(n):
                r.update(status=result, verified_by=_short(tid), verified_at=_now().isoformat(timespec="seconds"))
                box["dirty"] = True
                print(_line(r))
                return 0
    print(f"✘ 줄 #{n} 없음")
    return 1


def base(tid, png):
    if not os.path.isdir(png):
        print(f"✘ 폴더 없음: {png}")
        return 1
    with open(META, "w") as f:
        json.dump({"base": os.path.abspath(png), "by": _short(tid), "at": _now().isoformat(timespec="seconds")}, f,
                  ensure_ascii=False)
    print(f"다음 비교 기준: {os.path.abspath(png)}")
    return 0


def first_done():
    """DV-5946: 장부 첫 줄(스냅샷 뺀 뒤 첫 UI 일)의 DV 티켓이 끝났나 한 번 본다(waits용). 0 끝남 · 1 아직"""
    rows = []
    if os.path.exists(LEDGER):
        with open(LEDGER) as f:
            rows = [json.loads(x) for x in f if x.strip()]
    if not rows:
        print("장부 빈 — 아직 UI 일 머지 없음")
        return 1
    r = min(rows, key=lambda x: x["n"])
    p = subprocess.run(["tf", "show", "moonlet." + r["ticket"]], cwd=HOME, capture_output=True, text=True, timeout=60)
    if p.returncode:
        print(f"✘ tf show {r['ticket']} 실패")
        return 1
    st = json.loads(p.stdout).get("status")
    print(f"첫 줄 {r['ticket']} PR #{r['pr']} → {st}")
    return 0 if st == "done" else 1


def first_kt_done():
    """DV-6932: 장부에서 client/의 .kt를 고친 첫 줄의 DV 티켓이 done인가(waits용). 0 끝남 · 1 아직·없음"""
    rows = []
    if os.path.exists(LEDGER):
        with open(LEDGER) as f:
            rows = [json.loads(x) for x in f if x.strip()]
    for r in sorted(rows, key=lambda x: x["n"]):
        p = subprocess.run(["gh", "pr", "view", str(r["pr"]), "-R", R, "--json", "files"],
                           capture_output=True, text=True, timeout=60)
        if p.returncode:
            print(f"✘ gh pr view #{r['pr']} 실패")
            return 1
        files = [x["path"] for x in json.loads(p.stdout).get("files", [])]
        if not any(f.startswith("client/") and f.endswith(".kt") for f in files):
            continue
        t = subprocess.run(["tf", "show", "moonlet." + r["ticket"]], cwd=HOME, capture_output=True, text=True,
                           timeout=60)
        if t.returncode:
            print(f"✘ tf show {r['ticket']} 실패")
            return 1
        st = json.loads(t.stdout).get("status")
        print(f"첫 Kotlin 줄 {r['ticket']} PR #{r['pr']} → {st}")
        return 0 if st == "done" else 1
    print("장부에 Kotlin을 고친 UI 일 아직 없음")
    return 1


def line_done(n, secs="0"):
    """DV-13627: 장부 줄 #n이 검증(mark)될 때까지 60초마다 본다(tf await·waits용, 결과에 그림이 꼭 필요한 일).
    0 검증됨(줄과 그림 폴더 출력) · 1 시간 끝·줄 없음"""
    import time
    end = time.time() + int(secs)
    while True:
        rows = []
        if os.path.exists(LEDGER):
            with open(LEDGER) as f:
                rows = [json.loads(x) for x in f if x.strip()]
        r = next((x for x in rows if str(x["n"]) == str(n)), None)
        if r is None:
            print(f"✘ 줄 #{n} 없음")
            return 1
        if not _open(r):
            print(_line(r))
            base = json.load(open(META)).get("base") if os.path.exists(META) else None
            print(f"검증 그림 폴더: {base or '없음'}")
            return 0
        if time.time() >= end:
            print(_line(r))
            return 1
        time.sleep(60)


def main(a):
    if a[:1] == ["line-done"] and len(a) in (2, 3):
        return line_done(*a[1:])
    if a[:1] == ["add"] and len(a) >= 6:
        return add(a[1], a[2], a[3], a[4], a[5], a[6:])
    if a[:1] == ["now"] and len(a) == 3:
        return now(a[1], a[2])
    if a == ["gate"]:
        return gate()
    if a == ["selftest"]:  # 임시 장부로 시험(운영 장부 안 건드림)
        return subprocess.call([sys.executable, f"{HOME}/bin/screens_selftest.py"])
    if a[:1] == ["list"] and len(a) in (1, 2):
        return show(*a[1:])
    if a[:1] == ["mark"] and len(a) == 4:
        return mark(*a[1:])
    if a[:1] == ["base"] and len(a) == 3:
        return base(*a[1:])
    if a == ["first-done"]:
        return first_done()
    if a == ["first-kt-done"]:
        return first_kt_done()
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
