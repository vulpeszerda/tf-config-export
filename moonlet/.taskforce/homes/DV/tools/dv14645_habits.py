"""turns.jsonl 하나의 상습 표현 수(숫자만). 쓰기: python3 tools/dv14645_habits.py <turns.jsonl> <roleplay tools 폴더>"""
import json
import sys
from pathlib import Path

sys.path.insert(0, sys.argv[2])
import rp  # noqa: E402

log = [json.loads(x) for x in Path(sys.argv[1]).read_text().splitlines() if x.strip()]
tot, fired, lens = 0, 0, []
for i, t in enumerate(log):
    before = [x["answer"] for x in log[max(0, i - rp.HABIT_WINDOW):i]]
    hs = rp.habits(before)
    lens.append(len(hs))
    n = sum(h in " ".join(rp.words(t["answer"])) for h in hs)
    tot += n
    fired += bool(hs)
from collections import Counter  # noqa: E402

best = 0
for i in range(len(log)):
    docs = Counter()
    for a in [x["answer"] for x in log[max(0, i - rp.HABIT_WINDOW):i]]:
        docs.update(g for g in rp._grams_of(a) if rp.content(g))
    best = max([best] + list(docs.values()))
print(json.dumps({"max_answers_sharing_one_content_phrase_in_window": best}))
print(json.dumps({"answers": len(log), "turns_with_habit_list": fired, "first_turn_with_list": next((i + 1 for i, n in enumerate(lens) if n), None),
                  "habit_hits_total": tot, "max_list": max(lens or [0])}))
