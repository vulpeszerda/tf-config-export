---
name: tool-missing
description: "uv·Java 같은 도구를 못 찾을 때 — 사람에게 넘기기 전에 내 실행 설정으로 먼저 고치기(LEADER-69)"
---

# 스킬 tool-missing — `uv`·Java 같은 도구를 못 찾을 때 (LEADER-69)
1) 사람에게 넘기기 전에 `module.toml` `[run] command` 앞에 `/usr/bin/env PATH=… JAVA_HOME=…`를 붙여 고친다(다음 실행부터):
   `command = ["/usr/bin/env", "PATH=/Users/stella/.local/bin:/opt/homebrew/opt/openjdk@21/libexec/openjdk.jdk/Contents/Home/bin:/usr/bin:/bin:/usr/sbin:/sbin:/opt/homebrew/bin", "JAVA_HOME=/opt/homebrew/opt/openjdk@21/libexec/openjdk.jdk/Contents/Home", "python3", "-m", "taskforce.sdk.agent_module"]`
   `~/.zshenv`(사람 설정)는 고치지 않는다. 명령 접두·절대 경로 호출, 허용 목록 넓히기는 이 목적으로 쓰지 않는다.
2) 다음 실행에서 `uv --version`, `python3 bin/dvops.py build gradle <내 ID> <W 폴더 이름> --version`(Launcher JVM 21)으로 확인하고 출력 첫 줄을 `## 확인`에.
3) 엔진 plist를 바꿔야만 되면 /Leader에 알린다(1)이 안 된 이유와 2)의 출력). 사람 답 뒤에도 Leader의 조회 ops에서 2)로 확인한다.
4) 1)이 엔진 쪽 이유로 막히면 `engine-issue` 스킬로 "모듈별 실행 환경 변수(`[run] env`)"를 올린다.
- 2026-10-29 기준 엔진 PATH에서 `uv`·`java`(openjdk@21)가 잡힌다 — 지금은 `[run]`을 바꿀 필요 없다.
