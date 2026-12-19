"""DV-5491: 실측 기록의 소재(명사) 되풀이를 센다. 인자: <label>.json <label>-directives.jsonl [rp.py 경로]

턴 t마다 앞 3답에서 새 검사(rp.motifs)가 잡을 소재를 구하고, t번째 답이 그중 하나라도 다시 꺼냈으면 '소재 반복 턴'이다.
keep은 실제 실행과 같게 그 턴 지시의 설정·씬·입력에서 만든다. 끝에 특정 낱말(도토리묵·시장)이 나온 턴도 센다.
"""
import importlib.util
import json
import re
import sys

rec = json.load(open(sys.argv[1]))
dirs = {d["seq"]: d for d in (json.loads(x) for x in open(sys.argv[2]) if x.strip())}
path = sys.argv[3] if len(sys.argv) > 3 else "work/roleplay-src/tools/rp.py"
spec = importlib.util.spec_from_file_location("rp", path)
rp = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rp)


def section(out, title):
    m = re.search(r"^## " + re.escape(title) + r"[^\n]*\n(.*?)(?=^## |\Z)", out, flags=re.M | re.S)
    return m.group(1) if m else ""


answers, hits = [], []
for r in rec["turns"]:
    d = dirs.get(r["user_seq"]) or {}
    out = d.get("out", "")
    play = section(out, "캐릭터·설정")
    m = re.search(r"^## 지금 씬[^\n]*\n(.*?)(?=^## |\Z)", out, flags=re.M | re.S)
    scene = m.group(1) if m else ""
    flagged = rp.motifs(answers, rp.keep_of(play, scene, r["user"])) if len(answers) >= 2 else []
    used = [n for n in flagged if any(rp.noun(w) == n for w in rp.words(r["answer"]))]
    shown = (d.get("avoid") or {}).get("motifs")
    print(f"턴 {r['i']}: 잡힌 소재 {flagged} · 다시 꺼냄 {used} · 그 턴 지시에 실린 소재 {shown}")
    if used:
        hits.append(r["i"])
    answers.append(r["answer"])
print(f"소재 반복 턴: {len(hits)}/{len(rec['turns'])} {hits}")
for w in ("도토리묵", "시장"):
    t = [r["i"] for r in rec["turns"] if w in r["answer"]]
    print(f"'{w}' 나온 턴: {len(t)} {t}")
