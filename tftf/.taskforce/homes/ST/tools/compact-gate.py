"""정기 compact 사전 확인(agent.toml [gates] — tf issue #193·#203, ST-10. 형식은 AU의 tools/audit-gate.py를 따름).

지난 compact(claude가 돈 compact) 뒤 knowledge/가 안 바뀌었으면 정리할 것이 없다 → 종료 코드 0 → 엔진이 claude 없이 done.
그 밖(@timer가 아님, knowledge/ 바뀜, 지난 compact가 7일 넘음, 무엇이든 확실하지 않음)은 0이 아닌 코드 → claude가 평소대로 처리.
기준점 = knowledge/last-compact.md(claude가 compact를 돌 때마다 고침)를 마지막으로 바꾼 커밋. 커밋은 엔진이 실행 끝에
인스턴스 레포에 남긴다(ST-25 — 홈 자체 git을 쓰지 않음). git 명령은 cwd=홈에서 돌아 바깥 인스턴스 레포를 본다.
7일 = tf 설계 결정 D12(운영 정책 기본값)의 원래 compact 주기 — 바뀐 것이 없어도 그만큼 지나면 낡은 사실이 없는지 claude가 본다.
"""
import datetime, json, re, subprocess, sys

MARKER = "knowledge/last-compact.md"
MAX_DAYS = 7


def git(*args):
    return subprocess.run(["git", *args], capture_output=True, text=True, timeout=60, check=True).stdout.strip()


def main():
    t = json.load(sys.stdin)
    if t.get("from_addr") != "@timer":
        print(f"from_addr {t.get('from_addr')} — @timer가 아님(RULES.md: drop 대상)")
        return 1
    with open(MARKER, encoding="utf-8") as f:
        text = f.read()
    date = re.search(r"^date: (\d{4}-\d{2}-\d{2})$", text, re.M)
    ticket = re.search(r"^ticket: (\S+)$", text, re.M)
    if not date or not ticket:
        print(f"{MARKER}에서 date·ticket을 못 읽음")
        return 1
    last = f"{ticket.group(1)}, {date.group(1)}"
    if (datetime.date.today() - datetime.date.fromisoformat(date.group(1))).days >= MAX_DAYS:
        print(f"지난 compact({last})가 7일 넘음 — claude가 정리")
        return 1
    commit = git("log", "-1", "--format=%H", "--", MARKER)
    if not commit:
        print(f"{MARKER}가 아직 커밋되지 않음 — 기준점 없음")
        return 1
    changed = git("diff", "--name-only", commit, "--", "knowledge/")
    # homes/는 .gitignore에 걸려 있으므로 --exclude-standard 없이 새 파일을 본다
    untracked = git("ls-files", "--others", "--", "knowledge/")
    if changed or untracked:
        print(f"지난 compact({last}) 뒤 knowledge/ 바뀜: {(changed + chr(10) + untracked).split()}")
        return 1
    print(f"정리할 것 없음 — 지난 compact({last}, 커밋 {commit[:7]}) 뒤 knowledge/가 바뀌지 않았다. "
          "tools/compact-gate.py가 확인, claude 실행 없음.")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as ex:  # 무엇이든 실패하면 claude가 평소대로
        print(f"사전 확인 실패: {ex!r}")
        sys.exit(2)
