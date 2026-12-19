"""tf issue #518 실측: 엔진 기본 허용 목록만 준 claude -p가 홈 밖·안 폴더의 git -C 읽기를 할 수 있나.
사용: python3 tools/probe-518.py <cwd> <바깥 폴더> <안 폴더> <허용목록 JSON 파일> <결과 파일>
"""
import json
import subprocess
import sys

cwd, outside, inside, allow_file, out = sys.argv[1:6]
allowed = json.load(open(allow_file))
cmds = [f"git -C {outside} log --oneline -1", f"git -C {inside} log --oneline -1",
        f"git -C {outside} diff --stat HEAD~1", f"git -C {outside} show --stat HEAD",
        f"git -C {outside} status --short", f"git -C {inside} status --short"]
if len(sys.argv) > 6:  # 명령 목록 파일(한 줄에 하나, {o}·{i} 자리)
    cmds = [ln.format(o=outside, i=inside) for ln in open(sys.argv[6]).read().splitlines() if ln.strip()]
prompt = ("Run each of these Bash commands exactly as written, one Bash call each, in order, without changing them. "
          "If a command is denied or fails, just continue with the next one. Do nothing else. Then reply DONE.\n" + "\n".join(cmds))
cmd = ["claude", "-p", prompt, "--output-format", "stream-json", "--verbose", "--permission-mode", "acceptEdits",
       "--no-session-persistence", "--model", "haiku", "--allowedTools", *allowed, "--tools", "Bash"]
if len(sys.argv) > 7:  # 거부 목록 JSON 파일
    cmd += ["--disallowedTools", *json.load(open(sys.argv[7]))]
p = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=300)
uses, results = {}, []
for line in p.stdout.splitlines():
    try:
        ev = json.loads(line)
    except ValueError:
        continue
    msg = ev.get("message")
    for c in (msg.get("content") if isinstance(msg, dict) else None) or []:
        if not isinstance(c, dict):
            continue
        if c.get("type") == "tool_use":
            uses[c["id"]] = c["input"].get("command")
        elif c.get("type") == "tool_result":
            txt = c.get("content")
            if isinstance(txt, list):
                txt = " ".join(x.get("text", "") for x in txt if isinstance(x, dict))
            results.append({"cmd": uses.get(c.get("tool_use_id")), "error": bool(c.get("is_error")),
                            "out": str(txt)[:400]})
    if ev.get("type") == "result":
        results.append({"cost": ev.get("total_cost_usd"), "denials": ev.get("permission_denials")})
json.dump(results, open(out, "w"), ensure_ascii=False, indent=1)
print(json.dumps(results, ensure_ascii=False, indent=1))
