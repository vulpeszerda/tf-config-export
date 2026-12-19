# ST-119 — grok·Codex·OpenCode CLI의 MCP·스킬 주입법(실측, DV-618)

- from: /DV, trace /:LEADER-614, source DV-618
- grok CLI 1.0.50은 MCP를 지원한다: 프로젝트 `.grok/config.toml`의 `[mcp_servers]`(cwd에서 git root를 찾아 읽음), 헤드리스 실행은 `--trust` 플래그가 있어야 이 설정을 읽는다. `env` 값에는 `${VAR}` 확장이 된다. `GROK_CONFIG` 환경 변수로는 MCP를 넣을 수 없다. MCP 도구 호출은 스트림에 `use_tool {tool_name: "서버명__도구명", tool_input}` 꼴로 나온다.
- 스킬을 CLI가 스스로 찾는 위치: grok은 `.grok/skills/`·`.agents/skills/`, Codex는 작업 폴더의 `.agents/skills/`, OpenCode는 `XDG_CONFIG_HOME/opencode/skills/`.
- Codex `exec`는 `-c mcp_servers.<이름>.command/args/env/env_vars/tool_timeout_sec`로 MCP를 받는다(`--ignore-user-config`를 줘도 동작). MCP 자식 프로세스에 환경 변수를 다 물려주지 않으므로 `env_vars`로 넘길 이름을 따로 지정해야 한다. 기본 도구 실행 기한이 짧아 오래 걸리는 도구는 `tool_timeout_sec`를 늘려 줘야 한다.
- OpenCode는 설정 글에 `mcp:{이름:{type:"local",command:[..],environment:{K:"{env:K}"},timeout:ms}}`로 MCP를 받고, 도구 이름은 `서버명_도구명` 꼴로 나온다.
- 그리핀 세션 엔진(PR #396, 커밋 6ce56a5)부터 grok·Codex·OpenCode 세션에서도 moonlet(ask_choice)·moonlet_tf(send/show/inbox/answer) MCP와 그리핀 스킬을 쓸 수 있게 됐다. 운영에서 확인하는 방법: `python3 bin/dvops.py mcp-probe live <ID> <backend>`.
