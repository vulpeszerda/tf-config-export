"""dvops_screens 시험(DV-5945) — 임시 장부로 add·gate·mark·base를 돌린다(운영 장부 안 건드림). 0 통과 · 1 실패."""
import json
import os
import sys
import tempfile

d = tempfile.mkdtemp()
os.environ["DV_SCREEN_LEDGER"] = f"{d}/screen-ledger.jsonl"
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dvops_screens as s  # noqa: E402

fail = []


def check(name, got, want):
    print(f"{'ok' if got == want else 'FAIL'} {name}: {got} (기대 {want})")
    if got != want:
        fail.append(name)


os.environ["TF_TICKET_ID"] = "moonlet.DV-9001"
check("빈 장부 gate", s.gate(), 0)
check("add 머지된 PR", s.add("moonlet.DV-1", "812", "LEADER-1051", "home/menu", "메뉴 이동"), 0)
check("add 같은 PR 다시", s.add("DV-1", "812", "LEADER-1051", "home/menu", "x"), 0)
check("1건·오래됨 → gate", s.gate(), 1)  # #812는 오래전에 머지됨 → 24시간 조건
os.environ["TF_TICKET_ID"] = "moonlet.DV-9002"
check("남이 잡음 → gate 0", s.gate(), 0)
os.environ["TF_TICKET_ID"] = "moonlet.DV-9001"
check("내가 잡음 → gate 1", s.gate(), 1)
check("mark", s.mark("DV-9001", "1", "ok"), 0)
check("다 봄 → gate 0", s.gate(), 0)
# 갓 머지된 줄 2건 + now
rows = [json.loads(x) for x in open(os.environ["DV_SCREEN_LEDGER"])]
fresh = s._now().isoformat(timespec="seconds")
for n in (2, 3):
    rows.append({**rows[0], "n": n, "pr": 9000 + n, "merged": fresh, "status": "pending", "now": False})
with open(os.environ["DV_SCREEN_LEDGER"], "w") as f:
    f.write("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows))
check("새 2건 → 아직", s.gate(), 0)
check("now", s.now("DV-9003", "집주인 지적"), 0)
check("now → gate 1", s.gate(), 1)
check("base", s.base("DV-9001", d), 0)
check("list", s.show("DV-9001"), 0)
check("add 머지 안 된 PR", s.add("DV-1", "999999", "x", "x", "x"), 1)
print("통과" if not fail else f"실패: {fail}")
sys.exit(1 if fail else 0)
