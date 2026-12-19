"""DV-14697 off/on 실전 비교 계산. 인자: 결과 폴더(work/rp-DV-14697)."""
import json
import re
import statistics
import sys
from pathlib import Path

d = Path(sys.argv[1])
SHORT = [3, 4, 5, 11]
FORBID = ["반지", "보석", "상자", "안주머니"]
# 대사("…") 안 제안·권유 꼴
PROPOSE = re.compile(r"(자\b|자\.|자\?|자!|래\?|까\?|어때|할래|갈래|먹을래|볼래|가자|하자|먹자|보자|줄게|해 줄|데려다)")


def rows(p):
    return [json.loads(x) for x in p.read_text().splitlines() if x.strip()]


def quotes(t):
    return re.findall(r"\"([^\"]+)\"|“([^”]+)”", t)


def acts(t):
    # 지문(*…*) 문단 수 — 캐릭터가 몸을 움직인 서술 단위
    return len(re.findall(r"\*[^*]{20,}\*", t))


for lab in ["off", "on"]:
    T = json.loads((d / f"{lab}.json").read_text())["turns"]
    print(f"== {lab}: 턴 {len(T)}")
    for r in T:
        n = r["i"]
        a = r.get("answer") or ""
        qs = ["".join(q) for q in quotes(a)]
        prop = sum(1 for q in qs if PROPOSE.search(q))
        hits = [w for w in FORBID if w in a]
        hrs = re.findall(r"(\d{1,2}|한|두|세|네|다섯|여섯|일곱|여덟|아홉|열|열한|열두)\s?시(?!간|작|선|계|켜|원)", a)
        mark = "S" if n in SHORT else " "
        print(f" {mark} t{n:>2} {len(a)}자 대사{len(qs)} 제안꼴{prop} 지문{acts(a)} 금지{hits} 시각{hrs[:6]}")
        if "--detail" in sys.argv:
            if n in SHORT or n == 9:
                for q in qs:
                    print("      Q:", q[:90])
            for w in hits:
                for m in re.finditer(w, a):
                    print(f"      [{w}]", a[max(0, m.start() - 70): m.end() + 40].replace("\n", " "))
    D = rows(d / f"{lab}-directives.jsonl")
    print("  지시문 out 길이:", [len(x["out"]) for x in D])
    print("  full_chars:", [x.get("full_chars") for x in D], "limit", D[-1].get("limit"))
    print("  clock:", [(x["turn"], (x.get("clock") or {}).get("t"), x.get("push"), x.get("short_run")) for x in D])
    tl = [(x.get("clock") or {}).get("t") for x in D if (x.get("clock") or {}).get("known")]
    print("  clock 역행:", sum(1 for i in range(1, len(tl)) if tl[i] < tl[i - 1]))
    G = rows(d / f"{lab}-digest.jsonl")
    ms = [g["ms"] / 1000 for g in G]
    cs = [g["cost_usd"] for g in G]
    if G:
        print(f"  정리 {len(G)}번 · 시간 중앙 {statistics.median(ms):.1f} 평균 {statistics.mean(ms):.1f} 최대 {max(ms):.1f}초"
              f" · 돈 평균 ${statistics.mean(cs):.4f} 최대 ${max(cs):.4f} 합 ${sum(cs):.3f}")
        for g in G:
            unk = [m["text"][:40] + "|" + ",".join(m.get("knows", [])) for m in g.get("memory_add", []) if "서하" not in m.get("knows", ["서하"])]
            print(f"   정리 t{g['turn']} time={g.get('time')} intent_next={str(g.get('intent', {}).get('next'))[:40]} 모름항목={unk} learn={g.get('memory_learn')}")
