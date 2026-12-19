"""DV-5950: 롤플레이 답을 '다듬기 호출'(grok, 도구·지침 없음)에 넣어 시간·비용·전후 글을 잰다. 운영 엔진·세션은 안 건드린다.

  rp-refine <입력 json> <출력 json> <모델> <노력> [short]   — short: grok 자체 지침을 한 줄로 덮음
    입력: dvops_rp가 남긴 {"turns":[{"i","answer",…}]} — 답마다 빈 임시 폴더에서 grok 한 턴
    출력: 턴마다 wall_s·duration_ms·cost_usd·usage·before·after·따옴표 대사 같은지
"""
import json
import os
import re
import subprocess
import sys
import tempfile
import time

GROK = os.path.expanduser("~/.local/bin/grok")

INSTR = """아래 [원문]은 한국어 소설식 롤플레이 답이다. 한국어 문체만 다듬어라.
- 말·한마디·심술·농담처럼 추상명사를 주어로 세워 움직이게 한 비유는 사람을 주어로 바꿔 쓴다. 예: "덧붙인 말이 조금 시큰했다" → "서하는 덧붙이면서 코끝이 조금 시큰했다".
- 따옴표("…") 안 대사는 한 글자도 바꾸지 않는다. 일어난 일·사실·순서도 바꾸지 않는다. 문단 수와 *…* 표시도 그대로 둔다.
- 고칠 데가 없는 문장은 그대로 둔다.
다듬은 글만 출력하라. 설명·머리말·따옴표 블록을 붙이지 마라.

[원문]
"""

QUOTE = re.compile(r'"[^"\n]*"')


SHORT_SYS = "너는 한국어 문장 교정자다. 받은 글을 지시대로 다듬어 글만 돌려준다."


def refine(text, model, effort, short=False):
    with tempfile.TemporaryDirectory(prefix="rprefine-") as d:
        argv = [GROK, "--single=" + INSTR + text, "--output-format", "streaming-messages-json", "--no-memory",
                "--tools", "", "--disable-web-search", "--no-subagents", "--no-plan",
                "--model", model, "--reasoning-effort", effort]
        if short:  # grok CLI 자체 지침(약 1.2만 토큰)을 짧은 한 줄로 덮는다
            argv += ["--system-prompt-override", SHORT_SYS]
        t0 = time.time()
        r = subprocess.run(argv, cwd=d, capture_output=True, text=True, timeout=300, stdin=subprocess.DEVNULL)
        wall = round(time.time() - t0, 1)
    res, texts = {}, []
    for ln in r.stdout.splitlines():
        try:
            m = json.loads(ln)
        except ValueError:
            continue
        if not isinstance(m, dict):
            continue
        if m.get("type") == "result":
            res = m
        elif m.get("type") == "assistant":
            for c in (m.get("message") or {}).get("content") or []:
                if isinstance(c, dict) and c.get("type") == "text":
                    texts.append(c.get("text", ""))
    out = res.get("result") if isinstance(res.get("result"), str) else "".join(texts)
    return {"exit": r.returncode, "wall_s": wall, "duration_ms": res.get("duration_ms"),
            "cost_usd": res.get("total_cost_usd"), "usage": res.get("usage"), "after": (out or "").strip(),
            "stderr": (r.stderr or "").strip()[-300:]}


def main(a):
    short = a[4:] == ["short"]
    if len(a) not in (4, 5) or (len(a) == 5 and not short):
        print(__doc__)
        return 2
    src, dst, model, effort = a[:4]
    turns = json.load(open(src))["turns"]
    rows = []
    for t in turns:
        r = refine(t["answer"], model, effort, short)
        qb, qa = QUOTE.findall(t["answer"]), QUOTE.findall(r["after"])
        r.update({"i": t["i"], "model": model, "effort": effort, "before": t["answer"],
                  "quotes_same": qb == qa, "quotes_before": len(qb), "quotes_after": len(qa),
                  "quotes_diff": [[x, y] for x, y in zip(qb, qa) if x != y],
                  "paras_before": len([p for p in t["answer"].split("\n\n") if p.strip()]),
                  "paras_after": len([p for p in r["after"].split("\n\n") if p.strip()])})
        rows.append(r)
        print(f"턴 {t['i']}: exit={r['exit']} {r['wall_s']}s ${r['cost_usd']} 대사같음={r['quotes_same']} "
              f"({r['quotes_before']}→{r['quotes_after']}) 문단 {r['paras_before']}→{r['paras_after']} {len(r['after'])}자 {r['stderr'][:120]}")
        json.dump(rows, open(dst, "w"), ensure_ascii=False, indent=1)
    return 0 if all(r["exit"] == 0 and r["after"] for r in rows) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
