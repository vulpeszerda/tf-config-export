"""EW(Engine Watcher) — 5분마다 감시 레포(REPOS)의 열린 issue를 보고, 처리할 것을 DV에 넘긴다(T-0101, T-000039).

감시 레포는 tf 엔진 레포와 agentport(사람 지시 LEADER-1213)다. 라벨·고르기·판정 묻기·멈춤 풀기는 레포마다 따로 하고,
state.json 키는 tf 레포면 issue 번호 그대로(옛 기록과 같다), 다른 레포면 `agentport#N`처럼 레포 이름을 붙인다.
claude를 쓰지 않는 스크립트다. 판단이 없는 일만 한다:
- in-progress 라벨이 붙은 열린 issue가 두 레포를 합쳐 MAX_IN_PROGRESS개 이상이면 새로 넘기지 않는다(DV-6 — 동시에 2개까지).
- 자리가 남으면 in-progress·needs-human·on-hold 라벨이 없고 열린 선행 issue(본문의 `depends-on: #N`·`선행: #N` 줄)가 없는
  issue 가운데 Leader가 진행 판정한 것(accepted)만(LEADER-33·LEADER-1202) 오래된 순으로 남은 자리만큼 골라 in-progress를 달고 /DV에 engine-fix를 보낸다.
  작성 계정이 모두 같아(vulpeszerda) 라벨 없는 issue를 사람 issue로 단정할 수 없다 — 사람 issue도 Leader가 accepted로 통과시킨다.
- 판정 전인 issue 가운데 `tftf` 라벨이 없는 것(`instance:<이름>` 또는 라벨 없음 = 출처 모름)은 처음 볼 때
  /Leader에 판정 decision을 한 번 보낸다(DV-416·DV-419). `tftf` issue는 DV가 올릴 때 이미 판정을 묻는다.
- in-progress가 1시간 넘게 붙어 있는데 그 issue로 보낸 engine-fix 티켓이 끝났으면(또는 기록이 없으면)
  DV가 처리 중 멈춘 것이다 — 라벨을 떼고 /Leader에 report 한다(사람 보완 요구, T-000041).
  같은 issue에서 두 번째로 멈추면 다시 넘기지 않고 needs-human을 단다(T-000046).
- gh가 일시적으로 실패하면(네트워크·timeout·rate limit·HTTP 5xx) 티켓을 drop하지 않고 종료 코드 75로 끝낸다(DV-11).
  엔진이 티켓을 todo로 돌리고 실패로 세지 않은 채 EW를 잠시 쉬게 한다(엔진 issue #48). 영구 실패는 지금처럼 drop + 1.
"""
import datetime
import json
import os
import re
import shutil
import subprocess
import sys

from taskforce.client import APIError, Client

REPOS = ("vulpeszerda/taskforce-engine", "vulpeszerda/agentport")  # 첫째가 tf 레포(engine-fix data.repo 기본값)
TIMER = "watch"
MAX_IN_PROGRESS = 2  # 두 레포를 합친 동시 처리 상한(DV-6). 올리려면 이 값만 바꾸고 tf install --upgrade — DV [run] concurrency와 맞춘다
DEPENDS = re.compile(r"^\s*(?:depends-on|선행)\s*:(.*)$", re.IGNORECASE | re.MULTILINE)  # 의존 표시 줄
STALE = 3600  # in-progress가 이보다 오래 붙어 있고 열린 engine-fix 티켓이 없으면 멈춘 것으로 본다(초)
STATE = "state.json"  # issue 번호 → 보낸 engine-fix 티켓 ID (실행끼리 기억이 이어지지 않으므로 홈에 남긴다)
UNSTUCK = "unstuck"  # state 안의 키: issue 번호 → 멈춰서 라벨을 뗀 횟수
ASKED = "asked"  # state 안의 키: issue 번호 → 판정을 물은 decision 티켓 ID(한 번만 묻는다)
INSTANCE = "instance:"  # 인스턴스가 자기 이름으로 다는 라벨의 접두어(DV-416, tf #430)
GIVE_UP = 2  # 같은 issue에서 이 횟수째 멈추면 다시 넘기지 않고 needs-human을 단다
TERMINAL = ("done", "dropped", "cancelled")
TEMPFAIL = 75  # EX_TEMPFAIL — 일시적인 환경 실패. 엔진이 실패로 세지 않고 쉬었다 다시 깨운다(엔진 issue #48)
TRANSIENT = re.compile(  # gh stderr에서 일시적 실패로 보는 표현(대소문자 무시)
    r"rate limit|abuse detection|timed? ?out|timeout|connection (?:reset|refused)|error connecting|could not resolve|"
    r"no such host|network is unreachable|dial tcp|tls handshake|unexpected eof|"
    r"http 5\d\d|\b50[0-4]\b|bad gateway|service unavailable|server error|try again", re.IGNORECASE)
RATE = re.compile(r"rate limit|abuse detection", re.IGNORECASE)
LABELS = {
    "in-progress": ("fbca04", "플랫폼(DV)이 처리 중"),
    "needs-human": ("d93f0b", "플랫폼이 멈춤 — 사람 판단 필요"),
    "tftf": ("1d76db", "tftf 인스턴스의 모듈이 올린 issue"),
    "accepted": ("0e8a16", "tftf Leader 판정: 진행"),
    "on-hold": ("c5def5", "tftf Leader 판정: 보류(다시 볼 조건은 코멘트)"),
}
SKIP = {"in-progress", "needs-human", "on-hold"}  # 이 라벨이 있으면 넘기지 않는다


def tag(repo, n):
    """사람이 읽는 issue 이름: tf 레포는 `#N`, 다른 레포는 `agentport#N`."""
    return f"#{n}" if repo == REPOS[0] else f"{repo.split('/')[1]}#{n}"


def key(repo, n):
    """state.json 키: tf 레포는 번호 그대로(옛 기록과 같다), 다른 레포는 `agentport#N`."""
    return tag(repo, n).lstrip("#")


def eligible(names):
    """넘길 수 있는 issue인가(LEADER-33·LEADER-1202, 층 규칙 3절): Leader가 진행 판정한 것(accepted)만."""
    return not names & SKIP and "accepted" in names


def awaiting_verdict(names):
    """Leader 판정을 기다리는 issue인가 — `tftf` 라벨이 없는 것(`instance:*` 또는 라벨 없음).
    tftf issue는 DV가 올릴 때 이미 판정을 묻는다. 이미 넘어간(in-progress) issue는 건드리지 않는다."""
    return "tftf" not in names and not names & {"accepted", "on-hold", "needs-human", "in-progress"}


def ask_verdict(c, i):
    """판정 전 issue를 /Leader에 decision으로 한 번 묻는다. 결과 한 줄."""
    repo, url = i["repo"], i["url"]
    t = tag(repo, i["number"])
    what = f"tf issue {t}" if repo == REPOS[0] else f"{repo} issue {t}"
    who = sorted(x["name"] for x in i["labels"] if x["name"].startswith(INSTANCE))
    origin = ("다른 tf 인스턴스(" + ", ".join(f"`{w}`" for w in who) + ")가 올렸다" if who else
              "라벨 없음(출처 모름) — 사람과 모든 인스턴스가 같은 계정을 써서 누가 올렸는지 알 수 없다. "
              "사람이 올린 issue면 판정 없이 진행(`accepted`)으로 처리한다")
    body = (f"{what}이 tftf Leader 판정을 기다린다. 출처: {origin}.\n"
            f"EW는 판정(`accepted`) 전에는 이 issue를 /DV에 넘기지 않는다(층 규칙 3절, DV-419).\n\n"
            f"## 할 일\n- issue를 읽고 진행/보류/거절을 판정한다.\n"
            f"- 진행·보류는 /DV에 `ops`(action=`issue_verdict`, target=`{t}`, verdict=`accepted`|`on-hold`)로 라벨을 달게 한다.\n"
            f"- 거절은 /DV에 이유와 함께 닫게 한다.\n\n## 확인\n- issue: {url}\n- 제목: {i['title']}")
    title = f"{what} 판정 요청(진행/보류/거절) — {', '.join(who) if who else '라벨 없음(출처 모름)'}"
    tid = c.call("send", to="/Leader", kind="decision", title=title, body=body,
                 data={"question": f"{what} 판정(진행/보류/거절)",
                       "options": [{"id": "accepted", "label": "진행"}, {"id": "on-hold", "label": "보류"},
                                   {"id": "rejected", "label": "거절"}]})
    tid = tid["id"] if isinstance(tid, dict) else tid
    state = load_state()
    state.setdefault(ASKED, {})[key(repo, i["number"])] = tid
    save_state(state)
    return f"{t} 판정을 /Leader에 물음({tid})"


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


def ensure_labels(repo):
    have = {x["name"] for x in json.loads(gh("label", "list", "-R", repo, "--limit", "200", "--json", "name"))}
    for name, (color, desc) in LABELS.items():
        if name not in have:
            gh("label", "create", name, "-R", repo, "--color", color, "--description", desc)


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


def labeled_at(repo, n):
    """repo의 issue n에 in-progress 라벨이 마지막으로 붙은 시각(UTC datetime). 이벤트가 없으면 None."""
    out = gh("api", "--paginate", f"repos/{repo}/issues/{n}/events",
             "--jq", '.[] | select(.event == "labeled" and .label.name == "in-progress") | .created_at')
    times = [ln.strip() for ln in out.splitlines() if ln.strip()]
    if not times:
        return None
    return datetime.datetime.fromisoformat(max(times).replace("Z", "+00:00"))


def fix_open(c, tid):
    """보낸 engine-fix 티켓이 아직 안 끝났으면 True. 기록이 없으면 열린 티켓이 없는 것으로 본다."""
    if not tid:
        return False
    try:
        return c.call("get", id=tid)["status"] not in TERMINAL
    except APIError:
        return False  # 티켓을 못 찾으면 열린 티켓이 없는 것


def unstick(c, repo, n, state):
    """in-progress가 STALE을 넘었고 열린 engine-fix가 없으면 라벨을 떼고 /Leader에 알린다. 뗐으면 결과 한 줄.
    같은 issue에서 GIVE_UP번째로 멈추면 다시 넘기지 않고 needs-human을 단다(T-000046 — 1시간마다 DV 재실행 방지)."""
    at = labeled_at(repo, n)
    if at is None:
        return None
    age = (datetime.datetime.now(datetime.timezone.utc) - at).total_seconds()
    k_ = key(repo, n)
    tid = state.get(k_)
    if age <= STALE or fix_open(c, tid):
        return None
    counts = state.setdefault(UNSTUCK, {})
    k = counts.get(k_, 0) + 1
    mins = int(age // 60)
    head = (f"{repo} issue #{n}의 in-progress 라벨이 {mins // 60}시간 {mins % 60}분 동안 붙어 있었는데 "
            f"DV에 열린 engine-fix 티켓이 없어(보낸 티켓: {tid or '기록 없음'}) DV가 처리 중 멈춘 것으로 보여요. "
            f"이 issue에서 {k}번째예요. ")
    if k >= GIVE_UP:
        gh("issue", "edit", str(n), "-R", repo, "--add-label", "needs-human", "--remove-label", "in-progress")
        gh("issue", "comment", str(n), "-R", repo, "-b",
           f"플랫폼(DV)이 이 issue를 처리하다 {k}번 멈췄어요(마지막 engine-fix 티켓: {tid or '기록 없음'}). "
           f"더 넘기지 않고 `needs-human`을 달아요. 사람이 확인한 뒤 `needs-human`을 떼면 다시 처리를 시도해요.")
        counts.pop(k_, None)  # 사람이 needs-human을 떼면 처음부터 다시 센다
        summary = head + ("더 넘기지 않고 issue에 needs-human 라벨을 달고 코멘트를 남겼어요. "
                          "사람 판단이 필요해요 — needs-human을 떼면 다시 넘깁니다.")
        line = f"{tag(repo, n)} {k}번째 멈춤 — needs-human 달음"
    else:
        gh("issue", "edit", str(n), "-R", repo, "--remove-label", "in-progress")
        counts[k_] = k
        summary = head + (f"라벨을 뗐고, 다음 감시(5분 뒤)에 다시 DV에 넘깁니다. "
                          f"{GIVE_UP}번째로 멈추면 needs-human을 달고 더 넘기지 않아요.")
        line = f"{tag(repo, n)} 라벨이 {mins}분 멈춰 있어 뗌({k}번째)"
    state.pop(k_, None)
    save_state(state)
    rid = c.call("send", to="/Leader", kind="report", body={"summary": summary})
    return f"{line}, /Leader에 알림({rid})"


def prune_closed(open_keys):
    """닫힌 issue의 멈춤 횟수·판정 물음 기록은 지운다 — state가 끝없이 커지지 않게. open_keys = 열린 issue의 key()."""
    state = load_state()
    changed = False
    for k in (UNSTUCK, ASKED):
        counts = state.get(k, {})
        for n in [n for n in counts if n not in open_keys]:
            counts.pop(n)
            changed = True
    if changed:
        save_state(state)


def depends_on(body):
    """issue 본문의 `depends-on: #N`·`선행: #N` 줄에 적힌 issue 번호들(한 줄에 여러 개 가능)."""
    return {int(n) for line in DEPENDS.findall(body or "") for n in re.findall(r"#(\d+)", line)}


def send_fix(c, i):
    """issue i에 in-progress를 달고 /DV에 engine-fix를 보낸다(data.repo = 그 issue의 레포). 결과 한 줄."""
    repo, n = i["repo"], i["number"]
    gh("issue", "edit", str(n), "-R", repo, "--add-label", "in-progress")
    try:
        tid = c.call("send", to="/DV", kind="engine-fix",
                     body={"issue": n, "repo": repo, "title": i["title"], "url": i["url"]})
    except Exception:
        gh("issue", "edit", str(n), "-R", repo, "--remove-label", "in-progress")  # 못 넘겼으면 되돌린다
        raise
    state = load_state()
    state[key(repo, n)] = tid
    save_state(state)
    return f"{tag(repo, n)}을 /DV에 넘김({tid})"


def list_issues():
    """감시 레포마다 라벨을 맞추고 열린 issue를 모은다. issue마다 `repo`를 붙인다."""
    out = []
    for repo in REPOS:
        ensure_labels(repo)
        for i in json.loads(gh("issue", "list", "-R", repo, "--state", "open", "--limit", "200",
                               "--json", "number,title,url,labels,createdAt,body")):
            out.append(dict(i, repo=repo))
    return out


def watch(c):
    """한 번 확인하고 결과 한 줄을 돌려준다."""
    issues = list_issues()
    names = lambda i: {x["name"] for x in i["labels"]}  # noqa: E731
    open_nums = {}  # 레포 → 열린 issue 번호(선행 issue는 같은 레포 안에서만 본다)
    for i in issues:
        open_nums.setdefault(i["repo"], set()).add(i["number"])
    prune_closed({key(i["repo"], i["number"]) for i in issues})
    asked = load_state().get(ASKED, {})
    ask = [ask_verdict(c, i) for i in issues
           if awaiting_verdict(names(i)) and key(i["repo"], i["number"]) not in asked]
    if ask:  # 물은 것만 알리고 끝낸다 — 고르기는 다음 감시에
        return "; ".join(ask)
    busy = [i for i in issues if "in-progress" in names(i)]  # 두 레포를 합쳐 센다
    if busy:
        state = load_state()
        freed = [r for r in (unstick(c, i["repo"], i["number"], state) for i in busy) if r]
        if freed:  # 뗀 issue는 다음 감시에 고른다 — 이번 실행은 알리기까지만
            return "; ".join(freed)
    slots = MAX_IN_PROGRESS - len(busy)
    if slots <= 0:
        return (f"처리 중인 issue가 상한({MAX_IN_PROGRESS})만큼 있어 넘김"
                f"({', '.join(tag(i['repo'], i['number']) for i in busy)})")
    todo, waiting = [], []
    for i in sorted((i for i in issues if eligible(names(i))), key=lambda i: (i["createdAt"], i["number"])):
        before = sorted((depends_on(i.get("body")) & open_nums[i["repo"]]) - {i["number"]})
        if before:  # 선행 issue가 아직 열려 있으면 건너뛴다 — 닫히면 다음 감시에 고른다
            waiting.append(f"{tag(i['repo'], i['number'])}(선행 {', '.join(tag(i['repo'], n) for n in before)} 열림)")
        else:
            todo.append(i)
    out = [send_fix(c, i) for i in todo[:slots]]
    if waiting:
        out.append("기다림: " + ", ".join(waiting))
    return "; ".join(out) or "처리할 issue 없음"


def main():
    c = Client()
    did, failed, wait = None, False, None
    while True:
        t = c.call("next")
        if not t:
            break
        c.call("take", id=t["id"])
        if t["kind"] != TIMER:
            c.call("drop", id=t["id"], reason="EW는 판단하지 않는 스크립트 모듈이에요 — 개선 제안·요청은 /Leader로 보내 주세요")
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
