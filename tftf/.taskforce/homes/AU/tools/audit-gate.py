"""정기 audit 사전 확인 — 팩 gate + no-red-test 점검(AU-195, 사람 지시 tftf.LEADER-1329).

  python3 tools/audit-gate.py <팩 audit-gate.py 경로>     (agent.toml [gates] audit)

1. 지난 감사 시각 S 뒤 머지된 PR의 no-red-test를 센다(tools/no-red-test-scan.py).
2. no-red-test PR이 하나라도 있으면 팩 gate를 부르지 않고 1로 끝낸다 → claude가 감사하며 이유를 표본으로 본다.
   (팩 gate는 "새 근거 없음"이면 기록을 써 버린다 — 그러면 구간이 닫혀 이 PR을 다음 감사가 못 본다)
3. 없으면 팩 gate를 그대로 돌린다. 팩 gate가 기록을 썼으면 그 기록에 세 값(분모·분자)을 한 줄 덧붙인다.
세기가 실패하면 2 → claude가 평소대로(점검을 말없이 건너뛰지 않는다).
"""
import importlib.util, json, os, subprocess, sys


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def main():
    pack_path = sys.argv[1]
    raw = sys.stdin.read()
    t = json.loads(raw)
    pack = load(pack_path, "pack_audit_gate")
    scan = load(os.path.join(os.path.dirname(os.path.abspath(__file__)), "no-red-test-scan.py"), "nrt_scan")
    at = (t.get("data") or {}).get("scheduled_at") or ""

    def run_pack():
        g = subprocess.run([sys.executable, pack_path], input=raw, capture_output=True, text=True, timeout=240)
        print(g.stdout + g.stderr, end="")
        return g.returncode

    if t.get("from_addr") != "@timer" or not at:
        return run_pack()  # 팩 gate가 판정한다(타이머가 아님 → claude)
    since = pack.last_audit_time()
    if pack.datetime.fromisoformat(since).astimezone() >= pack.datetime.fromisoformat(at).astimezone():
        return run_pack()  # 밀린 타이머 — 뒤 감사가 덮은 구간
    r = scan.scan(since)
    if r["no_red_test"]:
        print(f"새 근거 있음(since {since}): no-red-test PR {[p['pr'] for p in r['prs']]} — "
              "팩 gate는 건너뜀, 사건 티켓·module.*·실패 실행은 직접 본다")
        print(scan.line(r))
        for p in r["prs"]:
            print(f"- {p['pr']} {p['merged_at'][:16]} {p['title']} | 이유: {p['reason']}")
        return 1
    code = run_pack()
    print(scan.line(r))
    rec = f"notes/audits/{at[:10]}-{t.get('id')}-periodic.md"
    if code == 0 and os.path.exists(rec):
        with open(rec, "a", encoding="utf-8") as f:
            f.write(scan.line(r) + "\n")
    return code


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as ex:  # 무엇이든 실패하면 claude가 평소대로
        print(f"사전 확인 실패: {ex!r}")
        sys.exit(2)
