"""DV-5928: 실제 롤플레이 기록으로 새 avoid()를 다시 돌려 옛 디렉터 기록과 견준다(읽기만).
python3 tools/rp_replay.py <rp.py 폴더> <plays/<세션>> <턴 번호...>"""
import json
import sys
from pathlib import Path

sys.path.insert(0, sys.argv[1])
import rp  # noqa: E402

play = Path(sys.argv[2])
log = [json.loads(x) for x in (play / "log" / "turns.jsonl").read_text().splitlines() if x.strip()]
dirs = {d["turn"]: d for d in (json.loads(x) for x in (play / "log" / "directives.jsonl").read_text().splitlines() if x.strip())}
play_md = rp.text_of(play / "play.md")
for no in map(int, sys.argv[3:]):
    past = log[: no - 1]
    now = log[no - 1] if no - 1 < len(log) else {}
    answers = [t["answer"] for t in past[-rp.RECENT:]]
    last = past[-1] if past else {}
    said = " ".join([now.get("user", ""), now.get("ooc", ""), last.get("user", ""), last.get("ooc", "")])
    oocs = " ".join(t["ooc"] for t in past[-rp.OOC_KEEP:] if t.get("ooc"))
    flow = " ".join([said, oocs, last.get("answer", "")])
    new = rp.avoid(answers, keep=rp.keep_of(play_md, "", flow), said=said)
    old = (dirs.get(no) or {}).get("avoid")
    print(f"턴 {no}\n  전: {json.dumps(old, ensure_ascii=False)}\n  후: {json.dumps(new, ensure_ascii=False)}")
