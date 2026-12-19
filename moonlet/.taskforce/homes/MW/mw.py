"""MW(Moonlet Watcher) — 5분마다 Moonlet 레포의 열린 issue를 보고, 처리할 것을 DV에 넘긴다(사람 지시 LEADER-1, 설계 AR-1, 승인 UP-1).

tftf EW(ew.py)를 거의 그대로 옮겼다. 판정 관문(tftf·accepted)과 선행 issue(depends-on)는 뺐다(AR-1 1절).
claude를 쓰지 않는 스크립트다. 판단이 없는 일만 한다:
- in-progress 라벨이 붙은 열린 issue가 MAX_IN_PROGRESS개 이상이면 새로 넘기지 않는다(지금 1 — DV 동시 실행 1과 맞춤).
- 자리가 남으면 in-progress·in-review·needs-human·on-hold 라벨이 없고 작성자가 AUTHORS 안인 issue를
  오래된 순으로 남은 자리만큼 골라 in-progress를 달고 /DV에 moonlet-fix를 보낸다.
- in-progress가 1시간 넘게 붙어 있는데 그 issue로 보낸 moonlet-fix 티켓이 끝났으면(또는 기록이 없으면)
  DV가 처리 중 멈춘 것이다 — 라벨을 떼고 /Leader에 report 한다.
  같은 issue에서 두 번째로 멈추면 다시 넘기지 않고 needs-human을 단다.
- gh가 일시적으로 실패하면(네트워크·timeout·rate limit·HTTP 5xx) 티켓을 drop하지 않고 종료 코드 75로 끝낸다.
  엔진이 티켓을 todo로 돌리고 실패로 세지 않은 채 MW를 잠시 쉬게 한다. 영구 실패는 drop + 종료 코드 1.
"""
import datetime
import json
import os
import re
import shutil
import subprocess
import sys

from taskforce.client import APIError, Client

REPO = "vulpeszerda/moonlet"
TIMER = "watch"
MAX_IN_PROGRESS = 1  # 동시에 처리하는 issue 상한. 올리려면 이 값만 바꾸고 tf install --upgrade — DV [run] concurrency와 맞춘다
AUTHORS = {"vulpeszerda"}  # 이 계정이 올린 issue만 넘긴다(AR-1 — 남이 올린 issue 본문이 DV의 지시가 되지 않게)
STALE = 3600  # in-progress가 이보다 오래 붙어 있고 열린 moonlet-fix 티켓이 없으면 멈춘 것으로 본다(초)
STATE = "state.json"  # issue 번호 → 보낸 moonlet-fix 티켓 ID (실행끼리 기억이 이어지지 않으므로 홈에 남긴다)
UNSTUCK = "unstuck"  # state 안의 키: issue 번호 → 멈춰서 라벨을 뗀 횟수
GIVE_UP = 2  # 같은 issue에서 이 횟수째 멈추면 다시 넘기지 않고 needs-human을 단다
TERMINAL = ("done", "dropped", "cancelled")
TEMPFAIL = 75  # EX_TEMPFAIL — 일시적인 환경 실패. 엔진이 실패로 세지 않고 쉬었다 다시 깨운다
TRANSIENT = re.compile(  # gh stderr에서 일시적 실패로 보는 표현(대소문자 무시)
    r"rate limit|abuse detection|timed? ?out|timeout|connection (?:reset|refused)|error connecting|could not resolve|"
    r"no such host|network is unreachable|dial tcp|tls handshake|unexpected eof|"
    r"http 5\d\d|\b50[0-4]\b|bad gateway|service unavailable|server error|try again", re.IGNORECASE)
RATE = re.compile(r"rate limit|abuse detection", re.IGNORECASE)
LABELS = {
    "in-progress": ("fbca04", "moonlet tf(DV)가 처리 중"),
    "in-review": ("0e8a16", "PR을 열었음 — 사람의 리뷰·머지를 기다림"),
    "needs-human": ("d93f0b", "moonlet tf가 멈춤 — 사람 판단 필요"),
    "on-hold": ("c5def5", "moonlet tf가 집지 않음(사람이 닮)"),
}
SKIP = {"in-progress", "in-review", "needs-human", "on-hold"}  # 이 라벨이 있으면 넘기지 않는다


def eligible(i):
    """넘길 수 있는 issue인가(AR-1): SKIP 라벨이 없고 작성자가 AUTHORS 안."""
    names = {x["name"] for x in i["labels"]}
    return not names & SKIP and (i.get("author") or {}).get("login") in AUTHORS


class Transient(RuntimeError):
    """다시 하면 될 수 있는 gh 실패(네트워크·timeout·rate limit·5xx). retry_after = 풀리는 데 남은 초(알 때만)."""

    def __init__(self, msg, retry_after=None):
        super().__init__(msg)
        self.retry_after = retry_after


def gh_exe():
    return shutil.which("gh") or next((p for p in ("/opt/homebrew/bin/gh", "/usr/local/bin/gh") if os.path.exists(p)), "gh")


def rate_reset(now=None):
    """다 쓴 GitHub API 한도가 풀리기까지 남은 초. 모르면 None. rate_limit 조회는 한도를 쓰지 않는다."""
    try:
        r = subprocess.run([gh_exe(), "api", "rate_limit"], capture_output=True, text=True, timeout=30)
        res = json.loads(r.stdout)["resources"] if r.returncode == 0 else {}
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError):
        return None
    resets = [v["reset"] for v in res.values() if isinstance(v, dict) and v.get("remaining") == 0 and v.get("reset")]
    if not resets:
        return None
    left = max(resets) - (now if now is not None else datetime.datetime.now(datetime.timezone.utc).timestamp())
    return int(left) + 5 if left > 0 else None  # 풀린 직후 겹치지 않게 조금 더 쉰다


def gh(*args):
    what = f"gh {args[0]} {args[1] if len(args) > 1 else ''}"
    try:
        r = subprocess.run([gh_exe(), *args], capture_output=True, text=True, timeout=120)
    except subprocess.TimeoutExpired:
        raise Transient(f"{what} 시간 초과(120초)")
    if r.returncode != 0:
        err = r.stderr.strip()[:300]
        if TRANSIENT.search(err):
            raise Transient(f"{what} 일시적 실패: {err}", rate_reset() if RATE.search(err) else None)
        raise RuntimeError(f"{what} 실패: {err}")
    return r.stdout


def ensure_labels():
    have = {x["name"] for x in json.loads(gh("label", "list", "-R", REPO, "--limit", "200", "--json", "name"))}
    for name, (color, desc) in LABELS.items():
        if name not in have:
            gh("label", "create", name, "-R", REPO, "--color", color, "--description", desc)


def load_state():
    try:
        with open(STATE, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def save_state(s):
    with open(STATE + ".tmp", "w", encoding="utf-8") as f:
        json.dump(s, f, ensure_ascii=False)
    os.replace(STATE + ".tmp", STATE)


def labeled_at(n):
    """issue n에 in-progress 라벨이 마지막으로 붙은 시각(UTC datetime). 이벤트가 없으면 None."""
    out = gh("api", "--paginate", f"repos/{REPO}/issues/{n}/events",
             "--jq", '.[] | select(.event == "labeled" and .label.name == "in-progress") | .created_at')
    times = [ln.strip() for ln in out.splitlines() if ln.strip()]
    if not times:
        return None
    return datetime.datetime.fromisoformat(max(times).replace("Z", "+00:00"))


def fix_open(c, tid):
    """보낸 moonlet-fix 티켓이 아직 안 끝났으면 True. 기록이 없으면 열린 티켓이 없는 것으로 본다."""
    if not tid:
        return False
    try:
        return c.call("get", id=tid)["status"] not in TERMINAL
    except APIError:
        return False  # 티켓을 못 찾으면 열린 티켓이 없는 것


def unstick(c, n, state):
    """in-progress가 STALE을 넘었고 열린 moonlet-fix가 없으면 라벨을 떼고 /Leader에 알린다. 뗐으면 결과 한 줄.
    같은 issue에서 GIVE_UP번째로 멈추면 다시 넘기지 않고 needs-human을 단다(1시간마다 DV 재실행 방지)."""
    at = labeled_at(n)
    if at is None:
        return None
    age = (datetime.datetime.now(datetime.timezone.utc) - at).total_seconds()
    tid = state.get(str(n))
    if age <= STALE or fix_open(c, tid):
        return None
    counts = state.setdefault(UNSTUCK, {})
    k = counts.get(str(n), 0) + 1
    mins = int(age // 60)
    head = (f"Moonlet issue #{n}의 in-progress 라벨이 {mins // 60}시간 {mins % 60}분 동안 붙어 있었는데 "
            f"DV에 열린 moonlet-fix 티켓이 없어(보낸 티켓: {tid or '기록 없음'}) DV가 처리 중 멈춘 것으로 보여요. "
            f"이 issue에서 {k}번째예요. ")
    if k >= GIVE_UP:
        gh("issue", "edit", str(n), "-R", REPO, "--add-label", "needs-human", "--remove-label", "in-progress")
        gh("issue", "comment", str(n), "-R", REPO, "-b",
           f"moonlet tf(DV)가 이 issue를 처리하다 {k}번 멈췄어요(마지막 moonlet-fix 티켓: {tid or '기록 없음'}). "
           f"더 넘기지 않고 `needs-human`을 달아요. 사람이 확인한 뒤 `needs-human`을 떼면 다시 처리를 시도해요.")
        counts.pop(str(n), None)  # 사람이 needs-human을 떼면 처음부터 다시 센다
        summary = head + ("더 넘기지 않고 issue에 needs-human 라벨을 달고 코멘트를 남겼어요. "
                          "사람 판단이 필요해요 — needs-human을 떼면 다시 넘깁니다.")
        line = f"#{n} {k}번째 멈춤 — needs-human 달음"
    else:
        gh("issue", "edit", str(n), "-R", REPO, "--remove-label", "in-progress")
        counts[str(n)] = k
        summary = head + (f"라벨을 뗐고, 다음 감시(5분 뒤)에 다시 DV에 넘깁니다. "
                          f"{GIVE_UP}번째로 멈추면 needs-human을 달고 더 넘기지 않아요.")
        line = f"#{n} 라벨이 {mins}분 멈춰 있어 뗌({k}번째)"
    state.pop(str(n), None)
    save_state(state)
    rid = c.call("send", to="/Leader", kind="report", body={"summary": summary})
    return f"{line}, /Leader에 알림({rid})"


def prune_closed(open_nums):
    """닫힌 issue의 멈춤 횟수는 지운다 — state가 끝없이 커지지 않게."""
    state = load_state()
    counts = state.get(UNSTUCK, {})
    gone = [n for n in counts if n not in open_nums]
    if gone:
        for n in gone:
            counts.pop(n)
        save_state(state)


def send_fix(c, i):
    """issue i에 in-progress를 달고 /DV에 moonlet-fix를 보낸다. 결과 한 줄."""
    gh("issue", "edit", str(i["number"]), "-R", REPO, "--add-label", "in-progress")
    try:
        tid = c.call("send", to="/DV", kind="moonlet-fix",
                     body={"issue": i["number"], "title": i["title"], "url": i["url"]})
    except Exception:
        gh("issue", "edit", str(i["number"]), "-R", REPO, "--remove-label", "in-progress")  # 못 넘겼으면 되돌린다
        raise
    state = load_state()
    state[str(i["number"])] = tid
    save_state(state)
    return f"#{i['number']}을 /DV에 넘김({tid})"


def watch(c):
    """한 번 확인하고 결과 한 줄을 돌려준다."""
    ensure_labels()
    issues = json.loads(gh("issue", "list", "-R", REPO, "--state", "open", "--limit", "200",
                           "--json", "number,title,url,labels,createdAt,author"))
    open_nums = {i["number"] for i in issues}
    prune_closed({str(n) for n in open_nums})
    busy = [i["number"] for i in issues if any(x["name"] == "in-progress" for x in i["labels"])]
    if busy:
        state = load_state()
        freed = [r for r in (unstick(c, n, state) for n in busy) if r]
        if freed:  # 뗀 issue는 다음 감시에 고른다 — 이번 실행은 알리기까지만
            return "; ".join(freed)
    slots = MAX_IN_PROGRESS - len(busy)
    if slots <= 0:
        return f"처리 중인 issue가 상한({MAX_IN_PROGRESS})만큼 있어 넘김({', '.join(f'#{n}' for n in busy)})"
    todo = sorted((i for i in issues if eligible(i)), key=lambda i: (i["createdAt"], i["number"]))
    return "; ".join(send_fix(c, i) for i in todo[:slots]) or "처리할 issue 없음"


def main():
    c = Client()
    did, failed, wait = None, False, None
    while True:
        t = c.call("next")
        if not t:
            break
        c.call("take", id=t["id"])
        if t["kind"] != TIMER:
            c.call("drop", id=t["id"], reason="MW는 판단하지 않는 스크립트 모듈이에요 — 개선 제안·요청은 /Leader로 보내 주세요")
            continue
        if did is not None:  # 밀린 발화는 한 번만 처리하고 나머지는 같은 결과로 닫는다
            c.call("done", id=t["id"], result=f"같은 실행에서 이미 확인함: {did}")
            continue
        try:
            did = watch(c)
            c.call("done", id=t["id"], result=did)
        except Transient as ex:  # 티켓은 잡은 채로 둔다 — 엔진이 todo로 돌리고 쉬었다 다시 깨운다
            did, wait = f"일시적 실패(쉬었다 다시): {ex}", ex
            break
        except (RuntimeError, APIError, ValueError, subprocess.SubprocessError) as ex:
            did, failed = f"실패: {ex}", True
            c.call("drop", id=t["id"], reason=did)
    if wait is not None:
        out = {"note": did, "failure": "network", "error": str(wait)}
        if wait.retry_after:
            out["retry_after"] = wait.retry_after
        print(json.dumps(out, ensure_ascii=False))
        return TEMPFAIL
    print(json.dumps({"note": did or "할 일 없음"}, ensure_ascii=False))
    return 1 if failed else 0  # 실패는 종료 코드로 알린다 — 연속 2회면 엔진이 멈추고 Leader에 incident


if __name__ == "__main__":
    sys.exit(main())
