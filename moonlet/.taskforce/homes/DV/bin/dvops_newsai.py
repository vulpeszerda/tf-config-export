"""DV-1857: 브리핑 회차의 AI 일(글 하나 → JSON 하나, 도구 없음)을 에이전트 CLI마다 시험 호출해 재기.

  news-ai prompt                — 마지막 성공 회차 기사로 묶기 글(Pipeline._cluster_prompt 그대로, 배포 클론 코드)을 work/newsai/에 만든다
                                  (관점 하나 — 그 회차에서 기사가 가장 많은 것). 운영 DB는 mode=ro
  news-ai run <claude|codex|grok|kimi> <이름표> [--model m] [--effort e] [--tiny] [--prompt-json <work/ 아래 {system, prompt} 파일>]
                                — 시험 호출 한 번. 원출력은 work/newsai/<이름표>.out·.err, 판정 JSON을 찍는다.
                                  --tiny는 짧은 글(옵션·오류 문구 확인용). 빈 임시 폴더, env는 허락한 이름만(TF_*·MOONLET_*·비밀 없음)
  news-ai stages [n]            — 최근 성공 회차 n개(기본 5)의 단계별 호출·토큰·ms, 그 사이 실패 회차의 error_kind·error 앞부분
  news-ai models <claude|codex|grok|kimi> — CLI가 알려 주는 모델 목록(grok models 등, 바꾸지 않는 명령만)
  news-ai round "YYYY-MM-DD HH:MM" [picked] — DV-2021: 그 뒤(KST)에 시작해 끝난 운영 회차의 stats.ai. picked = ai.json이 바뀐 뒤 것만. 0 성공 회차 있음 · 1 아직
"""
import glob
import json
import os
import re
import sqlite3
import subprocess
import sys
import tempfile
import time

HOME = "/Users/stella/workspace/moonlet/.taskforce/homes/DV"
OUT = f"{HOME}/work/newsai"
APP = "/Users/stella/srv/moonlet/app"
DB = "file:/Users/stella/srv/moonlet/data/moonlet.db?mode=ro"
USER = os.path.expanduser("~")
NODE = "/opt/homebrew/bin/node"
BINS = {"claude": ["/opt/homebrew/bin/claude"], "codex": [NODE, "/opt/homebrew/bin/codex"],
        "grok": [f"{USER}/.local/bin/grok"], "kimi": [NODE, "/opt/homebrew/bin/kimi"]}
NOVA_OFF = ("shell_tool", "unified_exec", "view_image", "browser_use", "browser_use_external", "computer_use", "image_generation",
            "apps", "plugins", "multi_agent", "hooks", "in_app_browser", "goals", "memories", "skill_search", "tool_suggest")
TINY = json.dumps({"task": "articles를 한 묶음으로 묶어라.", "articles": [{"id": 1, "title": "시험 기사"}],
                   "reply_shape": {"groups": [{"issue": None, "articles": ["기사 id"], "score": "0~10"}]}}, ensure_ascii=False)
PROMPT_PY = """
import json
from types import SimpleNamespace as N
from datetime import timedelta
from sqlalchemy import select, func
from moonlet_server.db import Database
from moonlet_server.news.config import config_path, load_config
from moonlet_server.news.models import NewsArticle, NewsIssue, NewsRun
from moonlet_server.news.pipeline import CLUSTER_MAX_ARTICLES, CLUSTER_MAX_OPEN, SYSTEM, Pipeline
db = Database("sqlite:///file:/Users/stella/srv/moonlet/data/moonlet.db?mode=ro&uri=true")
cfg = load_config(config_path(N(releases_dir="/Users/stella/srv/moonlet/data/releases")))
with db.open() as s:
    run = s.scalars(select(NewsRun).where(NewsRun.status == "ok").order_by(NewsRun.slot_at.desc()).limit(1)).one()
    per, now, n = s.execute(select(NewsArticle.perspective, NewsArticle.scored_at, func.count()).where(
        NewsArticle.scored_at >= run.started_at - timedelta(seconds=120), NewsArticle.scored_at <= run.started_at + timedelta(seconds=120))
        .group_by(NewsArticle.perspective, NewsArticle.scored_at).order_by(func.count().desc())).first()
    arts = list(s.scalars(select(NewsArticle).where(NewsArticle.perspective == per, NewsArticle.scored_at == now)
                          .order_by(NewsArticle.id.desc()).limit(CLUSTER_MAX_ARTICLES)))
    lo = now - timedelta(hours=cfg["open_hours"])
    issues = list(s.scalars(select(NewsIssue).where(NewsIssue.perspective == per, NewsIssue.first_seen_at < now,
                            NewsIssue.last_article_at >= lo).order_by(NewsIssue.score.desc()).limit(CLUSTER_MAX_OPEN)))
    p = Pipeline._cluster_prompt(N(cfg=cfg, sources={x["id"]: x for x in cfg["sources"]}), per, arts, issues)
    print(json.dumps({"run": run.id, "perspective": per, "articles": [a.id for a in arts], "issues": [i.id for i in issues],
                      "system": SYSTEM, "prompt": p, "models": cfg["models"]}, ensure_ascii=False))
"""


def make_prompt():
    uv = next((p for p in ("/opt/homebrew/bin/uv", f"{USER}/.local/bin/uv") if os.path.exists(p)), "uv")
    r = subprocess.run([uv, "run", "--frozen", "--project", f"{APP}/server", "python", "-c", PROMPT_PY], cwd=f"{APP}/server",
                       capture_output=True, text=True, timeout=120)
    if r.returncode:
        print((r.stdout + r.stderr)[-2500:])
        return 1
    d = json.loads(r.stdout.strip().splitlines()[-1])
    os.makedirs(OUT, exist_ok=True)
    with open(f"{OUT}/prompt.json", "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False)
    print(f"회차 {d['run']} · 관점 {d['perspective']} · 기사 {len(d['articles'])} · 열린 이슈 {len(d['issues'])} · "
          f"{len(d['prompt'])}자 · {len(d['prompt'].encode())}바이트 · 모델 {d['models']}")
    return 0


def env():
    keep = {k: os.environ[k] for k in ("USER", "LOGNAME", "LANG", "TMPDIR", "SHELL") if k in os.environ}
    return {**keep, "HOME": USER, "PATH": f"/opt/homebrew/bin:{USER}/.local/bin:/usr/bin:/bin:/usr/sbin:/sbin"}


def build(cli, cwd, base, system, prompt, model, effort):
    """(argv, stdin 글 또는 None, env 더할 것) — 노바 잠금 꼴에서 MCP를 뺀 것."""
    b = BINS[cli]
    if cli == "claude":
        a = [*b, "-p", "--output-format", "json", "--model", model or "haiku", "--system-prompt", system, "--tools", "",
             "--setting-sources", "", "--strict-mcp-config", "--disable-slash-commands", "--no-session-persistence"]
        return a + (["--effort", effort] if effort else []), prompt, {}
    if cli == "codex":
        a = [*b, "exec", "--json", "--skip-git-repo-check", "--ignore-user-config", "--ignore-rules", "--ephemeral",
             "-c", 'sandbox_mode="read-only"', "-c", 'approval_policy="never"', "-c", 'web_search="disabled"', "-c", "project_doc_max_bytes=0",
             *[x for f in NOVA_OFF for x in ("--disable", f)], "--enable", "skip_host_skill_discovery",
             "-c", f"developer_instructions={json.dumps(system, ensure_ascii=False)}", "-C", cwd]
        a += ["-c", f"model={json.dumps(model)}"] if model else []
        a += ["-c", f"model_reasoning_effort={json.dumps(effort)}"] if effort else []
        return [*a, "-"], prompt, {}
    if cli == "grok":
        with open(f"{base}/prompt.txt", "w", encoding="utf-8") as f:
            f.write(prompt)
        a = [*b, "--prompt-file", f"{base}/prompt.txt", "--output-format", "streaming-messages-json", "--permission-mode", "dontAsk",
             "--tools", "use_tool,search_tool", "--disable-web-search",  # ""는 무시돼 기본 도구가 다 실린다(1.0.x 실측)
             "--no-subagents", "--no-plan", "--no-memory", "--verbatim", "--system-prompt-override", system]
        a += ["--model", model] if model else []
        a += ["--reasoning-effort", effort] if effort else []
        return a, None, {}
    with open(f"{base}/agent.md", "w", encoding="utf-8") as f:
        f.write(f"---\nname: moonlet-news\ndescription: 브리핑\ntools: []\n---\n{system}\n")
    a = [*b, f"--prompt={prompt}", "--output-format", "stream-json", "--agent-file", f"{base}/agent.md"]
    a += ["-m", model] if model else []
    return a, None, ({"KIMI_MODEL_THINKING_EFFORT": effort} if effort else {})


def jl(text):
    for ln in text.splitlines():
        try:
            m = json.loads(ln)
        except ValueError:
            continue
        if isinstance(m, dict):
            yield m


def read(cli, out):
    """(답 글, 토큰, 부른 도구, 그 밖)"""
    text, tok, tools, more = "", {}, [], {}
    if cli == "claude":
        d = next(jl(out), {})
        u = d.get("usage") or {}
        tok = {k: u.get(k) for k in ("input_tokens", "cache_read_input_tokens", "cache_creation_input_tokens", "output_tokens")}
        more = {"num_turns": d.get("num_turns"), "is_error": d.get("is_error"), "models": list(d.get("modelUsage") or {}),
                "api_ms": d.get("duration_api_ms"), "cost_usd": d.get("total_cost_usd")}
        return str(d.get("result") or ""), tok, tools, more
    if cli == "codex":
        for m in jl(out):
            it = m.get("item") or {}
            if m.get("type") == "item.completed" and it.get("type") == "agent_message":
                text = it.get("text") or ""
            elif m.get("type") in ("item.started", "item.completed") and it.get("type") not in ("agent_message", "reasoning", None):
                tools.append(f"{it.get('type')}:{str(it.get('message') or it.get('command') or '')[:150]}")
            elif m.get("type") == "turn.completed":
                tok = m.get("usage") or {}
            elif m.get("type") in ("turn.failed", "error"):
                more.setdefault("errors", []).append(str(m.get("error") or m.get("message"))[:400])
        return text, tok, tools, more
    if cli == "grok":
        for m in jl(out):
            if m.get("type") == "system" and m.get("subtype") == "init":
                more.update(init_tools=m.get("tools"), init_model=m.get("model"), init_mcp=m.get("mcp_servers"), session=m.get("session_id"))
            for c in ((m.get("message") or {}).get("content") or []) if m.get("type") == "assistant" else []:
                if isinstance(c, dict) and c.get("type") == "text":
                    text = c.get("text") or text
                elif isinstance(c, dict) and c.get("type") == "tool_use":
                    tools.append(c.get("name"))
            if m.get("type") == "result":
                tok = m.get("usage") or {}
                text = m.get("result") or text
                more.update(is_error=m.get("is_error"), subtype=m.get("subtype"), num_turns=m.get("num_turns"))
            if m.get("type") == "error":
                more.setdefault("errors", []).append(json.dumps(m, ensure_ascii=False)[:400])
        f = next(iter(glob.glob(f"{USER}/.grok/sessions/*/{more.get('session')}/summary.json")), None)
        if f:
            d = json.load(open(f, encoding="utf-8"))
            more.update(used_model=d.get("current_model_id"), used_effort=d.get("reasoning_effort"))
        return text, tok, tools, more
    sid = None
    for m in jl(out):
        if m.get("role") == "assistant":
            text = m["content"] if isinstance(m.get("content"), str) and m["content"].strip() else text
            tools += [((c.get("function") or {}).get("name")) for c in m.get("tool_calls") or []]
        elif m.get("type") == "session.resume_hint":
            sid = m.get("session_id")
        elif m.get("type") == "error":
            more.setdefault("errors", []).append(str(m.get("message"))[:400])
    f = next(iter(glob.glob(f"{USER}/.kimi-code/sessions/*/{sid}/agents/main/wire.jsonl")), None) if sid else None
    for m in jl(open(f, encoding="utf-8", errors="replace").read()) if f else []:
        if m.get("type") == "usage.record":
            for k, v in (m.get("usage") or {}).items():
                tok[k] = tok.get(k, 0) + v if isinstance(v, int) else v
        elif m.get("type") == "llm.request":
            more.update(used_model=m.get("modelAlias"), used_effort=m.get("thinkingEffort"),
                        request_tools=[t.get("name") if isinstance(t, dict) else t for t in m.get("tools") or []] if m.get("tools") is not None else None)
    return text, tok, tools, more


def judge(text, d):
    """news/ai.py parse_json_answer와 같은 차례로 읽고, 기사 id가 정확히 한 번씩 들어갔는지."""
    t = text.strip()
    how, ans = "그대로", None
    fence = re.search(r"```(?:json)?\s*(.*?)```", t, re.S)
    if fence:
        how, t = "울타리", fence.group(1).strip()
    try:
        ans = json.loads(t)
    except ValueError:
        a, b = t.find("{"), t.rfind("}")
        how = "앞뒤 말"
        try:
            ans = json.loads(t[a:b + 1])
        except ValueError:
            return {"json": False, "head": text[:200], "tail": text[-120:]}
    for _ in range(2):
        if isinstance(ans, dict) and isinstance(ans.get("groups"), list):
            break
        inner = [v for v in ans.values() if isinstance(v, dict)] if isinstance(ans, dict) else []
        ans, how = (inner[0] if len(inner) == 1 else None), how + "+한 겹"
    groups = ans.get("groups") if isinstance(ans, dict) else None
    if not isinstance(groups, list):
        return {"json": True, "groups": None, "head": text[:200]}
    ids = []
    for g in groups:
        for i in (g.get("articles") or []) if isinstance(g, dict) else []:
            try:
                ids.append(int(i))
            except (TypeError, ValueError):
                ids.append(None)
    want, opened = set(d["articles"]), {str(i) for i in d["issues"]}
    return {"json": True, "how": how, "groups": len(groups), "multi": sum(1 for g in groups if len(g.get("articles") or []) > 1),
            "attached": sum(1 for g in groups if str(g.get("issue")) in opened), "missing": len(want - set(ids)),
            "unknown": sum(1 for i in ids if i not in want), "dup": len(ids) - len(set(ids)),
            "score5": sum(1 for g in groups if float(g.get("score") or 0) >= 5)}


def run(a):
    cli, label, rest = a[0], a[1], a[2:]
    opt = {k: rest[rest.index(k) + 1] for k in ("--model", "--effort") if k in rest}
    tiny = "--tiny" in rest
    if cli not in BINS or not re.fullmatch(r"[\w.-]+", label):
        print(__doc__)
        return 2
    # --prompt-json <work/ 아래 파일>: 다른 글({system, prompt})로 한 턴 재기(DV-2214 주식 노바 한 턴 비용) — 판정(judge)은 빈 값
    src = rest[rest.index("--prompt-json") + 1] if "--prompt-json" in rest else f"{OUT}/prompt.json"
    if not os.path.realpath(src).startswith(f"{HOME}/work/"):
        print("--prompt-json은 work/ 아래 파일만")
        return 2
    d = json.load(open(src, encoding="utf-8"))
    prompt = TINY if tiny else d["prompt"]
    if tiny:
        d = {**d, "articles": [1], "issues": []}
    with tempfile.TemporaryDirectory(prefix="newsai-") as base:
        cwd = f"{base}/cwd"
        os.makedirs(cwd)
        argv, stdin, extra = build(cli, cwd, base, d["system"], prompt, opt.get("--model"), opt.get("--effort"))
        t0 = time.monotonic()
        try:
            p = subprocess.run(argv, cwd=cwd, env={**env(), **extra}, capture_output=True, timeout=540,
                               **({"input": stdin.encode()} if stdin is not None else {"stdin": subprocess.DEVNULL}))
            out, err, code = p.stdout.decode(errors="replace"), p.stderr.decode(errors="replace"), p.returncode
        except subprocess.TimeoutExpired as e:
            out, err, code = (e.stdout or b"").decode(errors="replace"), "시간 초과 540초", -1
        sec = round(time.monotonic() - t0, 1)
        left = sorted(os.listdir(cwd))
    for ext, s in (("out", out), ("err", err)):
        with open(f"{OUT}/{label}.{ext}", "w", encoding="utf-8") as f:
            f.write(s)
    text, tok, tools, more = read(cli, out)
    verdict = json.dumps({"label": label, "cli": cli, **opt, "exit": code, "seconds": sec, "prompt_bytes": len(prompt.encode()),
                          "argv_max": max(len(x.encode()) for x in argv), "answer_chars": len(text), "tokens": tok, "tools_called": tools,
                          "cwd_files": left, **more, "judge": judge(text, d) if text else None, "stderr": err.strip()[-500:],
                          **({"stdout_tail": out.strip()[-500:]} if not text else {})}, ensure_ascii=False, indent=1)
    with open(f"{OUT}/{label}.json", "w", encoding="utf-8") as f:  # 실행이 한도로 끊겨도 시간·판정이 남게
        f.write(verdict)
    print(verdict)
    return 0


def stages(n):
    db = sqlite3.connect(DB, uri=True)
    rows = db.execute("select id,datetime(slot_at,'+9 hours'),started_at,finished_at,status,error_kind,error,stats,usage,ai_calls,input_tokens,"
                      "output_tokens from news_runs order by slot_at desc").fetchall()
    seen = 0
    for i, slot, st, fin, status, kind, err, stats, usage, calls, tin, tout in rows:
        if seen >= n:
            break
        if status != "ok":
            print(f"\n회차 {i} {slot[5:16]} {status} {kind or '-'}: {re.sub(r'https?://\S+', '<url>', err or '')[:160]}")
            continue
        seen += 1
        s = json.loads(stats or "{}")
        tr = s.get("translate") or {}
        print(f"\n회차 {i} {slot[5:16]} ok · 회차 {s.get('seconds')}초 · 번역 {tr.get('seconds')}초(시도 {tr.get('tried')}) · AI {calls}회 · 입력 {tin} · 출력 {tout}")
        for k in ("cluster", "rank", "write", "translate"):
            u = json.loads(usage or "{}").get(k)
            if u:
                print(f"  {k:<9} 호출 {u['calls']} · 입력 {u['input_tokens']} · 캐시 읽기 {u['cache_read']} · 캐시 쓰기 {u['cache_write']} · "
                      f"출력 {u['output_tokens']} · {u['ms']}ms")
            else:
                print(f"  {k:<9} 없음")
    return 0


def models(cli):
    argv = {"grok": [*BINS["grok"], "models"], "claude": [*BINS["claude"], "--help"], "codex": [*BINS["codex"], "--version"],
            "kimi": [*BINS["kimi"], "provider", "list"]}.get(cli)
    if not argv:
        print(__doc__)
        return 2
    with tempfile.TemporaryDirectory(prefix="newsai-") as cwd:
        r = subprocess.run(argv, capture_output=True, text=True, timeout=60, stdin=subprocess.DEVNULL, env=env(), cwd=cwd)
    out = (r.stdout + r.stderr).splitlines()
    if cli == "claude":
        out = [ln for i, ln in enumerate(out) if any(re.search(r"--(effort|model|fallback-model|json-schema|tools|max-turns)\b", x) for x in out[max(0, i - 3):i + 1])]
    print("\n".join(re.sub(r"(sk-|key[=:]\s*)\S+", r"\1***", ln) for ln in out[:120]))
    return 0


def rounds(after, picked):
    """운영 회차가 쓴 AI(stats.ai)를 읽기만 — after(KST) 뒤에 시작해 끝난 회차. picked면 ai.json이 생긴(바뀐) 뒤에 시작한 것만. 0 성공한 회차 있음 · 1 아직."""
    from datetime import datetime, timedelta
    start = datetime.strptime(after, "%Y-%m-%d %H:%M")
    if picked:
        path = "/Users/stella/srv/moonlet/data/news/ai.json"
        if not os.path.exists(path):
            print("ai.json 없음 — 아직 고르지 않았다")
            return 1
        start = max(start, datetime.fromtimestamp(os.path.getmtime(path)))
        print(f"ai.json {datetime.fromtimestamp(os.path.getmtime(path)):%m-%d %H:%M}: {open(path, encoding='utf-8').read()[:800]}")
    utc = (start - timedelta(hours=9)).strftime("%Y-%m-%d %H:%M:%S")
    rows = sqlite3.connect(DB, uri=True).execute(
        "select r.id, r.slot_at, r.started_at, r.status, r.error_kind, r.stats, (select count(*) from news_run_items i where i.run_id=r.id), r.ai_calls "
        "from news_runs r where r.started_at > ? and r.status != 'running' order by r.slot_at", (utc,)).fetchall()
    for rid, slot, began, status, kind, st, items, calls in rows:
        st = json.loads(st or "{}")
        print(f"run {rid} slot {slot} UTC 시작 {began} UTC {status} {kind or ''} 카드 {items} AI {calls}회 {st.get('seconds')}초 ai={json.dumps(st.get('ai'), ensure_ascii=False)} "
              f"요금={st.get('ai_cost_usd')} fail={st.get('fail')} 번역={json.dumps(st.get('translate'), ensure_ascii=False)[:300]}")
    return 0 if any(r[3] == "ok" for r in rows) else 1


def main(a):
    if a[:1] == ["round"] and len(a) in (2, 3):  # DV-2021: news-ai round "YYYY-MM-DD HH:MM" [picked]
        return rounds(a[1], a[2:] == ["picked"])
    if a[:1] in (["retries"], ["stage-prompts"], ["stage"], ["stage-judge"]):  # DV-1905: 한도 회차·나머지 단계(bin/dvops_newsstage.py 머리말)
        import dvops_newsstage
        return dvops_newsstage.main(a)
    if a[:1] == ["lock"]:  # DV-2021: 도구 막기 확인(bin/dvops_newslock.py 머리말)
        import dvops_newslock
        return dvops_newslock.main(a[1:])
    if a == ["prompt"]:
        return make_prompt()
    if a[:1] == ["run"] and len(a) >= 3:
        return run(a[1:])
    if a[:1] == ["judge"] and len(a) == 3 and a[1] in BINS:  # 남은 원출력을 다시 판정
        text, tok, tools, more = read(a[1], open(f"{OUT}/{os.path.basename(a[2])}.out", encoding="utf-8").read())
        print(json.dumps({"tokens": tok, "tools": tools, **more,
                          "judge": judge(text, json.load(open(f"{OUT}/prompt.json", encoding="utf-8")))}, ensure_ascii=False)[:1500])
        return 0
    if a[:1] == ["stages"]:
        return stages(int(a[1]) if len(a) > 1 else 5)
    if a[:1] == ["models"] and len(a) == 2:
        return models(a[1])
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
