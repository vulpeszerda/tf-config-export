"""IssueWatcher(Moonlet issue 감시, 옛 이름 MW — DV-7·DV-10에서 이름만 바꿈) — 5분마다 Moonlet 레포의 열린 issue를 보고, 처리할 것을 DV에 넘긴다(사람 지시 LEADER-1, 설계 AR-1, 승인 UP-1).

tftf EW(ew.py)를 거의 그대로 옮겼다. 판정 관문(tftf·accepted)은 뺐다(AR-1 1절). 의존 확인은 AR-5에서 다시 넣었다(승인 LEADER-62).
claude를 쓰지 않는 스크립트다. 판단이 없는 일만 한다:
- 매 실행 맨 앞: waiting-on 라벨 issue마다 AUTHORS가 단 최근 표시 코멘트의 대상이 모두 닫혔으면 라벨을 떼고 코멘트한다.
- in-progress 라벨이 붙은 열린 issue가 MAX_IN_PROGRESS개 이상이면 새로 넘기지 않는다(지금 6 — DV 개발 자리 6과 맞춤, LEADER-478·DV-440).
- 자리가 남으면 in-progress·in-review·needs-human·on-hold·waiting-on 라벨이 없고 작성자가 AUTHORS 안인 issue를
  오래된 순으로 본다. 본문 의존 줄·의존 절에 열린 issue·PR이 있으면 waiting-on과 표시 코멘트를 달고 다음 후보로,
  없으면 in-progress를 달고 /DV에 moonlet-fix를 보낸다(한 번 실행에 하나).
- in-progress가 1시간 넘게 붙어 있는데 그 issue로 보낸 moonlet-fix 티켓이 끝났으면(또는 기록이 없으면)
  DV가 처리 중 멈춘 것이다 — 라벨을 떼고 /Leader에 report 한다.
  본문에 `<!-- moonlet-tf:ticket <ID> -->`(DV가 ops 안에서 올린 issue)가 있고 그 티켓이 안 끝났으면 처리 중으로 본다(DV-182).
  그 티켓이 IssueWatcher에게 안 보이면(엔진 권한 — Leader가 DV에 보낸 티켓) 처리 중으로 본다(DV-232).
  같은 issue에서 두 번째로 멈추면 다시 넘기지 않고 needs-human을 단다.
- gh가 일시적으로 실패하면(네트워크·timeout·rate limit·HTTP 5xx) 티켓을 drop하지 않고 종료 코드 75로 끝낸다.
  엔진이 티켓을 todo로 돌리고 실패로 세지 않은 채 IssueWatcher를 잠시 쉬게 한다. 영구 실패는 drop + 종료 코드 1.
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
MAX_IN_PROGRESS = 6  # 동시에 처리하는 issue 상한. 올리려면 이 값만 바꾸고 tf install --upgrade — DV 개발 자리 수(= [run] concurrency - 운영 몫 1)와 맞춘다
AUTHORS = {"vulpeszerda"}  # 이 계정이 올린 issue만 넘긴다(AR-1 — 남이 올린 issue 본문이 DV의 지시가 되지 않게)
STALE = 3600  # in-progress가 이보다 오래 붙어 있고 열린 moonlet-fix 티켓이 없으면 멈춘 것으로 본다(초)
STATE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "state.json")  # issue 번호 → 보낸 moonlet-fix 티켓 ID (실행끼리 기억이 이어지지 않으므로 홈에 남긴다). 스크립트 옆 — 다른 폴더에서 돌려도 거기 생기지 않게(DV-195)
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
    "waiting-on": ("bfd4f2", "moonlet tf가 다른 issue·PR을 기다림 — 끝나면 자동으로 다시 처리"),
}
SKIP = {"in-progress", "in-review", "needs-human", "on-hold", "waiting-on"}  # 이 라벨이 있으면 넘기지 않는다
# 의존(AR-5 4절): 본문의 의존 줄·의존 절에 적힌 참조만 본다. 다른 곳의 #N은 참고 언급이다.
DEP_LINE = re.compile(r"^\s*(?:depends-on|선행|의존)\s*:(.*)$", re.IGNORECASE)
DEP_HEAD = re.compile(r"^#{1,6}\s*(?:의존|선행|depends on|dependencies)", re.IGNORECASE)
HEAD = re.compile(r"^#{1,6}\s")
FENCE = re.compile(r"^\s*(```|~~~)")
URL = re.compile(r"https?://github\.com/([\w.-]+/[\w.-]+)/(?:issues|pull)/(\d+)")
REF = re.compile(r"(?<![\w/])([\w.-]+/[\w.-]+)?#(\d+)(?!\d)")  # \b가 아님 — "#131이"처럼 한국어 조사가 바로 붙는다
MARK = re.compile(r"<!--\s*moonlet-tf:waiting-on\s+(.*?)\s*-->")
OWNER = re.compile(r"<!--\s*moonlet-tf:ticket\s+([A-Za-z]+-\d+)\s*-->")  # DV가 ops 안에서 올린 issue — 고치는 티켓(DV-182)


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
    """티켓이 아직 안 끝났으면 True. 기록이 없거나 티켓이 없으면 열린 티켓이 없는 것으로 본다.
    엔진은 보낸 쪽·주인·Leader·AU에게만 티켓을 보여 준다 — Leader가 DV에 보낸 ops 티켓(본문 표시 OWNER)은
    IssueWatcher가 못 본다. "볼 수 없어요"(있지만 못 봄)는 처리 중으로 본다(DV-232, #166 — 못 봄을 끝남으로 보아 잘못 멈춤 처리)."""
    if not tid:
        return False
    try:
        return c.call("get", id=tid)["status"] not in TERMINAL
    except APIError as ex:
        return "볼 수 없" in str(ex)  # "티켓이 없어요"면 열린 티켓이 없는 것


def unstick(c, n, state, body=None):
    """in-progress가 STALE을 넘었고 열린 moonlet-fix가 없으면 라벨을 떼고 /Leader에 알린다. 뗐으면 결과 한 줄.
    같은 issue에서 GIVE_UP번째로 멈추면 다시 넘기지 않고 needs-human을 단다(1시간마다 DV 재실행 방지).
    DV가 ops 안에서 올린 issue는 본문 표시(OWNER)의 티켓이 끝나지 않았으면 처리 중으로 본다(DV-182)."""
    at = labeled_at(n)
    if at is None:
        return None
    age = (datetime.datetime.now(datetime.timezone.utc) - at).total_seconds()
    tid = state.get(str(n))
    owner = OWNER.search(body or "")
    if age <= STALE or fix_open(c, tid) or (owner and fix_open(c, owner.group(1))):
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


def refs(text):
    """text 안의 issue·PR 참조 → {(owner/repo, 번호)}. 같은 레포 #N은 REPO로."""
    out = {(r, int(n)) for r, n in URL.findall(text)}
    out |= {(r or REPO, int(n)) for r, n in REF.findall(URL.sub("", text))}
    return out


def deps(n, body):
    """issue n 본문의 의존 줄·의존 절에 적힌 참조(자기 자신 뺌). 코드 블록 안은 보지 않는다."""
    found, inside, code = set(), False, False
    for line in (body or "").splitlines():
        if FENCE.match(line):
            code = not code
            continue
        if code:
            continue
        if HEAD.match(line):
            inside = bool(DEP_HEAD.match(line))
            continue
        m = DEP_LINE.match(line)
        if inside or m:
            found |= refs(m.group(1) if m else line)
    return found - {(REPO, n)}


def name(dep):
    return f"{dep[0]}#{dep[1]}"


def still_open(dep):
    """True 열림 · False 끝남(닫힌 issue, 머지되거나 닫힌 PR) · None 못 봄(404·403 — 의존에서 뺀다). Transient는 그대로 올린다."""
    try:
        return json.loads(gh("api", f"repos/{dep[0]}/issues/{dep[1]}"))["state"] == "open"
    except RuntimeError as ex:
        if isinstance(ex, Transient):
            raise
        return None


def wait(n, open_deps):
    """issue n에 waiting-on을 달고, 무엇을 기다리는지 코멘트(사람이 읽는 글 + 기계가 읽는 표시 줄)를 남긴다."""
    targets = sorted(open_deps)
    gh("issue", "comment", str(n), "-R", REPO, "-b",
       "moonlet tf가 이 issue를 잠시 미뤄요. 아래가 먼저 끝나야 해요.\n"
       + "".join(f"- {name(d)} — 본문 의존에 적혀 있고 아직 열려 있어요\n" for d in targets)
       + "끝나면(닫히거나 머지되면) 5분 안에 자동으로 다시 처리해요.\n"
       "기다릴 필요가 없으면 `waiting-on` 라벨을 떼고 본문 `## 의존` 절에서 그 줄을 지워 주세요.\n"
       f"<!-- moonlet-tf:waiting-on {' '.join(name(d) for d in targets)} -->")
    gh("issue", "edit", str(n), "-R", REPO, "--add-label", "waiting-on")
    return f"#{n} 의존 대기({', '.join(name(d) for d in targets)}) — waiting-on 달음"


def waiting_for(n):
    """issue n에서 AUTHORS가 단 가장 최근 표시 코멘트의 대상들. 표시가 없으면 None(사람이 손으로 단 라벨)."""
    out = gh("api", "--paginate", f"repos/{REPO}/issues/{n}/comments",
             "--jq", '.[] | {login: .user.login, body: .body} | @json')
    marks = [MARK.search(c["body"] or "") for c in map(json.loads, out.splitlines()) if c["login"] in AUTHORS]
    marks = [m for m in marks if m]
    return refs(marks[-1].group(1)) if marks else None


def recheck_waiting(issues):
    """waiting-on issue마다 표시의 대상이 모두 끝났으면 라벨을 떼고 코멘트한다. 결과 줄 목록."""
    lines = []
    for i in issues:
        if not any(x["name"] == "waiting-on" for x in i["labels"]):
            continue
        targets = waiting_for(i["number"])
        if targets is None or any(still_open(d) for d in targets):
            continue
        done = ", ".join(name(d) for d in sorted(targets))
        gh("issue", "edit", str(i["number"]), "-R", REPO, "--remove-label", "waiting-on")
        gh("issue", "comment", str(i["number"]), "-R", REPO, "-b",
           f"기다리던 {done}이 끝나 다시 처리 대상으로 돌려요.")
        lines.append(f"#{i['number']} 의존({done}) 끝나 waiting-on 뗌")
    return lines


def fix_title(i):
    """moonlet-fix 티켓 title — 한 줄, 80자까지(LEADER-135·263)."""
    t = f"Moonlet issue #{i['number']} 고치기: " + " ".join(i["title"].split())
    return t if len(t) <= 80 else t[:79] + "…"


def fix_body(i):
    """moonlet-fix 티켓 body — 첫 줄 요약 + 배경 + `## 확인`에 issue url(LEADER-135·263)."""
    return (f"Moonlet issue #{i['number']}「{i['title']}」을 고쳐 PR을 열어 달라.\n\n"
            "IssueWatcher(Moonlet 레포의 열린 issue를 5분마다 보고 DV에 넘기는 스크립트 모듈)가 "
            "처리할 차례인 이 issue를 골라 `in-progress` 라벨을 달았다. 무엇을 고칠지는 issue 본문에 있다.\n\n"
            f"## 확인\n- issue: {i['url']}\n")


def send_fix(c, i):
    """issue i에 in-progress를 달고 /DV에 moonlet-fix를 보낸다. 결과 한 줄."""
    gh("issue", "edit", str(i["number"]), "-R", REPO, "--add-label", "in-progress")
    try:
        tid = c.call("send", to="/DV", kind="moonlet-fix", title=fix_title(i), body=fix_body(i),
                     data={"issue": i["number"], "title": i["title"], "url": i["url"]})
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
                           "--json", "number,title,url,labels,createdAt,author,body"))
    open_nums = {i["number"] for i in issues}
    prune_closed({str(n) for n in open_nums})
    out = recheck_waiting(issues)  # 자리와 상관없이 맨 앞에 — 뗀 issue는 다음 감시에 고른다
    busy = [i for i in issues if any(x["name"] == "in-progress" for x in i["labels"])]
    if busy:
        state = load_state()
        freed = [r for r in (unstick(c, i["number"], state, i.get("body")) for i in busy) if r]
        if freed:  # 뗀 issue는 다음 감시에 고른다 — 이번 실행은 알리기까지만
            return "; ".join(out + freed)
    slots = MAX_IN_PROGRESS - len(busy)
    if slots <= 0:
        out.append(f"처리 중인 issue가 상한({MAX_IN_PROGRESS})만큼 있어 넘김({', '.join(f'#{i["number"]}' for i in busy)})")
        return "; ".join(out)
    todo = sorted((i for i in issues if eligible(i)), key=lambda i: (i["createdAt"], i["number"]))
    for i in todo:
        state = {d: still_open(d) for d in deps(i["number"], i.get("body"))}
        unseen = [name(d) for d, s in state.items() if s is None]
        if unseen:
            out.append(f"#{i['number']} 확인 못 한 의존 {', '.join(unseen)} 무시")
        opened = {d for d, s in state.items() if s}
        if opened:
            out.append(wait(i["number"], opened))
            continue
        out.append(send_fix(c, i))
        break  # 한 번 실행에 하나 — 자리가 더 남으면 다음 감시(5분 뒤)에 넘긴다
    return "; ".join(out) or "처리할 issue 없음"


def main():
    c = Client()
    did, failed, pause = None, False, None
    while True:
        t = c.call("next")
        if not t:
            break
        c.call("take", id=t["id"])
        if t["kind"] != TIMER:
            c.call("drop", id=t["id"], reason="IssueWatcher는 판단하지 않는 스크립트 모듈이에요 — 개선 제안·요청은 /Leader로 보내 주세요")
            continue
        if did is not None:  # 밀린 발화는 한 번만 처리하고 나머지는 같은 결과로 닫는다
            c.call("done", id=t["id"], result=f"같은 실행에서 이미 확인함: {did}")
            continue
        try:
            did = watch(c)
            c.call("done", id=t["id"], result=did)
        except Transient as ex:  # 티켓은 잡은 채로 둔다 — 엔진이 todo로 돌리고 쉬었다 다시 깨운다
            did, pause = f"일시적 실패(쉬었다 다시): {ex}", ex
            break
        except (RuntimeError, APIError, ValueError, subprocess.SubprocessError) as ex:
            did, failed = f"실패: {ex}", True
            c.call("drop", id=t["id"], reason=did)
    if pause is not None:
        out = {"note": did, "failure": "network", "error": str(pause)}
        if pause.retry_after:
            out["retry_after"] = pause.retry_after
        print(json.dumps(out, ensure_ascii=False))
        return TEMPFAIL
    print(json.dumps({"note": did or "할 일 없음"}, ensure_ascii=False))
    return 1 if failed else 0  # 실패는 종료 코드로 알린다 — 연속 2회면 엔진이 멈추고 Leader에 incident


if __name__ == "__main__":
    sys.exit(main())
