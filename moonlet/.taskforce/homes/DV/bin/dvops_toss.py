"""토스증권 Open API 조회 실측 — DV-1787(LEADER-1081). 주문·정정·취소·조건주문 호출은 이 파일에 없다(POST는 토큰 발급뿐).

  toss who                — 키를 쓰는 프로그램이 있나: 도는 프로세스·열린 연결·crontab·launchd·ikran 예약·그리핀 예약(읽기 전용).
                            프롬프트·이름·종목은 안 찍는다(시각표·켜짐·마지막 실행만)
  toss route              — 나가는 길: 이 실행·운영 서버 프로세스의 기본 경로와 프록시·Tailscale 출구 유무(IP 값은 안 찍음)
  toss probe              — 토큰 A → B → A로 조회(앞 토큰이 끊기나) + 조회 함수마다 상태 코드·오류 코드·스펙에 있는 응답 칸 이름만.
                            키를 쓰는 프로세스·연결이 있으면 2로 멈춘다(새 토큰이 앞 토큰을 끊는다). 값·계좌·종목·금액은 안 찍는다
  toss guard              — 지금 키를 쓰는 것이 있나(프로세스·연결·tf 밖 claude). 0 없음 · 2 있음
  toss import-owner moonlet.UP-312 — DV-1795 한 번짜리: guard 뒤 배포 코드의 등록 명령 한 번(이미 있으면 아무것도 안 함)
  toss live-check         — DV-1795: guard 뒤 배포 코드(StockService)로 조회만 부르고 문서 사본과 칸을 맞댄다(bin/toss_live_check.py). 토큰을 새로 받는다
  toss live-selftest      — 맞대기 코드를 문서 예시로 시험(토스를 부르지 않음)
"""
import json
import os
import re
import sqlite3
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

KEYS = re.compile(r"toss|workspace/stock|paper\.(daemon|launch)|portfolio\.py|quote\.py|watch_(buy|notify)|모의투자|매도 감시|주식|미장", re.I)


def sh(*cmd):
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=60, env={**os.environ, "LC_ALL": "C"})
        return p.stdout
    except (OSError, subprocess.TimeoutExpired) as e:
        return f"(실행 못 함: {type(e).__name__})"


def who():
    print("## 프로세스(명령줄에 걸리는 낱말이 있는 것 — pid·띄운 지·실행 파일만)")
    me = {os.getpid(), os.getppid()}
    n = 0
    for ln in sh("ps", "-axww", "-o", "pid=,etime=,args=").splitlines():
        f = ln.split(None, 2)
        if len(f) < 3 or int(f[0]) in me or "dvops.py toss" in f[2]:
            continue
        # 에이전트 프롬프트에 티켓 글이 실려 걸리는 것은 실행 파일로 가린다
        m = re.search(r"toss_invest|toss-invest|workspace/stock|scripts[/.]paper|watch_buy_signal|watch_notify|tossctl", f[2])
        if m:
            n += 1
            print(f"  pid {f[0]} · {f[1]} · {os.path.basename(f[2].split()[0])} · 걸린 낱말 {m.group(0)}")
    print(f"  → {n}개")
    print("## cwd가 stock·toss-invest인 프로세스")
    cur, hit = "", []
    for ln in sh("lsof", "-a", "-d", "cwd", "-Fpcn").splitlines():
        if ln[:1] == "p":
            cur = ln[1:]
        elif ln[:1] == "c":
            cur += " " + ln[1:]
        elif ln[:1] == "n" and re.search(r"/workspace/(stock|toss-invest|tossctl-gate)(/|$)", ln[1:]):
            hit.append(cur)
    print("  " + (" · ".join(hit) or "없음"))
    print("## openapi.tossinvest.com 주소로 열린 연결")
    ips = set(re.findall(r"^\d+\.\d+\.\d+\.\d+$|^[0-9a-f:]{6,}$", sh("dig", "+short", "openapi.tossinvest.com", "A"), re.M))
    conns = [x for x in sh("lsof", "-nP", "-iTCP", "-sTCP:ESTABLISHED").splitlines() if any(f"->{i}:" in x for i in ips)]
    print(f"  주소 {len(ips)}개 확인 · 연결 {len(conns)}개 " + " ".join(x.split()[0] + "/" + x.split()[1] for x in conns))
    print("## crontab")
    c = [x for x in sh("crontab", "-l").splitlines() if x.strip() and not x.startswith("#")]
    print(f"  줄 {len(c)}개 · 걸림 {sum(bool(KEYS.search(x)) for x in c)}개")
    print("## launchd 서비스 이름")
    print("  걸림: " + (" ".join(x.split()[-1] for x in sh("launchctl", "list").splitlines() if re.search(r"toss|stock|paper", x, re.I)) or "없음"))
    print("## ikran 예약(걸리는 것만 — id·시각표·켜짐·마지막 실행)")
    db = sqlite3.connect("file:/Users/stella/.ikran/state/ikran.db?mode=ro", uri=True)
    rows = db.execute("SELECT id,cron,enabled,last_run_at,name,prompt FROM schedules").fetchall()
    hit = [r for r in rows if KEYS.search(r[4] + " " + r[5])]
    print(f"  전체 {len(rows)} · 걸림 {len(hit)}")
    for r in hit:
        print(f"  {r[0]} · {r[1]} · enabled={r[2]} · last_run={r[3]} · 걸린 낱말 {sorted(set(m.group(0) for m in KEYS.finditer(r[4] + ' ' + r[5])))}")
    print("## 그리핀 예약(걸리는 것만)")
    cc = sqlite3.connect("file:/Users/stella/srv/moonlet/data/cc/engine.db?mode=ro", uri=True)
    rows = cc.execute("SELECT s.id,s.cron,s.last_run,s.name,s.prompt,COALESCE(t.paused,0),o.run_at FROM cc_schedules s"
                      " LEFT JOIN cc_schedule_state t ON t.schedule_id=s.id LEFT JOIN cc_schedule_once o ON o.schedule_id=s.id").fetchall()
    hit = [r for r in rows if KEYS.search(r[3] + " " + r[4])]
    print(f"  전체 {len(rows)} · 걸림 {len(hit)}")
    for r in hit:
        print(f"  {r[0]} · {r[1]} · paused={r[5]} · once={r[6]} · last_run={r[2]} · 걸린 낱말 {sorted(set(m.group(0) for m in KEYS.finditer(r[3] + ' ' + r[4])))}")
    return 0


def route():
    print("## 기본 경로(인터페이스만)")
    for ln in sh("route", "-n", "get", "default").splitlines():
        if "interface" in ln:
            print("  " + ln.strip())
    for ip in sh("dig", "+short", "openapi.tossinvest.com", "A").split():
        for ln in sh("route", "-n", "get", ip).splitlines():
            if "interface" in ln:
                print("  토스 주소로: " + ln.strip())
    print("## 프록시 환경변수 이름(이 실행): " + (" ".join(k for k in os.environ if k.lower().endswith("_proxy")) or "없음"))
    px = [x.strip() for x in sh("scutil", "--proxy").splitlines() if re.search(r"(HTTP|HTTPS|SOCKS|ProxyAutoConfig)Enable", x)]
    print("## 시스템 프록시: " + (" · ".join(px) or "없음"))
    ts = next((p for p in ("/opt/homebrew/bin/tailscale", "/usr/local/bin/tailscale", "/Applications/Tailscale.app/Contents/MacOS/Tailscale") if os.path.exists(p)), "")
    if ts:
        import json
        try:
            st = json.loads(sh(ts, "status", "--json"))
            print(f"## Tailscale: {st.get('BackendState')} · 출구 노드 쓰는 중={bool(st.get('ExitNodeStatus'))}")
        except ValueError:
            print("## Tailscale: 상태 못 읽음")
    else:
        print("## Tailscale 명령 없음")
    vpn = [x for x in sh("scutil", "--nc", "list").splitlines() if "(Connected)" in x]
    print(f"## 켜진 VPN 설정 {len(vpn)}개")
    for label in ("com.stellaforge.moonlet.server",):
        out = sh("launchctl", "print", f"gui/501/{label}")
        m = re.search(r"\bpid = (\d+)", out)
        # 값은 안 본다 — 환경변수 이름 가운데 프록시가 있는지만
        names = re.findall(r"^\s*(\w+_proxy|\w+_PROXY)\s*=>", out, re.M)
        print(f"## {label}: pid {'있음' if m else '없음'} · 같은 사용자·같은 맥 · 프록시 환경변수 {names or '없음'}")
    return 0


BASE = "https://openapi.tossinvest.com"
SPEC = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "work/toss-DV-1787/openapi.json")


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):  # 키·토큰이 다른 주소로 따라가지 않게
        return None


_OPEN = urllib.request.build_opener(urllib.request.ProxyHandler({}), _NoRedirect)


def _call(req):
    """(상태 코드, 본문 dict, 헤더). 예외 글에는 요청이 실리지 않게 종류만 돌려준다."""
    try:
        with _OPEN.open(req, timeout=20) as r:
            raw, st, hd = r.read(), r.status, r.headers
    except urllib.error.HTTPError as e:
        raw, st, hd = e.read(), e.code, e.headers
    except (OSError, ValueError) as e:
        return 0, {"error": {"code": type(e).__name__}}, {}
    try:
        return st, json.loads(raw), hd
    except ValueError:
        return st, {}, hd


def _token():
    cred = {}
    with open(os.path.expanduser("~/.toss-invest.env"), encoding="utf-8") as f:
        for ln in f:
            k, s, v = ln.strip().partition("=")
            if s and not k.startswith("#"):
                cred[k.strip()] = v.strip()
    body = urllib.parse.urlencode({"grant_type": "client_credentials", "client_id": cred.get("TOSSCTL_OPENAPI_KEY", ""),
                                   "client_secret": cred.get("TOSSCTL_OPENAPI_SECRET", "")}).encode()
    st, j, hd = _call(urllib.request.Request(BASE + "/oauth2/token", data=body, method="POST",
                                             headers={"Content-Type": "application/x-www-form-urlencoded"}))
    return st, j, hd


def _get(path, tok, acct=None, **q):
    h = {"Authorization": f"Bearer {tok}"}
    if acct is not None:
        h["X-Tossinvest-Account"] = str(acct)
    return _call(urllib.request.Request(BASE + path + ("?" + urllib.parse.urlencode(q) if q else ""), headers=h, method="GET"))


def _names():
    """스펙에 있는 칸 이름만 찍는다(응답의 값이 이름 자리에 와도 새지 않게)."""
    out = set()

    def walk(v):
        if isinstance(v, dict):
            for k, x in v.items():
                if k == "properties" and isinstance(x, dict):
                    out.update(x)
                walk(x)
        elif isinstance(v, list):
            for x in v:
                walk(x)
    with open(SPEC, encoding="utf-8") as f:
        walk(json.load(f))
    return out


def _fields(v, ok, depth=0):
    if depth > 6:
        return "…"
    if isinstance(v, dict):
        return "{" + ", ".join((k if k in ok else "(스펙에 없는 이름)") + (_fields(x, ok, depth + 1) if isinstance(x, (dict, list)) else "")
                               for k, x in v.items()) + "}"
    if isinstance(v, list):
        return "[" + (_fields(v[0], ok, depth + 1) if v and isinstance(v[0], (dict, list)) else "") + "]"
    return ""


def _err(j):
    e = j.get("error") if isinstance(j, dict) else None
    c = e.get("code") if isinstance(e, dict) else e
    return f" · 오류 {c}" if isinstance(c, str) and re.fullmatch(r"[A-Za-z_-]{1,60}", c) else ""


def _rl(hd):
    v = hd.get("X-RateLimit-Limit") if hd else None
    return f" · X-RateLimit-Limit {v}" if v and v.isdigit() else ""


def busy():
    """토큰을 새로 받으면 앞 토큰이 끊긴다 — 받기 직전에 키를 쓰는 것이 있나."""
    out = []
    cur = ""
    for ln in sh("lsof", "-a", "-d", "cwd", "-Fpcn").splitlines():
        if ln[:1] == "p":
            cur = ln[1:]
        elif ln[:1] == "n" and re.search(r"/workspace/(stock|toss-invest|tossctl-gate)(/|$)", ln[1:]):
            out.append(f"cwd pid {cur}")
    for ln in sh("ps", "-axww", "-o", "pid=,args=").splitlines():
        f = ln.split(None, 1)
        if len(f) == 2 and os.path.basename(f[1].split()[0]) != "claude" and "dvops.py toss" not in f[1] and re.search(
                r"toss_invest|toss-invest|workspace/stock|scripts[/.]paper|watch_buy_signal|watch_notify", f[1]):
            out.append(f"프로세스 pid {f[0]}")
    ips = re.findall(r"^\d+\.\d+\.\d+\.\d+$", sh("dig", "+short", "openapi.tossinvest.com", "A"), re.M)
    out += ["연결 " + x.split()[1] for x in sh("lsof", "-nP", "-iTCP", "-sTCP:ESTABLISHED").splitlines() if any(f"->{i}:" in x for i in ips)]
    return out


def probe():
    b = busy()
    if b:
        print("[멈춤] 키를 쓰는 것이 있어 토큰을 받지 않음: " + " · ".join(b))
        return 2
    ok = _names()
    print("## 토큰(값은 메모리에만)")
    st, j, hd = _token()
    a = j.get("access_token") if isinstance(j, dict) else None
    print(f"  A 발급 {st}{_err(j)}{_rl(hd)} · 칸 {sorted(k for k in j if re.fullmatch(r'[a-z_]+', k))} · expires_in {j.get('expires_in') if isinstance(j.get('expires_in'), int) else '-'}")
    if not a:
        return 1
    st, j, hd = _get("/api/v1/market-calendar/KR", a)
    print(f"  A로 조회(장 운영) {st}{_err(j)}")
    time.sleep(1)
    st, j, hd = _token()
    t = j.get("access_token") if isinstance(j, dict) else None
    print(f"  B 발급 {st}{_err(j)} · A와 {'같음' if t == a else '다름'}")
    if not t:
        return 1
    for wait in (0, 5):
        time.sleep(wait)
        st, j, hd = _get("/api/v1/market-calendar/KR", a)
        print(f"  B 발급 뒤 A로 조회(+{wait}초) {st}{_err(j)}")
    st, j, hd = _get("/api/v1/market-calendar/KR", t)
    print(f"  B로 조회 {st}{_err(j)}")
    print("## 조회")

    def show(name, path, acct=None, **q):
        time.sleep(0.4)
        st, j, hd = _get(path, t, acct, **q)
        body = j.get("result", j) if isinstance(j, dict) else j
        print(f"  {name}: {st}{_err(j)}{_rl(hd)} · 봉투 {sorted(k for k in j if k in ('result', 'error'))} · {_fields(body, ok) if st == 200 else ''}")
        return body

    ac = show("계좌", "/api/v1/accounts")
    rows = ac if isinstance(ac, list) else []
    seq = rows[0].get("accountSeq") if rows and isinstance(rows[0], dict) else None
    show("시세 KR", "/api/v1/prices", symbols="005930")
    show("시세 US", "/api/v1/prices", symbols="AAPL")
    show("종목 정보 KR·US", "/api/v1/stocks", symbols="005930,AAPL")
    show("가격제한 KR", "/api/v1/price-limits", symbol="005930")
    show("가격제한 US", "/api/v1/price-limits", symbol="AAPL")
    show("장 운영 KR", "/api/v1/market-calendar/KR")
    show("장 운영 US", "/api/v1/market-calendar/US")
    show("환율", "/api/v1/exchange-rate", baseCurrency="USD", quoteCurrency="KRW")
    if seq is None:
        print("  accountSeq를 못 얻어 계좌 조회는 건너뜀")
        return 1
    show("보유·손익", "/api/v1/holdings", seq)
    show("매수가능금액 KRW", "/api/v1/buying-power", seq, currency="KRW")
    show("매수가능금액 USD", "/api/v1/buying-power", seq, currency="USD")
    show("판매가능수량 KR", "/api/v1/sellable-quantity", seq, symbol="005930")
    show("판매가능수량 US", "/api/v1/sellable-quantity", seq, symbol="AAPL")
    show("미체결 주문 목록", "/api/v1/orders", seq, status="OPEN")
    show("수수료", "/api/v1/commissions", seq)
    show("계좌 헤더 없이 보유", "/api/v1/holdings")
    show("통화 없이 매수가능금액", "/api/v1/buying-power", seq)
    return 0


APP_SERVER = "/Users/stella/srv/moonlet/app/server"
LIVE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "toss_live_check.py")


def _cwd(pid):
    return next((x[1:] for x in sh("lsof", "-a", "-p", str(pid), "-d", "cwd", "-Fn").splitlines() if x[:1] == "n"), "")


def outsiders():
    """tf 모듈(이 층 홈·tftf에서 도는 claude) 말고 주식 도구를 다루는 claude가 있나 — who()가 낱말만 보고 거르던 것을 cwd로 가린다."""
    out = []
    for ln in sh("ps", "-axww", "-o", "pid=,args=").splitlines():
        f = ln.split(None, 1)
        if len(f) == 2 and os.path.basename(f[1].split()[0]) == "claude" and re.search(
                r"toss_invest|toss-invest|workspace/stock|tossctl", f[1]) and "/.taskforce/homes/" not in _cwd(f[0]):
            out.append(f"claude pid {f[0]}(tf 모듈 아님)")
    return out


def deployed(args, timeout):
    """배포 클론 코드로 돌린다. stderr는 예외 글에 값이 섞일 수 있어 찍지 않는다."""
    uv = next((p for p in ("/opt/homebrew/bin/uv", os.path.expanduser("~/.local/bin/uv")) if os.path.exists(p)), "uv")
    p = subprocess.run([uv, "run", "--frozen", "--project", APP_SERVER, "python", *args], cwd=APP_SERVER,
                       capture_output=True, text=True, timeout=timeout, env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"})
    print(p.stdout.strip() or "(출력 없음)")
    print(f"종료 코드 {p.returncode} · stderr {len(p.stderr.splitlines())}줄(안 찍음)")
    return p.returncode


def guard():
    b = busy() + outsiders()
    if b:
        print("[멈춤] 키를 쓰는 것이 있어 토큰을 받지 않음: " + " · ".join(b))
    else:
        print("키를 쓰는 프로그램·연결 0 " + time.strftime("%H:%M:%S"))
    return not b


def main(a):
    if a == ["guard"]:
        return 0 if guard() else 2
    if a == ["import-owner", "moonlet.UP-312"]:
        return deployed(["-m", "moonlet_server.stock.import_owner"], 120) if guard() else 2
    if a == ["live-check"]:
        return deployed([LIVE, APP_SERVER, SPEC], 180) if guard() else 2
    if a == ["live-selftest"]:
        return subprocess.run([sys.executable, LIVE, "--selftest", SPEC]).returncode
    if a == ["probe"]:
        return probe()
    if a == ["who"]:
        return who()
    if a == ["route"]:
        return route()
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
