"""sweep 사전 확인(agent.toml [gates] sweep, UX-408).

할 일 없는 정기 점검(sweep)을 claude 없이 끝내려고, sweep 스킬 2절 "고르기"의 기계 확인만 한다.
모두 "지난 sweep 때와 같음"이면 exit 0(claude 없이 done). 하나라도 다르거나 확인을 못 하면 exit 1과 이유를 찍는다
— 그러면 claude가 평소대로 sweep을 하고, 끝에 아래 "지금 값" 줄을 notes/sweep-last.json에 써 둔다.

보는 것:
1. notes/pending.json 대기 결정 0건
2. notes/reviewed.json: 비지 않은 rejudge 없음, 최상위 missed 비었음,
   화면마다 issues 중 rechecked에 없는 번호가 GitHub에서 닫혀 있지 않음
3. origin/main 커밋(tools/view-sync.py) = notes/sweep-last.json commit
4. 이용 요약 usage/latest.md 첫 줄의 기간 = notes/sweep-last.json usage
   (보류 건의 수치 조건은 이용 기간이 바뀔 때만 바뀐다. 요약은 하루 한 번 새로 나오니 claude는 적어도 하루 한 번 돈다.)
같은 티켓으로 두 번 불려도 결과가 같다(읽기와 view 클론 맞추기만 한다).
"""
import json
import pathlib
import re
import subprocess
import sys

HOME = pathlib.Path(__file__).resolve().parent.parent
NOTES = HOME / "notes"
LAST = NOTES / "sweep-last.json"
USAGE = pathlib.Path.home() / "srv" / "moonlet" / "data" / "usage" / "latest.md"
REPO = "vulpeszerda/moonlet"

reasons = []


def ints_under(node, key):
    """node 아래 어디든 key 목록에 든 정수(또는 '#123' 꼴)를 모은다."""
    out = set()
    if isinstance(node, dict):
        for k, v in node.items():
            if k == key and isinstance(v, list):
                for x in v:
                    m = re.search(r"\d+", str(x))
                    if m:
                        out.add(int(m.group()))
            else:
                out |= ints_under(v, key)
    elif isinstance(node, list):
        for v in node:
            out |= ints_under(v, key)
    return out


def has_nonempty(node, key):
    if isinstance(node, dict):
        return any((k == key and v) or has_nonempty(v, key) for k, v in node.items())
    if isinstance(node, list):
        return any(has_nonempty(v, key) for v in node)
    return False


# 1. 대기 결정
pending = json.loads((NOTES / "pending.json").read_text() or "{}")
if pending:
    reasons.append(f"대기 결정 {len(pending)}건(pending.json) — 열렸는지 tf show로 확인")

# 2. 점검 기록
reviewed = json.loads((NOTES / "reviewed.json").read_text())
if has_nonempty(reviewed, "rejudge"):
    reasons.append("rejudge 항목 있음")
if reviewed.get("missed"):
    reasons.append(f"missed {len(reviewed['missed'])}건")
unchecked = {}
for screen, entry in reviewed.items():
    if isinstance(entry, dict):
        left = ints_under(entry, "issues") - ints_under(entry, "rechecked")
        for n in left:
            unchecked[n] = screen
if unchecked:
    r = subprocess.run(
        ["gh", "issue", "list", "-R", REPO, "--state", "closed", "--limit", "2000", "--json", "number"],
        capture_output=True, text=True, timeout=120,
    )
    if r.returncode != 0:
        reasons.append(f"gh issue list 실패: {r.stderr.strip()[:200]}")
    else:
        closed = {i["number"] for i in json.loads(r.stdout)}
        hit = sorted(n for n in unchecked if n in closed)
        if hit:
            reasons.append("닫혔는데 다시 안 본 issue: " + ", ".join(f"#{n}({unchecked[n][:30]})" for n in hit))

# 3·4. 지금 값
r = subprocess.run([sys.executable, str(HOME / "tools" / "view-sync.py")], capture_output=True, text=True, timeout=200)
commit = r.stdout.strip().splitlines()[-1] if r.returncode == 0 and r.stdout.strip() else ""
if not commit:
    reasons.append(f"view-sync 실패: {r.stderr.strip()[:200]}")
usage = ""
if USAGE.exists():
    m = re.search(r"(\d{4}-\d{2}-\d{2})\s*~\s*(\d{4}-\d{2}-\d{2})", USAGE.read_text().splitlines()[0] if USAGE.read_text() else "")
    usage = f"{m.group(1)}~{m.group(2)}" if m else ""
now = {"commit": commit, "usage": usage}

last = json.loads(LAST.read_text()) if LAST.exists() else {}
if not last:
    reasons.append("지난 sweep 기록(notes/sweep-last.json) 없음")
else:
    if commit and commit != last.get("commit"):
        reasons.append(f"origin/main 바뀜: {last.get('commit')} → {commit}")
    if usage != last.get("usage", ""):
        reasons.append(f"이용 기간 바뀜: {last.get('usage')} → {usage or '(파일 없음)'}")

if reasons:
    print("sweep 할 일 확인 필요:")
    for x in reasons:
        print(f"- {x}")
    print("sweep을 마치면 notes/sweep-last.json을 이 값으로(ticket 칸 더해) 쓴다:")
    print(json.dumps(now, ensure_ascii=False))
    sys.exit(1)

print(f"바뀐 화면 없음 — 대기 결정 0건, rejudge·missed·다시 안 본 닫힌 issue 없음, "
      f"origin/main {commit}·이용 기간 {usage}가 지난 sweep({last.get('ticket', '?')})과 같다.")
sys.exit(0)
