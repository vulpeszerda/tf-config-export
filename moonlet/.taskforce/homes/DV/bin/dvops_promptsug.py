"""DV-1428(LEADER-973): claude `--prompt-suggestions` 실측 — 그리핀 엔진과 같은 stream-json 꼴, 임시 폴더, 운영 엔진 안 건드림.

  prompt-sug <ID> <on|off>   — 4턴(질문·파일 고치기·AskUserQuestion·이어 말하기)을 한 턴 한 프로세스(--name → --resume)로 돌린다.
                               턴마다 모든 stdout 줄을 시각(턴 시작 기준 초)과 함께 work/ps-<ID>/<on|off>.jsonl에 적고,
                               result 뒤에도 stdin을 열어 둔 채 POST_WAIT초 더 받아 추천이 뒤에 오는지 본다.
                               AskUserQuestion 승인 요청(control_request can_use_tool)은 CARD_WAIT초 묵혀(카드가 떠 있는 상태) 첫 선택지로 답한다.
                               끝에 턴별 요약(추천 원문·도착 시각·비용·usage·modelUsage)을 출력. 0 됨 · 1 실패
"""
import json
import os
import select
import shutil
import subprocess
import sys
import tempfile
import time
import uuid

CLAUDE = "/opt/homebrew/bin/claude"
POST_WAIT = 25
CARD_WAIT = 15
TURNS = [
    "이 폴더에 있는 파일들이 뭐 하는 건지 두세 줄로 알려줘.",
    "calc.py에 빼기 함수 subtract(a, b)를 추가하고 test_calc.py에 그 시험도 하나 넣어줘.",
    "다음에 calc.py에 무엇을 더할지 AskUserQuestion 도구로 나에게 선택지 3개를 물어봐. 내 답을 받으면 그 답을 한 줄로 되풀이만 하고 코드는 고치지 마.",
    "고마워. 지금까지 한 일을 한 줄로 정리해줘.",
]


def _seed(d):
    with open(os.path.join(d, "calc.py"), "w") as f:
        f.write('"""간단한 계산기."""\n\n\ndef add(a, b):\n    return a + b\n')
    with open(os.path.join(d, "test_calc.py"), "w") as f:
        f.write("from calc import add\n\n\ndef test_add():\n    assert add(1, 2) == 3\n")
    with open(os.path.join(d, "README.md"), "w") as f:
        f.write("# calc\n\n덧셈 함수 하나만 있는 연습용 계산기.\n")


def _env():
    e = dict(os.environ)
    for k in ("CLAUDECODE", "CLAUDE_CODE_ENTRYPOINT", "CLAUDE_CODE_SSE_PORT"):
        e.pop(k, None)
    return e


def _turn(cwd, name, first, flag, text, log):
    argv = [CLAUDE, "-p", "--output-format", "stream-json", "--input-format", "stream-json",
            "--verbose", "--include-partial-messages", "--replay-user-messages",
            "--permission-mode", "acceptEdits", "--allowedTools", "Read,Edit,Write,Glob,Grep",
            "--permission-prompt-tool", "stdio"]
    if flag:
        argv.append("--prompt-suggestions")
    if DEBUG_FILE:
        argv += ["--debug-file", DEBUG_FILE]
    argv += ["--name", name] if first else ["--resume", name]
    p = subprocess.Popen(argv, cwd=cwd, env=_env(), stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                         stderr=subprocess.PIPE, bufsize=0)
    t0 = time.time()
    msg = {"type": "user", "message": {"role": "user", "content": [{"type": "text", "text": text}]}}
    p.stdin.write((json.dumps(msg) + "\n").encode())
    p.stdin.flush()
    buf = b""
    result_at = None
    pending = []  # (due, request_id, input)
    sug = []
    res = None
    card_open = []  # (start, end)
    while True:
        now = time.time()
        for item in list(pending):
            if now >= item[0]:
                inp = dict(item[2])
                qs = inp.get("questions") or []
                inp["answers"] = {q.get("question", ""): (q.get("options") or [{}])[0].get("label", "") for q in qs}
                resp = {"type": "control_response", "response": {"subtype": "success", "request_id": item[1],
                                                                 "response": {"behavior": "allow", "updatedInput": inp}}}
                p.stdin.write((json.dumps(resp) + "\n").encode())
                p.stdin.flush()
                card_open.append((item[3], round(now - t0, 2)))
                pending.remove(item)
        if result_at and now - result_at > POST_WAIT:
            break
        if now - t0 > 300:
            log.write(json.dumps({"t": round(now - t0, 2), "timeout": True}) + "\n")
            break
        r, _, _ = select.select([p.stdout], [], [], 0.5)
        if not r:
            if p.poll() is not None:
                break
            continue
        chunk = os.read(p.stdout.fileno(), 65536)
        if not chunk:
            break
        buf += chunk
        while b"\n" in buf:
            line, buf = buf.split(b"\n", 1)
            if not line.strip():
                continue
            t = round(time.time() - t0, 2)
            try:
                ev = json.loads(line)
            except ValueError:
                log.write(json.dumps({"t": t, "raw": line.decode(errors="replace")[:500]}) + "\n")
                continue
            if ev.get("type") != "stream_event":  # 부분 토큰은 너무 많아 종류·시각만
                log.write(json.dumps({"t": t, "ev": ev}, ensure_ascii=False) + "\n")
            else:
                log.write(json.dumps({"t": t, "stream": (ev.get("event") or {}).get("type")}) + "\n")
            ty = ev.get("type")
            if ty == "control_request" and (ev.get("request") or {}).get("subtype") == "can_use_tool":
                req = ev["request"]
                wait = CARD_WAIT if req.get("tool_name") == "AskUserQuestion" else 0
                pending.append((time.time() + wait, ev.get("request_id"), req.get("input") or {}, t))
            if ty == "prompt_suggestion" or "suggestion" in ty:
                sug.append({"t": t, "after_result": None if result_at is None else round(time.time() - result_at, 2),
                            "card_open": bool(pending), "ev": ev})
            if ty == "result":
                result_at = time.time()
                if EOF_AT_RESULT and not p.stdin.closed:  # 그리핀 엔진 _settle과 같게
                    p.stdin.close()
                res = {"t": t, "cost": ev.get("total_cost_usd"), "usage": ev.get("usage"),
                       "modelUsage": ev.get("modelUsage"), "num_turns": ev.get("num_turns"),
                       "is_error": ev.get("is_error"), "text": (ev.get("result") or "")[:400]}
    try:
        if not p.stdin.closed:
            p.stdin.close()
    except OSError:
        pass
    try:
        p.wait(timeout=20)
    except subprocess.TimeoutExpired:
        p.kill()
    err = p.stderr.read().decode(errors="replace")[-800:]
    return {"text": text, "result": res, "suggestions": sug, "card_open": card_open, "exit": p.returncode,
            "stderr_tail": err, "end": round(time.time() - t0, 2)}


DEBUG_FILE = None
EOF_AT_RESULT = False
VARIANTS = {  # 추천이 안 올 때 어느 조건에서 오는지 — 한 프로세스에 두 메시지(턴 사이 stdin 열어 둠)
    "A": [],
    "B": ["--settings", '{"promptSuggestionEnabled": true}'],
    "C": ["--include-partial-messages", "--replay-user-messages", "--permission-prompt-tool", "stdio",
          "--permission-mode", "acceptEdits"],
    "D": ["--safe-mode"],
    "E": [],  # SDK처럼 먼저 initialize control_request를 보낸다(응답 원문을 본다)
}


def variant(k, out):
    tag = f"var-{k}-{time.strftime('%m%d-%H%M%S')}"  # 앞 기록을 덮어쓰지 않는다(DV-1935)
    argv = [CLAUDE, "-p", "--output-format", "stream-json", "--input-format", "stream-json", "--verbose",
            "--prompt-suggestions", *VARIANTS[k], "--debug-file", os.path.join(out, f"{tag}.debug.log")]
    cwd = tempfile.mkdtemp(prefix=f"ps-var{k}-")
    _seed(cwd)
    p = subprocess.Popen(argv, cwd=cwd, env=_env(), stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                         stderr=subprocess.PIPE, bufsize=0)
    t0 = time.time()
    msgs = ["calc.py에 뭐가 있어? 한 줄로.", "그럼 곱하기 함수를 넣으려면 어떻게 하면 돼? 코드는 고치지 말고 한 줄로."]
    sent, result_at, buf, seen, sugs, results = 0, None, b"", {}, [], []

    def send(text):
        m = {"type": "user", "message": {"role": "user", "content": [{"type": "text", "text": text}]}}
        p.stdin.write((json.dumps(m) + "\n").encode())
        p.stdin.flush()

    if k == "E":
        init = {"type": "control_request", "request_id": "init-1",
                "request": {"subtype": "initialize", "promptSuggestions": True}}
        p.stdin.write((json.dumps(init) + "\n").encode())
        p.stdin.flush()
    send(msgs[0])
    sent = 1
    with open(os.path.join(out, f"{tag}.jsonl"), "w") as log:
        while time.time() - t0 < 240:
            if result_at and time.time() - result_at > 30:
                if sent < len(msgs):
                    send(msgs[sent])
                    sent += 1
                    result_at = None
                else:
                    break
            r, _, _ = select.select([p.stdout], [], [], 0.5)
            if not r:
                if p.poll() is not None:
                    break
                continue
            chunk = os.read(p.stdout.fileno(), 65536)
            if not chunk:
                break
            buf += chunk
            while b"\n" in buf:
                line, buf = buf.split(b"\n", 1)
                try:
                    ev = json.loads(line)
                except ValueError:
                    continue
                t = round(time.time() - t0, 2)
                key = ev.get("type", "?") + ("/" + ev["subtype"] if isinstance(ev.get("subtype"), str) else "")
                seen[key] = seen.get(key, 0) + 1
                if ev.get("type") != "stream_event":
                    log.write(json.dumps({"t": t, "ev": ev}, ensure_ascii=False) + "\n")
                if ev.get("type") == "control_response":
                    print("CONTROL_RESPONSE:", json.dumps(ev, ensure_ascii=False)[:3000])
                if "suggest" in ev.get("type", ""):
                    sugs.append({"t": t, "after_result": round(time.time() - result_at, 2) if result_at else None,
                                 "msg": sent, "ev": ev})
                if ev.get("type") == "result":
                    result_at = time.time()
                    results.append({"t": t, "cost": ev.get("total_cost_usd"), "out": (ev.get("usage") or {}).get("output_tokens"),
                                    "models": list((ev.get("modelUsage") or {}).keys())})
    p.stdin.close()
    try:
        p.wait(timeout=20)
    except subprocess.TimeoutExpired:
        p.kill()
    shutil.rmtree(cwd, ignore_errors=True)
    dbg = []
    with open(os.path.join(out, f"{tag}.debug.log"), errors="replace") as f:
        dbg = [ln.rstrip()[:300] for ln in f if "uggest" in ln]
    print(json.dumps({"variant": k, "argv_extra": VARIANTS[k], "types": seen, "suggestions": sugs,
                      "results": results, "debug_suggest_lines": dbg[:20]}, ensure_ascii=False, indent=1))
    return 0


def main(a):
    global DEBUG_FILE, TURNS, EOF_AT_RESULT
    EOF_AT_RESULT = a[1:2] == ["eof"]  # prompt-sug <ID> eof — 결과 줄에 바로 stdin을 닫고(엔진과 같게) 추천이 오나
    if len(a) not in (2, 3) or a[1] not in ("on", "off", "eof", "debug", "var"):
        print(__doc__)
        return 2
    home = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    out = os.path.join(home, "work", f"ps-{a[0]}")
    os.makedirs(out, exist_ok=True)
    if a[1] == "var":  # prompt-sug <ID> var <A|B|C>
        return variant(a[2], out)
    if a[1] == "debug":  # 추천 켠 한 턴 + --debug-file(왜 추천이 안 오나), 디버그 로그에서 suggest 들어간 줄만 찍는다
        DEBUG_FILE = os.path.join(out, "debug.log")
        TURNS = TURNS[:1]
        a = [a[0], "debug"]
        rc = main_run(a, out)
        with open(DEBUG_FILE, errors="replace") as f:
            for line in f:
                if "uggest" in line:
                    print("DEBUG:", line.rstrip()[:400])
        return rc
    return main_run(a, out)


def main_run(a, out):
    cwd = tempfile.mkdtemp(prefix=f"ps-{a[1]}-")
    _seed(cwd)
    name = f"ps-probe-{a[1]}-{uuid.uuid4().hex[:8]}"
    turns = []
    tag = f"{a[1]}-{time.strftime('%m%d-%H%M%S')}"  # 앞 기록을 덮어쓰지 않는다(DV-1467)
    with open(os.path.join(out, f"{tag}.jsonl"), "w") as log:
        for i, text in enumerate(TURNS):
            log.write(json.dumps({"turn": i + 1, "text": text}, ensure_ascii=False) + "\n")
            turns.append(_turn(cwd, name, i == 0, a[1] != "off", text, log))
            log.flush()
    # 추천은 한도 상태에 따라 달라질 수 있다 — stdin 등 다른 조건을 견주기 전에 이 값이 같은지 본다(DV-1467)
    with open(os.path.join(out, f"{tag}.jsonl")) as f:
        infos = [(json.loads(ln).get("ev") or {}).get("rate_limit_info") for ln in f]
    rate = sorted({f"{i.get('status')}/{i.get('rateLimitType')}/{i.get('utilization')}" for i in infos if i})
    summary = {"mode": a[1], "rate_limit": rate, "cwd": cwd, "name": name, "turns": turns}
    with open(os.path.join(out, f"{tag}-summary.json"), "w") as f:
        json.dump(summary, f, ensure_ascii=False, indent=1)
    print(json.dumps(summary, ensure_ascii=False, indent=1)[:12000])
    shutil.rmtree(cwd, ignore_errors=True)
    return 0 if all(t["result"] for t in turns) else 1
