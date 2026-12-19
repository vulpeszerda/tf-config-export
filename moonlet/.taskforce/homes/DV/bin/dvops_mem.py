"""운영 맥 메모리를 누가 쓰는지 재기 — DV-1083(issue #684 남은 일, 읽기 전용).

  mem cold-warm    — 끝난 빌드를 새 daemon 시작/살던 daemon으로 나눠 같은 인자끼리 빌드 시간 중앙값(daemon idle을 줄일 때 대가 재기)
  mem after <저장 JSON> <최대초> — 빌드가 다 빌 때까지 기다려 build clean → 다시 잼(전후 비교의 '후'). tf await로 맡긴다
  mem chain <pid...> — 그 프로세스의 조상 사슬(pid·footprint·시작·명령줄)
  mem cleanup [--go] <pid> '<시작 시각>' — DV-1096(UP-251 승인): 그 claude 세션 + 부모 없는 uvx chroma-mcp·자손만 끄기(--go 없으면 대상만)
  mem [저장 JSON]  — RAM·스왑·vm_stat·memory_pressure, 프로세스별 footprint(top MEM, 압축·스왑된 몫 포함)를 묶음별 합계로.
                     묶음: 조상 프로세스의 명령줄로 가른다(Gradle·Kotlin daemon은 따로, 띄운 java·시작 시각 함께).
                     RSS(ps)는 스왑된 몫을 빼서 작게 나오므로 합계는 top의 MEM(phys_footprint)으로 한다.
"""
import contextlib
import json
import os
import re
import subprocess
import sys
import time


def sh(*cmd):
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=60, env={**os.environ, "LC_ALL": "C"})
        return p.stdout
    except (OSError, subprocess.TimeoutExpired):
        return ""


def mb(s):
    m = re.match(r"([\d.]+)([BKMGT]?)", s)
    if not m:
        return 0.0
    v = float(m.group(1))
    return v * {"B": 1 / 2**20, "K": 1 / 1024, "M": 1, "G": 1024, "T": 2**20, "": 1 / 2**20}[m.group(2)]


def procs():
    ps = {}
    for line in sh("ps", "-axww", "-o", "pid=,ppid=,rss=,lstart=,args=").splitlines():
        f = line.split(None, 8)
        if len(f) < 9:
            continue
        ps[int(f[0])] = {"ppid": int(f[1]), "rss": int(f[2]) / 1024, "start": " ".join(f[3:8]), "args": f[8]}
    # top MEM = phys_footprint(압축·스왑 포함), CMPRS = 압축된 몫
    for line in sh("top", "-l", "1", "-o", "mem", "-n", "100000", "-stats", "pid,mem,cmprs").splitlines():
        f = line.split()
        if len(f) == 3 and f[0].isdigit() and int(f[0]) in ps:
            ps[int(f[0])]["mem"] = mb(f[1].rstrip("+-"))
            ps[int(f[0])]["cmprs"] = mb(f[2].rstrip("+-"))
    return ps


def group(pid, ps):
    a = ps[pid]["args"]
    if "GradleDaemon" in a or "GradleWrapperMain" in a or "gradle-launcher" in a or "-Dorg.gradle." in a[:300]:
        return "Gradle"
    if "KotlinCompileDaemon" in a or "kotlin-daemon" in a:
        return "Kotlin daemon"
    # 맨 위 조상(launchd 바로 밑)의 실행 경로로 가른다 — claude -p 프롬프트 글에 든 낱말에 속지 않게 앞 300자만
    chain, p = [], pid
    while p in ps and p > 1 and len(chain) < 40:
        chain.append(ps[p]["args"][:300])
        p = ps[p]["ppid"]
    root = chain[-1] if chain else ""
    agent = any(re.match(r"\S*/?(claude|codex|grok|opencode|node)\b", c) for c in chain[:-1])
    if "ccengine" in root:
        return "그리핀 세션이 띄운 것" if agent else "그리핀 엔진"
    if "moonlet_server" in root or "uvicorn" in root or "/srv/moonlet/" in root:
        return "Moonlet 서버"
    if "/workspace/moonlet/" in root:
        return "moonlet tf(claude 등)" if agent or re.match(r"\S*claude\b", chain[0]) else "moonlet tf(엔진·그 밖)"
    if "/workspace/tftf" in root or "taskforce" in root:
        return "다른 tf(tftf 등)"
    return "tf 밖"


def chains(pids):
    ps = procs()
    for pid in pids:
        p = os.getppid() if pid == "self" else int(pid)
        print(f"{pid} [{group(p, ps) if p in ps else '없음'}]")
        while p in ps and p > 1:
            q = ps[p]
            print(f"  {p:6d} ppid {q['ppid']:6d} {q.get('mem', 0):7.0f}MB {q['start']}  {q['args'][:140]}")
            p = q["ppid"]
    return 0


def cold_warm():
    """끝난 빌드(work/build-run/*.done.json)를 새 daemon으로 시작한 것(로그에 'Starting a Gradle Daemon')과
    살아 있던 daemon을 쓴 것으로 나눠, 같은 gradle 인자끼리 빌드 시간 중앙값을 비교한다."""
    import glob
    import statistics
    rows = {}
    for j in glob.glob("/Users/stella/workspace/moonlet/.taskforce/homes/DV/work/build-run/*.done.json"):
        try:
            with open(j) as f:
                st = json.load(f)
            with open(j[:-5] + ".log", errors="replace") as f:
                cold = "Starting a Gradle Daemon" in f.read()
        except (OSError, ValueError):
            continue
        if st.get("rc") != 0 or "slot_at" not in st or "ended" not in st:
            continue
        key = " ".join(x for x in st.get("args", []) if x != "-q") if st.get("kind") == "gradle" else f"snap {st.get('args')}"
        rows.setdefault(key, {True: [], False: []})[cold].append(st["ended"] - st["slot_at"])
    allc, allw = [], []
    for k, v in sorted(rows.items(), key=lambda x: -len(x[1][True]) - len(x[1][False])):
        if v[True] and v[False]:
            c, w = statistics.median(v[True]), statistics.median(v[False])
            allc += v[True]
            allw += v[False]
            print(f"  새 daemon {len(v[True]):3d}건 중앙 {c:5.0f}초 · 살던 daemon {len(v[False]):3d}건 중앙 {w:5.0f}초  {k[:80]}")
    if allc and allw:
        print(f"같은 인자가 양쪽에 있는 것 전체: 새 daemon {len(allc)}건 중앙 {statistics.median(allc):.0f}초 · "
              f"살던 daemon {len(allw)}건 중앙 {statistics.median(allw):.0f}초")
    return 0


def after(out, limit):
    """빌드 자리가 다 비고 gradle 클라이언트가 없을 때까지(최대 limit초) 기다려 build clean(남은 IDLE daemon·Kotlin daemon 내림)
    → 30초 뒤 mem을 다시 재서 out에 저장. 0 잼 · 1 시간 안에 안 빔(그때 값으로 재고 저장)."""
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import dvops_build
    end = time.time() + int(limit)
    while time.time() < end:
        busy = any(map(dvops_build._held, dvops_build._slot_files())) or any(k == "gradle-client" for *_, k in dvops_build._procs())
        if not busy:
            break
        time.sleep(30)
    else:
        print(f"{limit}초 안에 빌드가 안 비어 그대로 잰다")
        main([out])
        return 1
    dvops_build.clean()
    time.sleep(30)
    return main([out])


def cleanup(a):
    """DV-1096(UP-251 집주인 승인): 정해 둔 claude 세션 하나 + 부모 없는(PPID 1) uvx chroma-mcp와 그 자손만 끈다.
    a = [--go] <pid> <시작 시각 'Tue Jul 14 21:13:55 2026'>. --go 없으면 대상만 찍는다(dry-run).
    pid는 명령줄이 claude로 시작하고 시작 시각이 같을 때만. SIGTERM → 20초 → 남은 것만 SIGKILL(시작 시각이 같을 때만)."""
    import signal
    go = a[:1] == ["--go"]
    a = a[1:] if go else a
    pid, start = int(a[0]), a[1]
    ps = procs()
    tgt = {}
    p = ps.get(pid)
    if p and re.match(r"\S*claude\b", p["args"]) and p["start"] == start:
        tgt[pid] = p
    else:
        print(f"pid {pid}: 맞지 않아 건드리지 않음 — {p['start'] + '  ' + p['args'][:100] if p else '없음'}")
    roots = [q for q, x in ps.items() if x["ppid"] == 1 and " uvx " in x["args"][:60] and "chroma-mcp" in x["args"]]

    def desc(r):
        out = [r]
        for q, x in ps.items():
            if x["ppid"] == r:
                out += desc(q)
        return out
    for r in roots:
        for q in desc(r):
            tgt[q] = ps[q]
    print(f"대상 {len(tgt)}개(chroma-mcp 뿌리 {len(roots)}개) · footprint 합 {sum(x.get('mem', 0) for x in tgt.values()) / 1024:.2f}GB")
    for q, x in sorted(tgt.items()):
        print(f"  {q:6d} ppid {x['ppid']:6d} {x.get('mem', 0):7.0f}MB {x['start']}  {x['args'][:90]}")
    if not go:
        return 0
    for q in tgt:
        with contextlib.suppress(OSError):
            os.kill(q, signal.SIGTERM)
    time.sleep(20)
    now = procs()
    left = [q for q in tgt if q in now and now[q]["start"] == tgt[q]["start"]]
    print(f"SIGTERM 20초 뒤 남은 것 {len(left)}개: {left[:20]}")
    for q in left:
        with contextlib.suppress(OSError):
            os.kill(q, signal.SIGKILL)
    if left:
        time.sleep(3)
        now = procs()
        left = [q for q in left if q in now and now[q]["start"] == tgt[q]["start"]]
        print(f"SIGKILL 뒤 남은 것 {len(left)}개: {left}")
    return 1 if left else 0


def main(a):
    if a[:1] == ["cleanup"]:
        return cleanup(a[1:])
    if a[:1] == ["chain"]:
        return chains(a[1:])
    if a[:1] == ["after"] and len(a) == 3:
        return after(a[1], a[2])
    if a == ["cold-warm"]:
        return cold_warm()
    ram = int(sh("sysctl", "-n", "hw.memsize").strip() or 0) / 2**30
    swap = sh("sysctl", "-n", "vm.swapusage").strip()
    vm = sh("vm_stat")
    page = int(re.search(r"page size of (\d+)", vm).group(1)) if "page size" in vm else 16384
    v = {k.strip(): int(n) * page / 2**20 for k, n in re.findall(r"^(.+?):\s+(\d+)\.", vm, re.M)}
    pres = [l for l in sh("memory_pressure").splitlines() if "free percentage" in l or "level" in l.lower()]
    print(f"RAM {ram:.0f}GB · 스왑 {swap}")
    for k in ("Pages free", "Pages active", "Pages inactive", "Pages speculative", "Pages wired down",
              "Pages occupied by compressor", "Pages stored in compressor", "File-backed pages", "Anonymous pages"):
        if k in v:
            print(f"  {k:32s} {v[k]:9.0f}MB")
    print("  " + " · ".join(p.strip() for p in pres))
    print("  load " + sh("sysctl", "-n", "vm.loadavg").strip())

    ps = procs()
    g = {}
    for pid, p in ps.items():
        k = group(pid, ps)
        e = g.setdefault(k, [0, 0.0, 0.0, 0.0])
        e[0] += 1
        e[1] += p.get("mem", 0)
        e[2] += p.get("cmprs", 0)
        e[3] += p["rss"]
    tot = sum(e[1] for e in g.values())
    print(f"\n묶음별(footprint 합 {tot / 1024:.1f}GB) — 수 · footprint · 그중 압축/스왑 · RSS(지금 RAM에 있는 몫)")
    for k, e in sorted(g.items(), key=lambda x: -x[1][1]):
        print(f"  {k:24s} {e[0]:4d}개 {e[1] / 1024:6.2f}GB  압축 {e[2] / 1024:6.2f}GB  RSS {e[3] / 1024:6.2f}GB")

    sub = {}
    for pid, p in ps.items():
        if group(pid, ps) != "tf 밖":
            continue
        a0 = p["args"]
        m = re.search(r"/([^/]+)\.app/", a0)
        name = m.group(1) if m else ("claude CLI(터미널)" if re.match(r"\S*claude\b", a0) else os.path.basename(a0.split()[0]) if a0 else "?")
        if name in ("python", "uv", "Python") or name.startswith("python"):
            r = pid
            while ps.get(r, {}).get("ppid", 1) > 1 and ps[r]["ppid"] in ps:
                r = ps[r]["ppid"]
            name = f"python·uv ← {ps[r]['args'][:60]}"
        e = sub.setdefault(name, [0, 0.0, 0.0, pid])
        e[0] += 1
        e[1] += p.get("mem", 0)
        e[2] += p.get("cmprs", 0)
    print("\ntf 밖 세부(앱별 상위 12)")
    for k, e in sorted(sub.items(), key=lambda x: -x[1][1])[:16]:
        print(f"  {k[:72]:72s} {e[0]:4d}개 {e[1] / 1024:6.2f}GB  압축 {e[2] / 1024:6.2f}GB  (예 pid {e[3]})")

    orph = {}
    for pid, p in ps.items():
        if p["ppid"] == 1 and " uvx " in p["args"][:60]:
            f = p["start"].split()
            day = f"{f[4]}-{f[1]}-{int(f[2]):02d}"
            tree = [q for q, x in ps.items() if x["ppid"] == pid]
            m = sum(ps[q].get("mem", 0) for q in tree) + p.get("mem", 0)
            e = orph.setdefault(day, [0, 0.0])
            e[0] += 1
            e[1] += m
    if orph:
        print("\n부모 없는 uvx(MCP 서버 등) 띄운 날별 — 수 · 자식 포함 footprint")
        for d, e in sorted(orph.items(), key=lambda x: time.strptime(x[0], "%Y-%b-%d")):
            print(f"  {d}  {e[0]:3d}개 {e[1] / 1024:5.2f}GB")

    print("\n상위 30(footprint 순)")
    top = sorted(ps.items(), key=lambda x: -x[1].get("mem", 0))[:30]
    for pid, p in top:
        print(f"  {pid:6d} {p.get('mem', 0):7.0f}MB 압축 {p.get('cmprs', 0):6.0f}MB RSS {p['rss']:6.0f}MB "
              f"[{group(pid, ps)}] {p['start']}  {p['args'][:110]}")

    print("\nGradle·Kotlin daemon(띄운 java · 시작 시각)")
    for pid, p in sorted(ps.items(), key=lambda x: x[1]["start"]):
        if group(pid, ps) in ("Gradle", "Kotlin daemon"):
            java = p["args"].split()[0]
            xmx = " ".join(re.findall(r"-Xmx\S+", p["args"]))
            ver = re.search(r"gradle-(?:launcher|daemon-main)-([\d.]+)", p["args"])
            print(f"  {pid:6d} {p.get('mem', 0):6.0f}MB {group(pid, ps):13s} {p['start']}  {xmx} "
                  f"gradle {ver.group(1) if ver else '-'}  {java[:90]}")

    if a:
        with open(a[0], "w") as f:
            json.dump({"at": time.time(), "ram_gb": ram, "swap": swap, "vm_mb": v, "groups": g}, f, ensure_ascii=False)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
