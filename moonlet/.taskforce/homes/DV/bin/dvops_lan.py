"""DV-486(AR-36, UP-203): 집 Wi-Fi 직접 연결 — 맥미니 Caddy(LAN 프록시) 설치·확인·되돌리기, DNS A 기록, 속도 재기.

`python3 bin/dvops.py lan <하위 명령>`으로 부른다. 토큰 파일 내용은 출력하지 않는다(프로세스 안에서 API 호출에만 쓴다).
  token-check                 — ~/srv/moonlet/secrets/cloudflare-dns.token 있는지·권한·크기만(내용 안 읽음). 0 있음·0600 · 1 문제
  caddy-get                   — caddyserver.com 공식 빌드(cloudflare DNS 플러그인 포함판)를 ~/srv/moonlet/caddy/caddy로 받기 → version·list-modules
  validate [Caddyfile] [plist] — caddy adapt + plutil -lint(기본: 배포 클론의 ops 파일)
  install                     — 배포 클론의 ops plist를 LaunchAgents로 복사 → bootstrap → 로그 끝 40줄
  restart                     — Caddyfile만 바뀌었을 때 kickstart -k → 20초 뒤 status(DV-599)
  status                      — launchctl 상태 + 로그 끝 40줄(읽기 전용)
  bootout                     — LAN 프록시 내림(되돌리기)
  dns-get                     — lan.moonlet.stella-forge.com의 Cloudflare DNS 기록(이름·종류·값·proxied)
  dns-set <IP>                — 그 이름의 A 기록 하나를 만들거나 IP만 바꾼다(proxied=false). 다른 이름은 안 건드림
  dns-del                     — 그 이름의 A 기록을 지운다(되돌리기)
  dns-check                   — 1.1.1.1·KT 168.126.63.1·공유기 192.168.0.1에서 그 이름이 가리키는 IP
  check [IP]                  — curl --resolve로 https://lan…:8443/health 응답과 인증서 발급자(IP 기본 172.30.1.58)
  bench [IP] [횟수=10]        — LAN·Cloudflare /health 왕복 각 N번 중간값 + /download/desktop 받기 시간·속도
  body-limit [IP] [넘는MiB=101] [아래MiB=1] — LAN 본문 상한(100MB): 아래는 413 아님, 넘으면 413인지(issue #830, DV-1747)
"""
import json
import os
import shutil
import stat
import statistics
import subprocess
import sys
import time
import urllib.request

SRV = "/Users/stella/srv/moonlet"
TOKEN = f"{SRV}/secrets/cloudflare-dns.token"
CADDY_DIR = f"{SRV}/caddy"
CADDY = f"{CADDY_DIR}/caddy"
LABEL = "com.stellaforge.moonlet.lanproxy"
PLIST_SRC = f"{SRV}/app/ops/{LABEL}.plist"
PLIST_DST = f"/Users/stella/Library/LaunchAgents/{LABEL}.plist"
LOG = "/Users/stella/Library/Logs/moonlet-lanproxy.log"
NAME = "lan.moonlet.stella-forge.com"  # DV-599: `lan --name lan-a.moonlet.stella-forge.com <하위 명령>`으로 바꾼다(공유기 A 쪽)
ZONE = "stella-forge.com"
LAN = f"https://{NAME}:8443"
PUBLIC = "https://moonlet.stella-forge.com"
DEFAULT_IP = "172.30.1.58"
CADDY_URL = "https://caddyserver.com/api/download?os=darwin&arch=arm64&p=github.com%2Fcaddy-dns%2Fcloudflare"


def run(*cmd):
    p = subprocess.run(cmd, capture_output=True, text=True)
    return p.returncode, (p.stdout + p.stderr).strip()


def tail(path, n=40):
    if not os.path.exists(path):
        return "(로그 없음)"
    with open(path, errors="replace") as f:
        return "".join(f.readlines()[-n:])


def token_check():
    if not os.path.isfile(TOKEN):
        d = os.path.dirname(TOKEN)
        print(f"없음: {TOKEN}\n{d} 안의 이름(내용 안 읽음): {sorted(os.listdir(d))}")
        return 1
    st = os.stat(TOKEN)
    perm = oct(stat.S_IMODE(st.st_mode))
    print(f"있음: {TOKEN} 권한 {perm} 크기 {st.st_size}B")
    return 0 if perm == "0o600" and st.st_size > 0 else 1


def caddy_get():
    os.makedirs(f"{CADDY_DIR}/data", exist_ok=True)
    tmp = f"{CADDY}.new"
    code, out = run("curl", "-fsSL", "--max-time", "300", "-o", tmp, CADDY_URL)
    if code != 0:
        print(f"내려받기 실패(종료 {code}): {out}")
        return 1
    os.chmod(tmp, 0o755)
    os.replace(tmp, CADDY)
    print(f"받음: {CADDY} {os.path.getsize(CADDY)}B")
    print(run(CADDY, "version")[1])
    mods = [m for m in run(CADDY, "list-modules")[1].splitlines() if "cloudflare" in m]
    print("cloudflare 모듈: " + (", ".join(mods) or "없음"))
    return 0 if mods else 1


def validate(caddyfile=f"{SRV}/app/ops/caddy/Caddyfile", plist=PLIST_SRC):
    code, out = run(CADDY, "adapt", "--config", caddyfile, "--adapter", "caddyfile")
    print(f"caddy adapt 종료 {code}: " + (out[-1500:] if code else "ok"))
    code2, out2 = run("plutil", "-lint", plist)
    print(out2)
    return 0 if code == 0 and code2 == 0 else 1


def status():
    code, out = run("launchctl", "print", f"gui/501/{LABEL}")
    keep = [l.strip() for l in out.splitlines() if l.strip().startswith(("state", "pid", "last exit code"))]
    print(f"launchctl 종료 {code}: " + " | ".join(keep))
    print("## 로그 끝\n" + tail(LOG))
    return 0 if code == 0 else 1


def install():
    os.makedirs(os.path.dirname(PLIST_DST), exist_ok=True)
    shutil.copyfile(PLIST_SRC, PLIST_DST)
    run("launchctl", "bootout", f"gui/501/{LABEL}")
    code, out = run("launchctl", "bootstrap", "gui/501", PLIST_DST)
    if code != 0 and "already" not in out.lower():
        print(f"bootstrap 실패(종료 {code}): {out}")
        return 1
    run("launchctl", "enable", f"gui/501/{LABEL}")
    time.sleep(20)
    return status()


def restart():
    """DV-599: Caddyfile만 바뀌었을 때 — kickstart -k 뒤 20초 기다려 status."""
    code, out = run("launchctl", "kickstart", "-k", f"gui/501/{LABEL}")
    print(out or f"kickstart 종료 {code}")
    time.sleep(20)
    return status() if code == 0 else 1


def bootout():
    code, out = run("launchctl", "bootout", f"gui/501/{LABEL}")
    print(out or f"내림(종료 {code})")
    return 0


def _cf(method, path, body=None):
    with open(TOKEN) as f:
        tok = f.read().strip()
    req = urllib.request.Request(f"https://api.cloudflare.com/client/v4{path}", method=method,
                                 data=json.dumps(body).encode() if body is not None else None,
                                 headers={"Authorization": f"Bearer {tok}", "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        return json.loads(e.read() or b"{}") or {"success": False, "errors": [str(e)]}


def _zone():
    r = _cf("GET", f"/zones?name={ZONE}")
    if not r.get("success") or not r.get("result"):
        raise RuntimeError(f"zone 조회 실패: {r.get('errors')}")
    return r["result"][0]["id"]


def _records(zid):
    r = _cf("GET", f"/zones/{zid}/dns_records?name={NAME}")
    if not r.get("success"):
        raise RuntimeError(f"기록 조회 실패: {r.get('errors')}")
    return r["result"]


def _show(recs):
    for x in recs:
        print(f"{x['name']} {x['type']} {x['content']} proxied={x.get('proxied')} ttl={x.get('ttl')}")
    if not recs:
        print(f"{NAME}: 기록 없음")


def dns_get():
    _show(_records(_zone()))
    return 0


def dns_set(ip):
    zid = _zone()
    a = [x for x in _records(zid) if x["type"] == "A"]
    body = {"type": "A", "name": NAME, "content": ip, "proxied": False, "ttl": 300,
            "comment": "Moonlet LAN 직접 연결(AR-36, UP-203)"}
    r = _cf("PUT", f"/zones/{zid}/dns_records/{a[0]['id']}", body) if a else _cf("POST", f"/zones/{zid}/dns_records", body)
    if not r.get("success"):
        print(f"실패: {r.get('errors')}")
        return 1
    _show(_records(zid))
    return 0


def dns_del():
    zid = _zone()
    for x in _records(zid):
        if x["type"] == "A":
            r = _cf("DELETE", f"/zones/{zid}/dns_records/{x['id']}")
            print(f"지움 {x['content']}: {r.get('success')} {r.get('errors') or ''}")
    _show(_records(zid))
    return 0


def _resolve(ip):
    return ["--resolve", f"{NAME}:8443:{ip}"]


def arp_172():
    """맥미니 ARP 표에서 172.30.1.x(Caddy LAN 쪽 공유기) 호스트만, 되는 대로 mDNS 이름도(DV-526, 다른 기기가 그 Wi-Fi에 있는지)."""
    code, out = run("arp", "-a")
    lines = [l for l in out.splitlines() if "172.30.1." in l]
    for l in lines:
        ip = l.split("(")[1].split(")")[0]
        _, name = run("dscacheutil", "-q", "host", "-a", "ip_address", ip)
        print(l)
        print("  mDNS: " + (name.replace("\n", " ") or "(없음)"))
    if not lines:
        print("172.30.1.x 호스트 없음")
    return 0


def dns_check():
    for label, server in (("Cloudflare", "1.1.1.1"), ("KT", "168.126.63.1"), ("공유기", "192.168.0.1")):
        code, out = run("dig", "+short", NAME, f"@{server}")
        print(f"{label}({server}): {out or '(없음)'}")
    return 0


def check(ip=DEFAULT_IP):
    code, out = run("curl", "-sS", "--max-time", "10", *_resolve(ip), f"{LAN}/health")
    print(f"LAN /health({ip}) 종료 {code}: {out}")
    p = subprocess.run(["openssl", "s_client", "-connect", f"{ip}:8443", "-servername", NAME],
                       input="", capture_output=True, text=True, timeout=20)
    cert = subprocess.run(["openssl", "x509", "-noout", "-issuer", "-subject", "-dates"],
                          input=p.stdout, capture_output=True, text=True)
    print("인증서: " + (cert.stdout.strip() or cert.stderr.strip()))
    code2, dig = run("dig", "+short", NAME, "@1.1.1.1")
    print(f"공개 DNS {NAME} → {dig or '(없음)'}")
    return 0 if code == 0 and '"ok"' in out else 1


def _times(url, extra, n):
    ts = []
    for _ in range(n):
        code, out = run("curl", "-s", "-o", "/dev/null", "--max-time", "15", "-w", "%{http_code} %{time_total}", *extra, url)
        parts = out.split()
        if code == 0 and parts and parts[0] == "200":
            ts.append(float(parts[1]) * 1000)
    return ts


def _dl(url, extra):
    fmt = "%{http_code} %{time_total} %{size_download} %{speed_download}"
    code, out = run("curl", "-s", "-o", "/dev/null", "--max-time", "600", "-w", fmt, *extra, url)
    p = out.split()
    if len(p) < 4:
        return f"실패(종료 {code}): {out}"
    return f"http {p[0]} · {float(p[1]):.1f}초 · {int(float(p[2])) / 1e6:.1f}MB · {float(p[3]) / 1e6:.2f}MB/s"


def bench(ip=DEFAULT_IP, n="10"):
    n = int(n)
    for label, url, extra in (("LAN", LAN, _resolve(ip)), ("Cloudflare", PUBLIC, [])):
        ts = _times(f"{url}/health", extra, n)
        med = f"{statistics.median(ts):.0f}ms" if ts else "없음"
        print(f"{label} /health {len(ts)}/{n} 성공 · 중간값 {med} · 값 {[round(t) for t in ts]}")
    for label, url, extra in (("LAN", LAN, _resolve(ip)), ("Cloudflare", PUBLIC, [])):
        print(f"{label} /download/desktop: {_dl(f'{url}/download/desktop', extra)}")
    return 0


def body_limit(ip=DEFAULT_IP, over_mb="101", under_mb="1"):
    """DV-1747(issue #830): LAN 경로 본문 상한. 상한 아래 본문은 서버까지 가고(413 아님), 넘으면 Caddy가 413."""
    import tempfile
    rc = 0
    for label, mb, want_413 in (("상한 아래", under_mb, False), ("상한 넘음", over_mb, True)):
        with tempfile.NamedTemporaryFile(prefix="dv-body-", suffix=".bin") as f:
            f.truncate(int(float(mb) * 1024 * 1024))
            f.flush()
            code, out = run("curl", "-s", "-o", "/dev/null", "--max-time", "120", "-H", "Content-Type: application/octet-stream",
                            "-w", "%{http_code} %{time_total} %{size_upload}", *_resolve(ip),
                            "--data-binary", f"@{f.name}", f"{LAN}/health")
        p = out.split()
        status = p[0] if p else "?"
        up = f"{int(float(p[2])) / 1e6:.1f}MB 보냄" if len(p) > 2 else ""
        ok = (status == "413") == want_413 and status not in ("?", "000")
        print(f"{label} {mb}MiB POST /health → http {status} · {p[1] if len(p) > 1 else '?'}초 · {up} · 종료 {code} · {'기대대로' if ok else '기대와 다름'}")
        rc |= 0 if ok else 1
    return rc


def main(a):
    cmds = {"body-limit": body_limit,"token-check": token_check, "caddy-get": caddy_get, "validate": validate, "install": install, "restart": restart, "status": status,
            "bootout": bootout, "dns-get": dns_get, "dns-set": dns_set, "dns-del": dns_del, "dns-check": dns_check,
            "check": check, "bench": bench, "arp-172": arp_172}
    if a[:1] == ["--name"] and len(a) > 1:
        global NAME, LAN
        NAME, LAN, a = a[1], f"https://{a[1]}:8443", a[2:]
    if a and a[0] in cmds:
        try:
            return cmds[a[0]](*a[1:])
        except (RuntimeError, OSError, TypeError) as ex:
            print(f"실패: {ex}")
            return 1
    print(__doc__)
    return 2
