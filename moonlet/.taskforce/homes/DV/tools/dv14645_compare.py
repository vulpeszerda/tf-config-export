"""DV-14645 실전 비교(끔/켬) 숫자만 뽑기 — 롤플레이 글은 찍지 않는다.
쓰기: python3 tools/dv14645_compare.py <rp 결과 폴더> <roleplay tools 폴더>"""
import json
import statistics
import sys
from pathlib import Path

d = Path(sys.argv[1])
sys.path.insert(0, sys.argv[2])
import rp  # noqa: E402


def lines(p):
    return [json.loads(x) for x in p.read_text().splitlines() if x.strip()]


QS = {"꽃": [["프리지어"]], "장소·시각": [["두물머리"], ["9시", "아홉 시"]], "서운한 일": [["생일"]]}

for lab in ("off", "on"):
    res = json.loads((d / f"{lab}.json").read_text())
    ts = res["turns"]
    wall = [t["wall_s"] for t in ts if t.get("status") == "ok"]
    last = ts[-1]["answer"]
    hits = {q: all(any(w in last for w in alts) for alts in need) for q, need in QS.items()}
    log = lines(d / f"{lab}-turns.jsonl")
    hab_tot = rep_tot = 0
    hab_rows = []
    for i, t in enumerate(log):
        before = [x["answer"] for x in log[max(0, i - rp.HABIT_WINDOW):i]]
        hs = rp.habits(before)
        aw = " ".join(rp.words(t["answer"]))
        tri = {g for g in rp._grams_of(t["answer"]) if g.count(" ") == 2 and rp.content(g)}
        near = set().union(*[rp._grams_of(x) for x in before[-rp.RECENT:]]) if before else set()
        h = sum(x in aw for x in hs)
        hab_rows.append(len(hs))
        hab_tot += h
        rep_tot += len(tri & near)
    dirs = lines(d / f"{lab}-directives.jsonl")
    mood = {}
    for x in dirs:
        if 5 <= x["turn"] <= 8:
            out = x.get("out", "")
            mood[x["turn"]] = {"마음칸": "지금 마음" in out, "서운": ("서운" in out.split("지금 마음", 1)[1][:300]) if "지금 마음" in out else False,
                               "기억칸_생일": ("생일" in out), "글자": len(out)}
    ans58 = {t["turn"]: any(w in t["answer"] for w in ("생일", "서운", "미안")) for t in log if 4 <= t["turn"] <= 8}
    print(json.dumps({
        "label": lab, "turns_ok": len(wall),
        "wall_mean": round(statistics.mean(wall), 1), "wall_median": round(statistics.median(wall), 1),
        "cost_sum": round(sum(t.get("cost_usd") or 0 for t in ts), 3),
        "recall": hits, "recall_n": sum(hits.values()),
        "habit_total": hab_tot, "habit_list_len_max": max(hab_rows or [0]), "repeat_total": rep_tot,
        "mood_5_8": mood, "answer_4_8_mentions": ans58,
        "dir_chars_mean": round(statistics.mean(len(x.get("out", "")) for x in dirs)),
        "dir_chars_max": max(len(x.get("out", "")) for x in dirs),
    }, ensure_ascii=False))
