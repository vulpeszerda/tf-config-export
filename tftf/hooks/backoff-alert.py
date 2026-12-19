#!/usr/bin/env python3
"""tftf 엔진 훅 — 한 모듈이 일시 실패(종료 코드 75)로 오래 쉬면 사람에게 한 번 알린다(tftf.DV-552, 승인 tftf.UP-146).

엔진이 사건 JSON 한 줄을 stdin으로 준다(tf docs/ENGINE.md 5-1절). 받는 사건:
- module.backoff(module·attempt·seconds·until·failure·run): attempt가 ALERT_ATTEMPT 이상이 되면 그 모듈에 대해 한 번 알린다.
  쉼은 1분부터 두 배씩, 최대 30분(tempfail_backoff_max)이라 attempt 8이면 첫 실패부터 대략 1.5~2시간이다.
  단 failure=busy(세션 자리 다 참)는 30초씩만 쉬므로 알리지 않는다(휴대폰 푸시와 같은 기준, tftf.DV-561).
- module.backoff_ended: 쉼 한 번이 끝났다는 뜻일 뿐(다음 시도가 또 실패할 수 있다)이라 알림 표시는 두고 기록만 한다.
  모듈이 정상으로 끝나면 엔진이 attempt를 처음부터 다시 세므로, 다음 module.backoff의 attempt가 줄어든 것을 보고 표시를 지운다.

알림은 이 Mac 화면 알림(osascript)이다. 상태·알림 기록은 .taskforce/hook-state/에 둔다.
"""
import json
import os
import subprocess
import sys

ALERT_ATTEMPT = 8
STATE_DIR = os.path.join(".taskforce", "hook-state")
STATE = os.path.join(STATE_DIR, "backoff-alert.json")
LOG = os.path.join(STATE_DIR, "backoff-alert.log")


def load():
    try:
        with open(STATE, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def save(state):
    tmp = STATE + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=1)
    os.replace(tmp, STATE)


def notify(title, msg):
    script = ['on run argv', 'display notification (item 1 of argv) with title (item 2 of argv) sound name "Glass"',
              'end run']
    args = ["osascript"] + [x for line in script for x in ("-e", line)] + [msg, title]
    subprocess.run(args, check=True, timeout=10)


def main():
    ev = json.loads(sys.stdin.readline())
    typ, mid = ev.get("type"), ev.get("module")
    if not mid:
        return
    os.makedirs(STATE_DIR, exist_ok=True)
    state = load()
    s = state.get(mid)
    if typ == "module.backoff":
        n = int(ev.get("attempt") or 0)
        if s is None or n <= s["attempt"]:  # 처음 보거나 attempt가 처음부터 다시 셈 — 새 쉼 묶음
            s = {"first_at": ev.get("at"), "first_attempt": n, "notified": False}
        s.update(attempt=n, failure=ev.get("failure"), last_at=ev.get("at"))
        # busy(세션 자리 다 참)는 30초씩만 쉬어 attempt 8이 4분쯤이라 "오래 쉼"이 아니다 — 알리지 않는다(tftf.DV-561).
        if n >= ALERT_ATTEMPT and not s["notified"] and ev.get("failure") != "busy":
            since = s["first_at"] + ("" if s["first_attempt"] == 1 else f"(훅이 처음 본 시각, attempt {s['first_attempt']})")
            msg = (f"{mid}가 일시 실패로 {n}번째 쉬는 중 · 실패 종류 {ev.get('failure') or '알 수 없음'} · "
                   f"처음 실패 {since}")
            notify(f"tftf: {mid} 모듈이 오래 쉬고 있어요", msg)
            s["notified"] = True
            with open(LOG, "a", encoding="utf-8") as f:
                f.write(json.dumps({"at": ev.get("at"), "module": mid, "msg": msg}, ensure_ascii=False) + "\n")
        state[mid] = s
        save(state)
    elif typ == "module.backoff_ended" and s is not None:
        s["ended_at"] = ev.get("at")
        state[mid] = s
        save(state)


if __name__ == "__main__":
    main()
