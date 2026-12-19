"""DV-1827: 화면의 client_error network를 낱개·60초 묶음·버전·쓴 양·회선 끊김으로 나눠 센다(moonlet.db 읽기 전용). dvops.py net-errors가 부른다.

묶음 = 요약(usage_rollup BURST_GAP)과 같은 60초 규칙, 기기마다. 회선 판정은 묶음의 첫 오류부터 마지막 오류 +5초까지의 net_route probe로:
 모두0 = 네 경로가 모두 0인 probe 묶음이 있음 · 닿음 = 어느 경로든 200인 probe만 있음 · 없음 = probe 기록 없음.
 '경로 바꿈' = 첫 오류 ±3초 안에 switch 줄이 있음(판정과 별개로 센다)."""
import re
import sqlite3
import subprocess
from collections import Counter
from datetime import datetime, timedelta

DB = "file:/Users/stella/srv/moonlet/data/moonlet.db?mode=ro"
K = "datetime(at,'+9 hours') || substr(strftime('%f', at), 3)"


def t(s):
    return datetime.strptime(s, "%Y-%m-%d %H:%M:%S.%f")


def bursts(rows):
    """[(시각, 기기, 버전, 화면)] → 기기마다 60초 안으로 이어진 묶음."""
    out, last = [], {}
    for r in sorted(rows):
        b = last.get(r[1])
        if b and r[0] - b[-1][0] <= timedelta(seconds=60):
            b.append(r)
        else:
            last[r[1]] = b = [r]
            out.append(b)
    return out


def main(from_day, to_day, *targets):
    db = sqlite3.connect(DB, uri=True)
    rng = (f"{from_day} 00:00:00", f"{to_day} 23:59:59.999")
    w = f"{K} between ? and ?"
    marks = ",".join("?" * len(targets))
    errs = [(t(a), d or "-", v, g, p) for a, d, v, g, p in db.execute(
        f"select {K}, substr(device_id,1,8), app_version, target, platform from usage_events where name='client_error' and detail='network' and {w}", rng)]
    mine, other = [e for e in errs if e[3] in targets], [e for e in errs if e[3] not in targets]
    probes = {}  # 기기 → [(시각, {경로: status})] (한 번의 확인은 0.5초 안 줄들)
    for a, d, g, s in db.execute(f"select {K}, substr(device_id,1,8), target, status from usage_events where name='net_route' and detail='probe' and {w} order by at", rng):
        ps = probes.setdefault(d, [])
        if ps and t(a) - ps[-1][0] < timedelta(seconds=0.5) and g not in ps[-1][1]:
            ps[-1][1][g] = s
        else:
            ps.append((t(a), {g: s}))
    switches = {}
    for a, d in db.execute(f"select {K}, substr(device_id,1,8) from usage_events where name='net_route' and detail='switch' and {w}", rng):
        switches.setdefault(d, []).append(t(a))

    pulls = []  # 배포 클론 pull = 곧바로 서버 재시작
    log = subprocess.run(["git", "-C", "/Users/stella/srv/moonlet/app", "reflog", "--date=format-local:%Y-%m-%d %H:%M:%S", "--format=%gd|%gs"],
                         capture_output=True, text=True).stdout
    for line in log.splitlines():
        m = re.search(r"@\{(\d{4}-\d\d-\d\d \d\d:\d\d:\d\d)\}\|(pull|merge|checkout|reset)", line)
        if m:
            pulls.append(datetime.strptime(m[1], "%Y-%m-%d %H:%M:%S"))
    print("reflog 첫 시각:", min(pulls, default=None), "줄", len(pulls))
    print("== 묶음 하나씩(첫 오류 · 낱개 수 · 길이 초 · 기기 · 버전 · 화면 · 회선 · 경로 바꿈 · 재시작 뒤 초(120 안) · 첫 오류 뒤 5초 안 probe) ==")
    verdict = Counter()
    for b in bursts(mine):
        dev, lo, hi = b[0][1], b[0][0], b[-1][0] + timedelta(seconds=5)
        seen = [p for at, p in probes.get(dev, []) if lo - timedelta(seconds=0.5) <= at <= hi]
        first = [p for at, p in probes.get(dev, []) if lo - timedelta(seconds=0.5) <= at <= lo + timedelta(seconds=5)]
        down = any(len(p) >= 4 and not any(v == 200 for v in p.values()) for p in seen)
        state = "모두0" if down else "닿음" if any(v == 200 for p in seen for v in p.values()) else "일부0" if seen else "없음"
        sw = any(abs((s - lo).total_seconds()) <= 3 for s in switches.get(dev, []))
        verdict[state] += 1
        verdict["(경로 바꿈)"] += sw
        ago = [int((lo - p).total_seconds()) for p in pulls if 0 <= (lo - p).total_seconds() <= 120]
        near = f"재시작 {min(ago)}s" if ago else "-"
        verdict["(재시작 120초 안)"] += bool(ago)
        print(lo.strftime("%m-%d %H:%M:%S"), len(b), int((b[-1][0] - lo).total_seconds()), dev, f"v{b[0][2]}", "/".join(sorted({x[3] for x in b})),
              state, "바꿈" if sw else "-", near, first or "-")
    print("회선 판정(묶음 수):", dict(verdict))

    print("== 날짜 · 플랫폼 · 버전: 낱개 ==")
    for k, n in sorted(Counter((e[0].date().isoformat(), e[4], e[1], e[2] or 0) for e in mine).items()):
        print(*k, n)
    print("== 날짜별: 낱개 · 묶음 · 다른 화면 network 낱개·묶음 · 화면 요청(native) · send · 머문 분 · 열기(screen_time 줄) · 네 경로 모두 0인 확인(전체 · 그 화면에 머무는 동안) ==")
    stays = {}
    for a, d, ms in db.execute(f"select {K}, substr(device_id,1,8), ms from usage_events where name='screen_time' and target in ({marks}) and {w}", (*targets, *rng)):
        stays.setdefault(d, []).append((t(a) - timedelta(milliseconds=ms or 0), t(a)))
    day = datetime.strptime(from_day, "%Y-%m-%d")
    while day.strftime("%Y-%m-%d") <= to_day:
        d = day.strftime("%Y-%m-%d")
        one = lambda q, *x: db.execute(q + f" and substr({K},1,10)=?", (*x, d)).fetchone()[0] or 0
        mob = "platform='android'"
        req = one(f"select count(*) from usage_events where source='server' and name='screen' and detail='native' and target in ({marks}) and {mob}", *targets)
        snd = one(f"select count(*) from usage_events where source='server' and name='action' and detail='send' and target in ({marks}) and {mob}", *targets)
        st = [(x, y) for dev in stays for x, y in stays[dev] if y.date() == day.date()]
        allz = [(dev, at) for dev in probes for at, p in probes[dev] if at.date() == day.date() and len(p) >= 4 and not any(v == 200 for v in p.values())]
        inside = sum(any(x <= at <= y for x, y in stays.get(dev, [])) for dev, at in allz)
        m, o = [e for e in mine if e[0].date() == day.date()], [e for e in other if e[0].date() == day.date()]
        print(d, "|", len(m), len(bursts(m)), "|", len(o), len(bursts(o)), "|", req, snd, round(sum((y - x).total_seconds() for x, y in st) / 60), len(st), "|", len(allz), inside)
        day += timedelta(days=1)
    print("== 화면 요청·동작을 보낸 앱(날짜 · 플랫폼 · 기기 · 버전 · 화면 · 수) ==")
    for r in db.execute(f"select substr({K},1,10) d, platform, substr(device_id,1,8) x, app_version, target, count(*) from usage_events where source='server' "
                        f"and name in ('screen','action') and target in ({marks}) and {w} group by 1,2,3,4,5 order by 1,2,3,4", (*targets, *rng)):
        print(*r)
    print("== 앱이 서버로 요청을 보낸 첫 시각(기기 · 플랫폼 · 버전 90 이상) ==")
    for r in db.execute(f"select substr(device_id,1,8) x, platform, app_version, min({K}) from usage_events where source='server' and app_version is not null "
                        f"and {w} group by 1,2,3 order by 4", rng):
        if (r[1] == "android" and r[2] >= 86) or r[1] == "desktop":
            print(*r)
    return 0
