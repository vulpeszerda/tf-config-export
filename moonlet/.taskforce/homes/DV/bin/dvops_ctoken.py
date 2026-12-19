"""DV-7630(UP-379 가): moonlet tf 엔진이 자동 실행용 Claude 1년 토큰 파일을 쓰게 하는 일 — 엔진 쪽 운영.

엔진(launchd com.stella.taskforce-moonlet)은 bin/tf-engine-start.sh로 뜬다. 그 스크립트가 ~/.secrets/claude-code-oauth-token이
있으면 값을 CLAUDE_CODE_OAUTH_TOKEN으로 넣고, 시작 때 본 것을 state/claude-token.txt("<파일 쓴 시각|none> <넣었나 0|1> <시작 epoch>")에 남긴다.
토큰 값은 여기서 읽지도 찍지도 않는다 — 파일의 쓴 시각(mtime)·크기만 본다.

  claude-token status             — 시작 때 본 것 · 지금 파일 · 만료(쓴 날+1년)·알림 날(쓴 날+11개월)(읽기만). 늘 0
  claude-token gate               — 타이머 claude-token의 [gates](매시).
                                     · 파일이 엔진 시작 때와 달라졌으면(생김·바뀜·치움) `tf restart` 한 번 요청 → 0
                                       (같은 파일로 6시간 넘게 그대로면 1 — claude가 state/tf-reload.log·엔진 로그를 본다)
                                     · 쓴 날+11개월이 지났고 그 파일로 아직 안 보냈으면 /Leader에 "1년 토큰 다시 만들기" report → 0
                                     · 엔진이 시작 스크립트로 안 떴으면(state 없음) 1
  claude-token loaded             — waits용: 엔진이 지금 파일의 토큰을 넣고 떴나. 0 그렇다 · 1 아직
  claude-token engine-check <epoch> — waits용: 엔진이 그 시각 뒤 시작 스크립트로 떴나. 0 그렇다 · 1 아직
  claude-token reload <ID>        — plist를 바꾼 뒤 한 번: 따로 도는 launchd 일(com.stella.dv-tf-reload)을 띄운다.
                                     그 일은 엔진이 `tf restart`로 스스로 내려가기를 기다렸다가 plist를 다시 읽혀 띄우고(bootout→bootstrap),
                                     90초 안에 시작 스크립트가 state를 안 쓰면 state/taskforce-moonlet.plist.bak으로 되돌려 다시 띄운다.
                                     부른 실행은 이어서 `tf restart`를 요청해야 한다.
  claude-token helper <옛 pid>    — 위 launchd 일이 부르는 몸통(손으로 부르지 않는다). 기록은 state/tf-reload.log
"""
import calendar
import json
import os
import plistlib
import shutil
import subprocess
import sys
import time
from datetime import datetime

DV = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STATE_DIR = f"{DV}/state"
STATE = f"{STATE_DIR}/claude-token.txt"
ALERTS = f"{STATE_DIR}/claude-token-alerts.json"
RELOAD_LOG = f"{STATE_DIR}/tf-reload.log"
BACKUP = f"{STATE_DIR}/taskforce-moonlet.plist.bak"
HELPER_PLIST = f"{STATE_DIR}/com.stella.dv-tf-reload.plist"
TOKEN = os.path.expanduser("~/.secrets/claude-code-oauth-token")
LABEL = "com.stella.taskforce-moonlet"
PLIST = os.path.expanduser(f"~/Library/LaunchAgents/{LABEL}.plist")
HELPER = "com.stella.dv-tf-reload"
EVENTS = os.path.join(os.path.dirname(os.path.dirname(DV)), "events.jsonl")  # 층 관찰 기록(.taskforce/events.jsonl)
LIFE = 31536000  # setup-token 수명 1년(CLI cBe, DV-6918)
STUCK = 6 * 3600


def _day(ts):
    return datetime.fromtimestamp(ts).strftime("%Y-%m-%d")


def _plus_months(ts, n):
    d = datetime.fromtimestamp(ts)
    m = d.month - 1 + n
    y, m = d.year + m // 12, m % 12 + 1
    return d.replace(year=y, month=m, day=min(d.day, calendar.monthrange(y, m)[1])).timestamp()


def current():
    """지금 파일: (쓴 시각 문자열 | 'none', 크기>0). 내용은 안 읽는다."""
    try:
        st = os.stat(TOKEN)
    except FileNotFoundError:
        return "none", False
    except OSError:
        return "unreadable", False
    return str(int(st.st_mtime)), st.st_size > 0


def state():
    try:
        seen, loaded, started = open(STATE).read().split()[:3]
        return {"seen": seen, "loaded": loaded == "1", "started": int(started)}
    except (OSError, ValueError):
        return None


def _alerts():
    try:
        return json.load(open(ALERTS))
    except (OSError, ValueError):
        return {}


def _save_alerts(a):
    os.makedirs(STATE_DIR, exist_ok=True)
    with open(ALERTS + ".tmp", "w") as f:
        json.dump(a, f, ensure_ascii=False, indent=1)
    os.replace(ALERTS + ".tmp", ALERTS)


def _tf(*args):
    p = subprocess.run(["tf", *args], cwd=DV, capture_output=True, text=True, timeout=60)
    return p.returncode, (p.stdout + p.stderr).strip()[-400:]


def status():
    st, (cur, has) = state(), current()
    print("엔진 시작 때:", "state 없음(시작 스크립트로 안 뜸)" if st is None else
          f"파일 쓴 시각 {st['seen']} · 넣음 {int(st['loaded'])} · 시작 {datetime.fromtimestamp(st['started']):%Y-%m-%d %H:%M:%S}")
    print("지금 파일:", cur if cur in ("none", "unreadable") else
          f"쓴 시각 {cur}({datetime.fromtimestamp(int(cur)):%Y-%m-%d %H:%M}) · 비었나 {not has}")
    if cur.isdigit():
        print(f"알림 날 {_day(_plus_months(int(cur), 11))} · 만료 {_day(int(cur) + LIFE)}")
    print("기록:", json.dumps(_alerts(), ensure_ascii=False))
    return 0


def gate():
    st, (cur, has) = state(), current()
    a = _alerts()
    if st is None and _pid(HELPER):
        # DV-7638: reload 일이 아직 옛 엔진이 tf restart로 내려가기를 기다림(최대 12시간) — 실패·시간 초과면 일이 끝나 여기서 걸리지 않는다
        print(f"[1년 토큰] 다시 읽기 일({HELPER})이 엔진 재시작을 기다리는 중 — state/tf-reload.log")
        return 0
    if st is None:
        print("[1년 토큰] 엔진이 시작 스크립트(bin/tf-engine-start.sh)로 안 떴다 — state/claude-token.txt 없음. "
              "plist·state/tf-reload.log를 본다(DV-7630)")
        return 1
    if st["seen"] != cur:
        if a.get("restart_for") == cur:
            waited = time.time() - a.get("restart_at", 0)
            if waited > STUCK:
                print(f"[1년 토큰] 파일이 바뀌어(시작 때 {st['seen']} → 지금 {cur}) {int(waited // 3600)}시간 전에 엔진 재시작을 "
                      "요청했는데 엔진이 아직 옛 파일로 돈다 — 엔진 로그·restart 상태를 본다")
                return 1
            print(f"[1년 토큰] 재시작 요청함({_day(a['restart_at'])}), 도는 실행이 끝나기를 기다림")
        else:
            why = {"none": "토큰 파일을 치움", "unreadable": "토큰 파일을 못 읽음"}.get(cur, "토큰 파일이 생김·바뀜")
            # `tf restart`만으로는 같은 프로세스가 execv해 시작 스크립트를 다시 안 거친다(토큰이 안 바뀜, DV-7999) —
            # 다시 읽기 일을 먼저 띄워, 재시작에 들어가는 순간 launchd가 시작 스크립트로 새로 띄우게 한다.
            if reload("claude-token gate"):
                return 1
            code, out = _tf("restart",f"1년 토큰: {why} — 엔진에 다시 넣기(DV-7630, UP-379 가)")
            print(f"[1년 토큰] {why}(시작 때 {st['seen']} → 지금 {cur}) → tf restart: {out}")
            if code:
                return 1
            a.update(restart_for=cur, restart_at=time.time())
            _save_alerts(a)
    if cur.isdigit() and has:
        due = _plus_months(int(cur), 11)
        if time.time() >= due and a.get("renew_sent_for") != cur:
            end = _day(int(cur) + LIFE)
            body = (f"자동 실행용 Claude 1년 토큰이 {end}에 끝난다. 집주인이 새로 만들어야 한다.\n\n"
                    "## 배경\n"
                    "- 브리핑·그리핀·moonlet tf 모듈은 `claude setup-token`으로 만든 1년 토큰 파일(`~/.secrets/claude-code-oauth-token`)로 돈다(UP-379 가).\n"
                    f"- 이 토큰은 저절로 늘어나지 않는다. 파일을 쓴 날({_day(int(cur))})부터 1년이 지나면 자동 실행이 모두 401 오류로 멈춘다.\n"
                    "- 'AI 사용량' 화면은 30일 전부터 노란색이지만, 화면을 안 열면 모른다. 그래서 11개월째에 이 티켓을 보낸다.\n\n"
                    "## 할 일(Leader)\n"
                    "- 집주인에게 'AI 사용량' 화면에서 토큰을 새로 만들도록 알린다.\n"
                    "- 새 파일이 써지면 moonlet tf 엔진은 DV 타이머(claude-token)가 알아채 한 번 다시 켠다. 브리핑·그리핀은 재시작이 필요 없다.\n\n"
                    "## 확인\n"
                    f"- 파일 쓴 시각 {cur} · 만료 {end} · 보낸 곳 DV 타이머 claude-token(bin/dvops_ctoken.py, DV-7630)")
            code, out = _tf("send", "/Leader", "report", "--title", f"자동 실행용 Claude 1년 토큰을 다시 만들어야 한다({end} 만료)",
                            "--body", body, "--data", json.dumps({"summary": f"1년 토큰 {end} 만료 — 다시 만들기"}, ensure_ascii=False))
            print(f"[1년 토큰] 만료 알림 → /Leader: {out}")
            if code:
                return 1
            a.update(renew_sent_for=cur, renew_sent_at=time.time())
            _save_alerts(a)
    if st["seen"] == cur:
        print(f"[1년 토큰] 그대로(파일 {cur}, 엔진에 넣음 {int(st['loaded'])})")
    return 0


def loaded():
    st, (cur, _) = state(), current()
    ok = bool(st and st["loaded"] and st["seen"] == cur)
    print("엔진이 지금 토큰 파일로 떴다" if ok else f"아직(시작 때 {st and st['seen']} 넣음 {st and st['loaded']} · 지금 {cur})")
    return 0 if ok else 1


def engine_check(since):
    st = state()
    ok = bool(st and st["started"] >= since)
    print(f"시작 스크립트로 뜬 시각 {datetime.fromtimestamp(st['started']):%Y-%m-%d %H:%M:%S}" if st else "state 없음",
          "— 기준 뒤" if ok else "— 아직")
    return 0 if ok else 1


def _lc(*args, timeout=60):
    p = subprocess.run(["launchctl", *args], capture_output=True, text=True, timeout=timeout)
    return p.returncode, (p.stdout + p.stderr).strip()


def _pid(label=LABEL):
    code, out = _lc("print", f"gui/{os.getuid()}/{label}")
    if code:
        return None
    for line in out.splitlines():
        s = line.strip()
        if s.startswith("pid = "):
            return int(s.split("=")[1])
    return 0  # 올라 있지만 프로세스 없음


def reload(tid):
    if not os.path.exists(BACKUP):
        print("되돌릴 사본(state/taskforce-moonlet.plist.bak)이 없다 — 띄우지 않음")
        return 1
    try:
        args = plistlib.load(open(PLIST, "rb"))["ProgramArguments"]
    except (OSError, KeyError, plistlib.InvalidFileException) as e:
        print(f"plist를 못 읽음: {e}")
        return 1
    if args[:2] != ["/bin/sh", f"{DV}/bin/tf-engine-start.sh"]:
        print(f"plist가 아직 시작 스크립트를 안 부른다: {args}")
        return 1
    old = _pid()
    if not old:
        print(f"엔진 pid를 못 찾음({old})")
        return 1
    _lc("bootout", f"gui/{os.getuid()}/{HELPER}")  # 앞선 한 번짜리 일이 남았으면 치움(없으면 실패, 무시)
    helper = {"Label": HELPER, "RunAtLoad": True,
              "ProgramArguments": [sys.executable, os.path.abspath(__file__), "helper", str(old)],
              "EnvironmentVariables": {"HOME": os.path.expanduser("~"), "PATH": "/usr/bin:/bin:/usr/sbin:/sbin"},
              "StandardOutPath": RELOAD_LOG, "StandardErrorPath": RELOAD_LOG}
    with open(HELPER_PLIST, "wb") as f:
        plistlib.dump(helper, f)
    with open(RELOAD_LOG, "a") as f:
        f.write(f"\n== {datetime.now():%Y-%m-%d %H:%M:%S} {tid}: 다시 읽기 일 띄움(옛 엔진 pid {old})\n")
    code, out = _lc("bootstrap", f"gui/{os.getuid()}", HELPER_PLIST)
    time.sleep(2)
    print(f"launchd 일 {HELPER} bootstrap → {code} {out} · 상태 pid {_pid(HELPER)} · 옛 엔진 pid {old}")
    return 0 if code == 0 else 1


def _log(msg):
    print(f"{datetime.now():%Y-%m-%d %H:%M:%S} {msg}", flush=True)


def _start_engine(t0):
    """bootout → bootstrap → 90초 안에 시작 스크립트가 state를 썼고 pid가 있나."""
    dom, svc = f"gui/{os.getuid()}", f"gui/{os.getuid()}/{LABEL}"
    _log(f"bootout → {_lc('bootout', svc)}")
    for _ in range(30):
        if _pid() is None:
            break
        time.sleep(1)
    _log(f"bootstrap → {_lc('bootstrap', dom, PLIST)}")
    for _ in range(90):
        st, p = state(), _pid()
        if st and st["started"] >= t0 and p:
            return True, f"pid {p} · state {st}"
        time.sleep(1)
    return False, f"pid {_pid()} · state {state()}"


def _engine_cycled(pos):
    """events.jsonl에서 pos 뒤에 엔진이 내려가거나 다시 뜬 기록이 있나 → (있나, 새 pos).
    `tf restart`는 같은 pid로 execv하므로(taskforce cli.py run) pid로는 못 본다(DV-7999) — 그 직전에 남기는 engine.restarting을 본다."""
    try:
        st = os.stat(EVENTS)
        if st.st_size < pos[1] or st.st_ino != pos[0]:
            pos = (st.st_ino, 0)  # 보존 정리로 파일이 바뀌었으면 처음부터
        with open(EVENTS, "rb") as f:
            f.seek(pos[1])
            chunk = f.read()
    except OSError:
        return False, pos
    end = chunk.rfind(b"\n") + 1  # 다 쓴 줄까지만
    for line in chunk[:end].splitlines():
        if b'"type": "engine.restarting"' in line or b'"type": "engine.stopped"' in line:
            return True, (pos[0], pos[1] + end)
    return False, (pos[0], pos[1] + end)


def helper(old):
    _log(f"옛 엔진 pid {old}이 tf restart로 내려가기를 기다림(events.jsonl의 engine.restarting·stopped 또는 pid 사라짐)")
    try:
        st = os.stat(EVENTS)
        pos = (st.st_ino, st.st_size)
    except OSError:
        pos = (0, 0)
    end = time.time() + 12 * 3600
    while time.time() < end:
        seen, pos = _engine_cycled(pos)
        if seen:
            _log("엔진이 재시작에 들어감(engine.restarting·stopped) — 바로 plist를 다시 읽힘")
            break
        try:
            os.kill(old, 0)  # 옛 프로세스가 아직 있나(launchctl 조회가 잠깐 실패해도 엔진을 잘못 끄지 않게)
        except ProcessLookupError:
            break
        except PermissionError:
            pass
        time.sleep(0.2)  # restarting → execv → 새 엔진 디스패치까지 1초 안쪽이라 짧게 본다
    else:
        _log("12시간 안에 엔진이 안 내려감 — plist는 바뀐 채, 엔진은 옛 정의로 그대로 둠(다음 재시작 때도 옛 정의). 끝")
        return 1
    t0 = int(time.time()) - 2
    ok, info = _start_engine(t0)
    if ok:
        _log(f"됨: 엔진이 시작 스크립트로 떴다 — {info}")
        return 0
    _log(f"실패: {info} — plist를 사본으로 되돌려 다시 띄움")
    shutil.copyfile(BACKUP, PLIST)
    dom, svc = f"gui/{os.getuid()}", f"gui/{os.getuid()}/{LABEL}"
    _log(f"bootout → {_lc('bootout', svc)}")
    time.sleep(3)
    _log(f"bootstrap(되돌림) → {_lc('bootstrap', dom, PLIST)}")
    time.sleep(10)
    _log(f"되돌린 뒤 pid {_pid()}")
    return 1


def main(a):
    if a == ["status"]:
        return status()
    if a == ["gate"]:
        return gate()
    if a == ["loaded"]:
        return loaded()
    if a[:1] == ["engine-check"] and len(a) == 2 and a[1].isdigit():
        return engine_check(int(a[1]))
    if a[:1] == ["reload"] and len(a) == 2:
        return reload(a[1])
    if a[:1] == ["helper"] and len(a) == 2 and a[1].isdigit():
        return helper(int(a[1]))
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
