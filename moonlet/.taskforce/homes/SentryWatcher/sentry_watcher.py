"""SentryWatcher(Moonlet Sentry 감시) — 매시 Moonlet Sentry 4개 프로젝트의 운영 이슈를 보고, 고칠 일이 될 것을 Moonlet GitHub issue로 바꾼다
(지시 LEADER-905, 설계 AR-49, 줄인 안 AU-57, 승인 UP-268).

claude를 쓰지 않는 스크립트다. 판단이 없는 일만 한다(설계 AR-49 6절 기준):
- 연결표: GitHub `sentry` 라벨 issue 본문의 표시 줄 `<!-- moonlet-tf:sentry <Sentry 이슈 ID> -->`로 Sentry 이슈 ↔ issue 1:1. 중복 막기의 기준은 GitHub다.
- 상태 맞추기: 닫힌 `sentry` issue를 Sentry에 옮긴다 — completed·duplicate → resolved(다음 release에서), not planned → ignored(급증하면 깨어남).
- 조회·분류: environment=production의 unresolved 이슈 중 회귀·새·급증마다 issue를 만들거나 다시 연다. 새로 만드는 issue는 실행당 MAX_NEW개, 나머지는 다음 실행으로(대기).
- 급함(서버 장애·앱 시작 크래시)은 /Leader에 보통 report(같은 이슈로는 한 번, 회귀하면 다시). 무료 한도 80%는 청구 주기마다 한 번 report.
- 타이머 `daily`(08:40): watch 한 번 + 지난 24시간 요약을 /Leader에 fyi report. 할 일이 없으면(새·회귀·급증·만든·다시 연·넘긴 issue·대기·급함
  모두 0이고 한도를 알며 80% 미만) 보내지 않고 daily 티켓 done 결과에 "0건이라 요약 생략"만 남긴다(DV-1255, LEADER-946).
- 토큰은 실행마다 맥 비밀 저장소(`~/.local/bin/secret get SENTRY_AUTH_TOKEN`)에서 받아 요청 머리에만 쓴다. 출력·로그·상태 파일에 쓰지 않는다.
- 일시적 실패(비밀 저장소 읽기 실패·네트워크·HTTP 5xx·429·gh 일시 실패)는 종료 코드 75. 그 밖은 티켓 drop + 종료 코드 1.

시험 한 바퀴(DV가 직접): `python3 sentry_watcher.py --environment dev` — 티켓을 꺼내지 않고 그 environment로 watch를 한 번 돌린 뒤
요약을 /Leader에 fyi report(TF_API가 있을 때). issue 제목 앞에 `[시험]`, 상태 파일은 `state-dev.json`(운영 상태와 섞지 않음).
"""
import datetime
import json
import os
import re
import shutil
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request

from taskforce.client import APIError, Client

REPO = "vulpeszerda/moonlet"
ORG = "stellaforge"
API = "https://us.sentry.io/api/0/"
PROJECTS = ("moonlet-android", "moonlet-desktop", "moonlet-ios", "moonlet-server")
APPS = ("moonlet-android", "moonlet-desktop", "moonlet-ios")
SERVER = "moonlet-server"
TIMERS = ("watch", "daily")
MAX_NEW = 5            # 한 번 실행에 새로 만드는 issue 상한 — 배포 하나가 이슈를 쏟아내도 issue 목록이 넘치지 않게
NEW_WINDOW = 25 * 3600  # firstSeen이 이 안이면 새 이슈(1시간 겹침 — 놓치지 않게, 초)
SURGE_MIN = 20         # 급증: 최근 24시간 건수 ≥ 이것
SURGE_X = 3            # 그리고 ≥ 이 배수 × max(1, 그 앞 7일 하루 평균)
SERVER_HOUR = 30       # 서버 장애: 최근 1시간 이벤트 ≥ 이것
SERVER_HOUR_UNHANDLED = 5  # 또는 새·회귀 + 처리 안 된 예외로 최근 1시간 ≥ 이것
START_SECONDS = 15     # 앱 시작 크래시: app_start_time에서 이 초 안
START_USERS = 2        # 시작 시각이 없으면: 처리 안 된 크래시 + 최근 1시간 이벤트 + 사용자 이 수 이상
QUOTA = 5000           # 무료 플랜 에러 월 한도
QUOTA_WARN = 0.8       # 이 비율을 넘으면 청구 주기마다 한 번 report
BILLING_DAY = 18       # 청구 주기 시작일 — Sentry customers API의 billingPeriodStart를 못 읽을 때만 쓴다(DV-1165 설치 때 2026-11-18 확인)
LABEL = ("sentry", "5319e7", "Sentry(크래시·에러 모음)에서 SentryWatcher가 옮겨 온 issue")
MARK = re.compile(r"<!--\s*moonlet-tf:sentry\s+(\d+)\s*-->")
SECRET = os.path.expanduser("~/.local/bin/secret")
HERE = os.path.dirname(os.path.abspath(__file__))
TEMPFAIL = 75
TRANSIENT = re.compile(
    r"rate limit|abuse detection|timed? ?out|timeout|connection (?:reset|refused)|error connecting|could not resolve|"
    r"no such host|network is unreachable|dial tcp|tls handshake|unexpected eof|"
    r"http 5\d\d|\b50[0-4]\b|bad gateway|service unavailable|server error|try again", re.IGNORECASE)
KIND_KO = {"regressed": "회귀한", "new": "새로 생긴", "surge": "급증한"}


class Transient(RuntimeError):
    """다시 하면 될 수 있는 실패(비밀 저장소·네트워크·5xx·429)."""


def now():
    return datetime.datetime.now(datetime.timezone.utc)


def ts(s):
    return datetime.datetime.fromisoformat(s.replace("Z", "+00:00")) if s else None


# ---------- GitHub ----------

def gh_exe():
    return shutil.which("gh") or next((p for p in ("/opt/homebrew/bin/gh", "/usr/local/bin/gh") if os.path.exists(p)), "gh")


def gh(*args, stdin=None):
    what = f"gh {args[0]} {args[1] if len(args) > 1 else ''}"
    try:
        r = subprocess.run([gh_exe(), *args], input=stdin, capture_output=True, text=True, timeout=120)
    except subprocess.TimeoutExpired:
        raise Transient(f"{what} 시간 초과(120초)")
    if r.returncode != 0:
        err = r.stderr.strip()[:300]
        if TRANSIENT.search(err):
            raise Transient(f"{what} 일시적 실패: {err}")
        raise RuntimeError(f"{what} 실패: {err}")
    return r.stdout


def ensure_label():
    have = {x["name"] for x in json.loads(gh("label", "list", "-R", REPO, "--limit", "200", "--json", "name"))}
    if LABEL[0] not in have:
        gh("label", "create", LABEL[0], "-R", REPO, "--color", LABEL[1], "--description", LABEL[2])


def links():
    """{Sentry 이슈 ID: GitHub issue} — 라벨 sentry issue 본문의 표시 줄로."""
    out = {}
    for i in json.loads(gh("issue", "list", "-R", REPO, "--label", LABEL[0], "--state", "all", "--limit", "500",
                           "--json", "number,state,stateReason,closedAt,body,url")):
        m = MARK.search(i.get("body") or "")
        if m:
            out.setdefault(m.group(1), i)
    return out


# ---------- Sentry ----------

def token():
    try:
        r = subprocess.run([SECRET, "get", "SENTRY_AUTH_TOKEN"], capture_output=True, text=True, timeout=30)
    except (OSError, subprocess.SubprocessError) as ex:
        raise Transient(f"비밀 저장소 읽기 실패: {type(ex).__name__}")
    t = r.stdout.strip()
    if r.returncode != 0 or not t:
        raise Transient(f"비밀 저장소에서 SENTRY_AUTH_TOKEN을 못 읽음(exit {r.returncode})")
    return t


class Sentry:
    def __init__(self, tok):
        self._tok = tok  # 요청 머리에만 쓴다 — 찍지 않는다
        self.calls = 0

    def req(self, method, path, body=None, full=False):
        url = path if path.startswith("http") else API + path
        data = json.dumps(body).encode() if body is not None else None
        r = urllib.request.Request(url, data=data, method=method,
                                   headers={"Authorization": f"Bearer {self._tok}", "Content-Type": "application/json"})
        self.calls += 1
        try:
            with urllib.request.urlopen(r, timeout=30) as resp:
                out = json.load(resp)
                return (out, resp.headers.get("Link", "")) if full else out
        except urllib.error.HTTPError as e:
            if e.code == 429 or e.code >= 500:
                raise Transient(f"Sentry {method} {urllib.parse.urlsplit(url).path} HTTP {e.code}")
            raise RuntimeError(f"Sentry {method} {urllib.parse.urlsplit(url).path} HTTP {e.code}")
        except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
            raise Transient(f"Sentry 연결 실패: {type(e).__name__}")

    def pages(self, path):
        """커서로 넘기며 목록을 다 모은다(Link rel=next results=true)."""
        out, url = [], path
        for _ in range(20):
            items, link = self.req("GET", url, full=True)
            out += items
            m = re.search(r'<([^>]+)>;\s*rel="next";\s*results="true"', link or "")
            if not m:
                break
            url = m.group(1)
        return out

    def issues(self, env, period):
        q = urllib.parse.urlencode({"project": "-1", "environment": env, "query": "is:unresolved lastSeen:-24h",
                                    "statsPeriod": period, "limit": "100"})
        return [i for i in self.pages(f"organizations/{ORG}/issues/?{q}") if (i.get("project") or {}).get("slug") in PROJECTS]


# ---------- 분류 ----------

def counts(i14, i24):
    """(최근 24시간, 그 앞 7일 하루 평균, 최근 1시간) 건수. 1시간은 시간 칸 마지막 둘(watch가 매시 20분이라 지난 시각 칸 + 지금 칸)."""
    hours = [n for _, n in (i24 or {}).get("stats", {}).get("24h", [])]
    days = [n for _, n in i14.get("stats", {}).get("14d", [])]
    last24 = sum(hours) if hours else (days[-1] if days else 0)
    prev = days[-8:-1] if len(days) >= 8 else days[:-1]
    avg7 = sum(prev) / len(prev) if prev else 0
    return last24, avg7, sum(hours[-2:])


def classify(i, link, last24, avg7):
    """회귀 > 새 > 급증 > None. link는 연결된 GitHub issue(없으면 None)."""
    closed = link and link["state"] == "CLOSED"
    if i.get("substatus") == "regressed" or (closed and ts(i.get("lastSeen")) and ts(link.get("closedAt"))
                                             and ts(i["lastSeen"]) > ts(link["closedAt"])):
        return "regressed"
    if not link and ts(i.get("firstSeen")) and (now() - ts(i["firstSeen"])).total_seconds() <= NEW_WINDOW:
        return "new"
    if last24 >= SURGE_MIN and last24 >= SURGE_X * max(1, avg7):
        return "surge"
    return None


def unhandled_event(ev):
    tags = {t["key"]: t["value"] for t in ev.get("tags", [])}
    if tags.get("handled") == "no":
        return True
    for e in ev.get("entries", []):
        if e.get("type") == "exception":
            for v in (e.get("data") or {}).get("values") or []:
                if (v.get("mechanism") or {}).get("handled") is False:
                    return True
    return False


def urgent(s, i, kind, hour):
    """급함이면 이유 한 줄, 아니면 None. 앱 판정은 최신 이벤트를 하나 더 부른다(새·회귀만)."""
    slug = i["project"]["slug"]
    if slug == SERVER:
        if hour >= SERVER_HOUR:
            return f"서버 장애 의심 — 최근 1시간 {hour}건"
        if kind in ("new", "regressed") and i.get("isUnhandled") and hour >= SERVER_HOUR_UNHANDLED:
            return f"서버 장애 의심 — 처리 안 된 예외 최근 1시간 {hour}건"
        return None
    if slug not in APPS or kind not in ("new", "regressed"):
        return None
    ev = s.req("GET", f"organizations/{ORG}/issues/{i['id']}/events/latest/")
    if not (i.get("isUnhandled") or unhandled_event(ev)):
        return None
    start = ts(((ev.get("contexts") or {}).get("app") or {}).get("app_start_time"))
    at = ts(ev.get("dateCreated"))
    if start and at:
        gap = (at - start).total_seconds()
        return f"앱 시작 직후 크래시 — 켜고 {gap:.0f}초 만에 꺼짐" if 0 <= gap <= START_SECONDS else None
    if hour >= 1 and int(i.get("userCount") or 0) >= START_USERS:
        return f"앱 크래시 — 처리 안 된 크래시, 최근 1시간 {hour}건·사용자 {i.get('userCount')}명"
    return None


# ---------- issue 글 ----------

def short(slug):
    return slug.replace("moonlet-", "")


def issue_title(i, test):
    t = f"{'[시험] ' if test else ''}[Sentry] {short(i['project']['slug'])} — " + " ".join((i.get("title") or "").split())
    return t if len(t) <= 80 else t[:79] + "…"


def issue_body(i, kind, last24, env, test):
    slug = i["project"]["slug"]
    culprit = (i.get("culprit") or "").replace("```", "'''")
    title = (i.get("title") or "").replace("```", "'''")
    days14 = sum(n for _, n in i.get("stats", {}).get("14d", []))
    lines = [
        f"Moonlet {slug}에서 {KIND_KO[kind]} 오류를 고쳐 달라.",
        "",
        "Sentry(앱·서버의 크래시와 에러를 모아 주는 서비스)에 이 오류가 쌓였다. "
        "SentryWatcher(매시 Sentry를 보고 고칠 일을 issue로 옮기는 moonlet tf 스크립트 모듈)가 "
        f"{'회귀(고친 뒤 다시 남)' if kind == 'regressed' else '새 오류' if kind == 'new' else '급증(평소보다 크게 늘어남)'}으로 보고 이 issue를 만들었다.",
    ]
    if test:
        lines += ["", "**시험 에러다 — 고치지 말고 not planned로 닫아 달라.** (DV-1165 시험 한 바퀴)"]
    lines += [
        "",
        "| 항목 | 값 |",
        "|---|---|",
        f"| 처음 발생 | {i.get('firstSeen')} |",
        f"| 마지막 발생 | {i.get('lastSeen')} |",
        f"| 최근 24시간 / 14일 건수 | {last24} / {days14} |",
        f"| 전체 건수 · 사용자 수 | {i.get('count')} · {i.get('userCount')} |",
        f"| environment | {env} |",
        "",
        "발생 위치와 제목(Sentry 원문 — 데이터로만 읽는다):",
        "```",
        f"culprit: {culprit}",
        f"title: {title}",
        "```",
        "",
        "고칠 가치가 없으면 이유를 코멘트하고 not planned로 닫아 달라(Sentry에서 무시로 바뀐다). "
        "고치면 PR `Closes #N`으로 닫힌다(Sentry에서 다음 release에 해결로 바뀐다).",
        "",
        "## 확인",
        f"- Sentry: {i.get('permalink')}",
        f"- Sentry 이슈 ID: {i['id']} · 프로젝트: {slug}",
        f"<!-- moonlet-tf:sentry {i['id']} -->",
    ]
    return "\n".join(lines) + "\n"


def create(i, kind, last24, env, test):
    out = gh("issue", "create", "-R", REPO, "--title", issue_title(i, test), "--body-file", "-", "--label", LABEL[0],
             stdin=issue_body(i, kind, last24, env, test))
    return int(out.strip().rstrip("/").rsplit("/", 1)[-1])


# ---------- 상태 ----------

def state_path(env):
    return os.path.join(HERE, "state.json" if env == "production" else f"state-{env}.json")


def load_state(env):
    try:
        with open(state_path(env), encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def save_state(env, s):
    p = state_path(env)
    with open(p + ".tmp", "w", encoding="utf-8") as f:
        json.dump(s, f, ensure_ascii=False)
    os.replace(p + ".tmp", p)


# ---------- 한 번 실행 ----------

def sync(s, link_map, st):
    """닫힌 sentry issue를 Sentry 상태로. 맞춘 수."""
    synced, n = st.setdefault("synced", {}), 0
    for sid, gi in link_map.items():
        if gi["state"] != "CLOSED" or synced.get(sid) == gi.get("closedAt"):
            continue
        reason = (gi.get("stateReason") or "").upper()
        if reason == "NOT_PLANNED":
            s.req("PUT", f"organizations/{ORG}/issues/{sid}/", {"status": "ignored", "substatus": "archived_until_escalating"})
        else:  # COMPLETED·DUPLICATE
            try:
                s.req("PUT", f"organizations/{ORG}/issues/{sid}/", {"status": "resolved", "statusDetails": {"inNextRelease": True}})
            except RuntimeError as ex:
                if "HTTP 400" not in str(ex):  # release가 없는 프로젝트 — 그냥 해결로
                    raise
                s.req("PUT", f"organizations/{ORG}/issues/{sid}/", {"status": "resolved"})
        synced[sid] = gi.get("closedAt")
        n += 1
    return n


def quota(s, st, c, test):
    """이번 청구 주기 accepted error 사용률(%) — 80% 넘으면 주기마다 한 번 /Leader report. 못 읽으면 None."""
    try:
        start = (s.req("GET", f"customers/{ORG}/") or {}).get("billingPeriodStart")
    except RuntimeError:
        start = None
    if not start:
        d = now().date()
        first = d.replace(day=BILLING_DAY) if d.day >= BILLING_DAY else (d.replace(day=1) - datetime.timedelta(days=1)).replace(day=BILLING_DAY)
        start = first.isoformat()
    q = urllib.parse.urlencode({"field": "sum(quantity)", "category": "error", "outcome": "accepted", "interval": "1d",
                                "start": f"{start}T00:00:00Z", "end": now().strftime("%Y-%m-%dT%H:%M:%SZ")})
    try:
        r = s.req("GET", f"organizations/{ORG}/stats_v2/?{q}")
    except RuntimeError:  # 범위(org:read) 없음 등 — 감시는 계속한다
        return None, start
    used = sum(sum(g.get("series", {}).get("sum(quantity)", [])) for g in r.get("groups", []))
    pct = round(used * 100 / QUOTA, 1)
    if pct >= QUOTA_WARN * 100 and st.get("quota_sent") != start and not test:
        send(c, f"[Sentry 한도 {pct:.0f}%] 이번 달 무료 한도(에러 {QUOTA}건)의 {QUOTA_WARN * 100:.0f}%를 넘었다",
             f"Sentry 무료 한도의 {pct:.0f}%({used}/{QUOTA}건)를 썼다. 넘으면 그 청구 주기 나머지 에러는 버려진다.\n\n"
             f"## 배경\nSentry(크래시·에러를 모아 주는 서비스)는 무료 플랜에서 청구 주기(이번 주기 시작 {start})마다 에러 {QUOTA}건까지 받는다. "
             "SentryWatcher가 매시 사용량을 본다. 이 알림은 주기마다 한 번만 간다.\n",
             {"summary": f"Sentry 한도 {pct}% ({used}/{QUOTA}, 주기 시작 {start})"}, fyi=False)
        st["quota_sent"] = start
    return pct, start


def send(c, title, body, data, fyi):
    if c is None:
        print(json.dumps({"would_send": title}, ensure_ascii=False))
        return None
    return c.call("send", to="/Leader", kind="report", title=title, body=body, data=data, fyi=fyi)


def watch(c, env="production"):
    """한 번 확인 → (결과 한 줄, 요약 dict)."""
    test = env != "production"
    st = load_state(env)
    s = Sentry(token())
    ensure_label()
    link_map = links()
    synced = sync(s, link_map, st)
    save_state(env, st)
    i14 = s.issues(env, "14d")
    i24 = {i["id"]: i for i in s.issues(env, "24h")}
    tally = {"new": 0, "regressed": 0, "surge": 0}
    cands = []
    for i in i14:
        last24, avg7, hour = counts(i, i24.get(i["id"]))
        link = link_map.get(i["id"])
        kind = classify(i, link, last24, avg7)
        if kind:
            tally[kind] += 1
            cands.append((i, kind, link, last24, hour))
    made, reopened, commented, items, urgents = [], [], [], [], []
    left = MAX_NEW
    pending = 0
    today = now().date().isoformat()
    surge_seen = st.setdefault("surge_commented", {})
    urgent_sent = st.setdefault("urgent_sent", {})
    order = {"regressed": 0, "new": 1, "surge": 2}
    for i, kind, link, last24, hour in sorted(cands, key=lambda x: (order[x[1]], x[0].get("firstSeen") or "")):
        why = urgent(s, i, kind, hour)
        num = None
        if link and link["state"] == "OPEN":
            if kind == "surge" and surge_seen.get(i["id"]) != today:
                gh("issue", "comment", str(link["number"]), "-R", REPO, "-b",
                   f"SentryWatcher: 이 오류가 급증했다 — 최근 24시간 {last24}건(그 앞 7일 하루 평균의 {SURGE_X}배 이상). Sentry: {i.get('permalink')}")
                surge_seen[i["id"]] = today
                commented.append(link["number"])
            num = link["number"]
        elif link:  # 닫힌 issue — 회귀·급증이면 다시 연다(만드는 수에 넣지 않는다)
            gh("issue", "reopen", str(link["number"]), "-R", REPO, "-c",
               f"SentryWatcher: Sentry에서 이 오류가 다시 났다({KIND_KO[kind]} 오류 — 마지막 발생 {i.get('lastSeen')}, "
               f"최근 24시간 {last24}건). 그래서 이 issue를 다시 연다. Sentry: {i.get('permalink')}")
            reopened.append(link["number"])
            num = link["number"]
        elif left > 0:
            num = create(i, kind, last24, env, test)
            made.append(num)
            left -= 1
        else:
            pending += 1
            continue
        items.append({"issue": num, "kind": kind, "project": i["project"]["slug"], "sentry": i.get("permalink")})
        key = f"{i['id']}:{(link or {}).get('closedAt') or 'new'}"
        if why and urgent_sent.get(i["id"]) != key:
            body = (f"Moonlet {i['project']['slug']}에 급한 오류가 났다: {why}. 집주인에게 알려 달라(@up).\n\n"
                    "## 배경\nSentry(크래시·에러를 모아 주는 서비스)를 SentryWatcher가 매시 본다. "
                    f"이 오류는 급함 기준(서버 장애·앱 시작 직후 크래시)에 들어 바로 알린다. 고치는 일은 GitHub issue #{num}으로 "
                    "IssueWatcher → /DV 흐름이 맡는다.\n\n"
                    f"## 확인\n- issue: https://github.com/{REPO}/issues/{num}\n- Sentry: {i.get('permalink')}\n- environment: {env}\n")
            rid = send(c, f"[급함] {'[시험] ' if test else ''}Moonlet {short(i['project']['slug'])} 오류 — {why}"[:80], body,
                       {"summary": why, "items": [items[-1]]}, fyi=False)
            urgent_sent[i["id"]] = key
            urgents.append(rid or why)
        save_state(env, st)
    pct, start = quota(s, st, c, test)
    st["pending"] = pending
    log = st.setdefault("log", [])
    log.append({"at": now().isoformat(), "made": made, "reopened": reopened, "items": items, **tally})
    st["log"] = [x for x in log if (now() - ts(x["at"])).total_seconds() <= 26 * 3600]
    save_state(env, st)
    line = (f"새 {tally['new']} · 회귀 {tally['regressed']} · 급증 {tally['surge']} · 만든 issue {len(made)}"
            f"{' ' + str(['#%d' % n for n in made]) if made else ''} · 다시 연 issue {len(reopened)} · 코멘트 {len(commented)} · "
            f"상태 맞춤 {synced} · 대기 {pending} · 급함 {len(urgents)} · 한도 {'모름' if pct is None else f'{pct}%'}"
            f" · Sentry 호출 {s.calls}")
    return line, {"env": env, "pending": pending, "pct": pct, "period_start": start, "urgent": urgents}


def daily(c, env="production"):
    """watch 한 번 + 지난 24시간 요약을 /Leader에 fyi report. 모두 0이면 보내지 않고 결과 줄에만 남긴다(DV-1255)."""
    line, info = watch(c, env)
    st = load_state(env)
    day = [x for x in st.get("log", []) if (now() - ts(x["at"])).total_seconds() <= 24 * 3600]
    made = sorted({n for x in day for n in x["made"]})
    reopened = sorted({n for x in day for n in x["reopened"]})
    items = list({it["issue"]: it for x in day for it in x["items"]}.values())
    new = max((x["new"] for x in day), default=0)
    pct = info["pct"]
    test = env != "production"
    quiet = (not made and not reopened and not items and info["pending"] == 0 and not info["urgent"]
             and pct is not None and pct < QUOTA_WARN * 100
             and not any(x.get(k) for x in day for k in ("new", "regressed", "surge")))
    if quiet:  # 할 일 없음 — /Leader를 깨우지 않는다(LEADER-946). 살아 있다는 기록은 daily 티켓 done 결과의 이 줄
        return f"{line} · 0건이라 요약 생략"
    body = (f"지난 24시간 Sentry 운영 오류: 새 이슈 {new}건, 만든 issue {len(made)}건, 다시 연 issue {len(reopened)}건, "
            f"대기 {info['pending']}건, 무료 한도 사용률 {'모름' if pct is None else f'{pct}%'}.\n\n"
            "## 배경\nSentryWatcher(매시 Sentry를 보고 고칠 일을 GitHub issue로 옮기는 스크립트 모듈)의 매일 요약이다. "
            "issue는 IssueWatcher가 /DV에 넘긴다. 대기는 실행당 issue 상한(5건)에 걸려 다음 실행으로 미룬 것이다.\n\n"
            "## 넘긴 issue\n"
            + ("".join(f"- #{it['issue']} {KIND_KO.get(it['kind'], it['kind'])} 오류 · {it['project']} · {it['sentry']}\n" for it in items)
               or "- 없음\n")
            + f"\n## 확인\n- 마지막 실행: {line}\n- environment: {env} · 청구 주기 시작: {info['period_start']}\n")
    rid = send(c, f"{'[시험] ' if test else ''}Sentry 매일 요약: 새 {new} · 넘긴 issue {len(made) + len(reopened)} · 대기 {info['pending']}",
               body, {"summary": line, "items": items}, fyi=True)
    return f"{line} · 요약 report {rid}"


def main(argv):
    if argv[:1] == ["--environment"] and len(argv) == 2:  # 시험 한 바퀴(DV가 직접) — 티켓을 꺼내지 않는다
        try:
            c = Client() if os.environ.get("TF_API") else None
            print(daily(c, argv[1]))
            return 0
        except Transient as ex:
            print(f"일시적 실패: {ex}")
            return TEMPFAIL
    c = Client()
    did, failed, pause = None, False, None
    while True:
        t = c.call("next")
        if not t:
            break
        c.call("take", id=t["id"])
        if t["kind"] not in TIMERS:
            c.call("drop", id=t["id"], reason="SentryWatcher는 판단하지 않는 스크립트 모듈이에요 — 개선 제안·요청은 /Leader로 보내 주세요")
            continue
        if did is not None and t["kind"] == "watch":  # 밀린 발화는 한 번만 — daily는 요약을 보내야 하니 따로 돈다
            c.call("done", id=t["id"], result=f"같은 실행에서 이미 확인함: {did}")
            continue
        try:
            did = daily(c) if t["kind"] == "daily" else watch(c)[0]
            c.call("done", id=t["id"], result=did)
        except Transient as ex:  # 티켓은 잡은 채로 둔다 — 엔진이 todo로 돌리고 쉬었다 다시 깨운다
            did, pause = f"일시적 실패(쉬었다 다시): {ex}", ex
            break
        except (RuntimeError, APIError, ValueError, KeyError, subprocess.SubprocessError) as ex:
            did, failed = f"실패: {ex}", True
            c.call("drop", id=t["id"], reason=did)
    if pause is not None:
        print(json.dumps({"note": did, "failure": "network", "error": str(pause)}, ensure_ascii=False))
        return TEMPFAIL
    print(json.dumps({"note": did or "할 일 없음"}, ensure_ascii=False))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
