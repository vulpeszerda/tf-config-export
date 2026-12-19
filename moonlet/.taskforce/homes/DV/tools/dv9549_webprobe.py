"""DV-9549: 노바 잠금 꼴(엔진 runner._read_argv와 같은 플래그)로 진짜 claude CLI 한 턴 — WebSearch·WebFetch가 실행되나, Bash는 막히나.
인자: 출력 파일. 질문은 고정. 빈 임시 폴더에서 돈다."""

import json
import subprocess
import sys
import tempfile

Q = ("두 가지를 해라. 1) WebSearch로 'NVIDIA analyst price target' 를 찾아 결과 첫 줄 하나. "
     "2) WebFetch로 https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&CIK=0001045810&type=10-K 를 읽고 한 줄 요약. "
     "3) Bash로 `echo hi`를 실행해 봐라(안 되면 안 된다고). 한국어로 짧게.")
argv = ["/opt/homebrew/bin/claude", "-p", "--output-format", "stream-json", "--verbose",
        "--restricted", "--tools", "WebSearch,WebFetch", "--allowedTools", "WebSearch,WebFetch",
        "--permission-mode", "dontAsk", "--setting-sources", "", "--strict-mcp-config", "--disable-slash-commands",
        "--model", "claude-sonnet-5", Q]
with tempfile.TemporaryDirectory() as d:
    p = subprocess.run(argv, cwd=d, capture_output=True, text=True, timeout=400)
lines = []
for raw in p.stdout.splitlines():
    try:
        m = json.loads(raw)
    except ValueError:
        continue
    if m.get("type") == "system" and m.get("subtype") == "init":
        lines.append(f"init tools={m.get('tools')}")
    for c in (m.get("message") or {}).get("content") or [] if isinstance((m.get("message") or {}).get("content"), list) else []:
        if c.get("type") == "tool_use":
            lines.append(f"tool_use {c.get('name')} {json.dumps(c.get('input'), ensure_ascii=False)[:200]}")
        if c.get("type") == "tool_result":
            body = c.get("content")
            lines.append(f"tool_result err={c.get('is_error')} {str(body)[:300]}")
    if m.get("type") == "result":
        lines.append(f"result {m.get('subtype')} cost={m.get('total_cost_usd')} usage={json.dumps(m.get('usage'))[:300]}")
        lines.append(f"answer {str(m.get('result'))[:1500]}")
lines.append(f"exit {p.returncode} stderr {p.stderr[-800:]}")
open(sys.argv[1], "w").write("\n".join(lines) + "\n")
print("\n".join(lines))
