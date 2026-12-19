# 조사로 밝힌 사실 (tf 엔진·운영 환경의 실제 동작)

원인을 찾아낸 사건, tf 엔진·운영 환경의 실제 동작, 틀렸던 믿음을 담는다. 같은 조사를 되풀이하지 않기 위한 기록이다.
형식: `- 사실: 근거 (티켓)`.

## tf 엔진 동작 — 정기 티켓(@timer)
- 같은 모듈·같은 종류의 `@timer` 티켓이 todo·doing이면 새 타이머 티켓을 만들지 않고 `timer.skipped`만 기록한다(엔진 PR #129, issue #126, 2026-10-28 머지).
- 10/31~11/02 Claude 주간 한도 멈춤 때 정기 티켓이 5~7건씩 쌓인 것은, 그때까지는 weekly limit 실패가 진짜 실패로 세어져 티켓이 dropped로 닫혔기 때문이다(위 중복 방지가 적용되지 않음). PR #239(issue #238, 2026-11-02 머지·설치)부터는 한도 실패 시 티켓이 todo로 남아 다시 돌아가므로 중복이 생기지 않는다(DV-221).

## tf 엔진 동작 — Claude Code 컨텍스트 창 크기
- Claude Code의 stream-json 출력에서 턴이 끝날 때 나오는 `result` 줄에는 `modelUsage.<모델>.contextWindow`가 온다(2026-11-06, haiku로 200000 확인). `result.usage`는 그 턴 안에서 일어난 모든 모델 호출의 합이라 컨텍스트 창 크기로 쓰면 부풀려진다 — 지금 컨텍스트 크기는 그 턴에서 마지막으로 본 대화(`assistant`) 줄의 `usage.input + usage.cache_read + usage.cache_creation`으로 구해야 한다(DV-429).
- 그리핀 세션 엔진에서 `/compact`(대화 압축)만 보낸 턴은 assistant 응답이 없어 그 턴 끝 줄에 컨텍스트 사용 %가 안 나온다(다음 턴부터 다시 나옴). 대화가 짧으면 시스템 프롬프트만으로 이미 약 23k 토큰을 쓰고 있어서, 압축해도 컨텍스트 %가 거의 줄지 않는다(DV-429).

## tf 엔진 동작 — Claude 사용량(utilization)
- Claude CLI의 rate_limit_event는 평소(status allowed·rejected) utilization(사용률)을 주지 않는다 — 2026-11-04 운영 tf 공용 파일 `~/.cache/taskforce/claude-usage.json`에서 five_hour·seven_day 모두 null이었다. tf SDK(`_rate_limit`)는 값을 그대로 옮기므로 tf 쪽 문제가 아니다(DV-284).
- 그래서 Moonlet 서버는 집주인 승인(UP-177, AR-22 설계 8절 D안)으로 맥 Claude 로그인 토큰(키체인 "Claude Code-credentials" 또는 `~/.claude/.credentials.json` 중 만료 전·가장 늦게 만료되는 것)으로 `api.anthropic.com/api/oauth/usage`를 불러 사용량 %를 받는다(`claude_quota.py`, 60초 기억). 실패하면 "%를 아직 못 받음"으로 쓴다(이 문구는 PR #211부터). 2026-11-04 운영 첫 조회 성공: five_hour 6%, seven_day 25% 사용. DV는 `python3 bin/dvops.py claude-quota`로 배포 클론 코드를 직접 돌려 확인한다(토큰은 출력 안 함)(DV-288).

## Moonlet 운영 환경 — Claude 로그인(다시 로그인 CLI 출력 형식·인증 두 사본·장기 토큰)
- 앱의 Claude 다시 로그인이 깨지면 **CLI 출력 형식이 바뀌었는지부터** 본다. 서버(`claude_login.py`)는 `claude auth login`을 PTY(가짜 터미널)로 돌려 출력에서 승인 URL을 뽑는데, CLI가 형식을 바꾸면 URL을 못 찾아 실패한다(2026-12-04, LEADER-1244·DV-6314).
- Claude CLI 2.1.331의 `claude auth login`은 `visit:` 다음 줄에 `https://claude.ai/oauth/authorize?<45자 토큰>`을 찍고, 그 뒤 `Paste code here if prompted > `를 찍는다. 옛 형식에 있던 `code=true`가 없다(DV-6314).
- Moonlet `claude_login.py`는 PR #985(커밋 `977a216`)부터 옛·새 형식을 모두 받는다. URL을 못 찾으면 CLI 버전과 출력을 `log.error`(Sentry)로 남긴다(DV-6314).
- 실제 CLI 로그인 출력 보기(인증은 바꾸지 않음): DV 홈 `python3 bin/dvops.py claude-login-probe [트리|app]`(DV-6314).
- 운영 서버의 Claude 로그인 끊김(`OAuth session expired and could not be refreshed`)은 **PR #985 탓이 아니다** — 반영(12-04 11:12) 전인 12-04 06:50·08:50에도 있었고, 그 뒤 12-04 19:50~12-05 10:50에도 이어졌다(DV-6320).
- 키체인 맞추기(로그인 정보를 키체인으로 옮기기)는 `claude auth status`가 로그아웃일 때만 돈다(`claude_login.py` 99·115줄). `moonlet-server.log`의 "키체인으로 옮겼습니다" 줄은 PR #985 반영 뒤 2026-12-05 11:14:09에 처음이자 한 번 나왔다(DV-6320).
- 맥의 Claude 인증 사본은 **두 곳**이다: 키체인 항목 `Claude Code-credentials`와 파일 `~/.claude/.credentials.json`. Moonlet 서버·그리핀 엔진·tf 모듈은 `CLAUDE_CONFIG_DIR` 없이 돌아 **키체인만** 쓴다 — 두 사본이 갈라지면(파일만 새 토큰) 자동 실행이 끊긴다(DV-6914).
  - 실제 사례: 2026-12-05 10:23 파일만 새 토큰을 가졌고, 키체인 쪽 실행은 11:14 서버가 파일을 키체인으로 옮길 때까지 실패했다(DV-6914). 어느 사본이 만료 뒤 갱신하는지는 기록 시점(2026-12-05) DV-6916이 확인하고 있었다 — 결과는 ST에 오지 않았다(raw ST-325).
  - 사본이 언제 쓰였는지는 DV 홈 `tools/dv6914_creds.py`로 값(토큰)을 읽지 않고 볼 수 있다(DV-6914).
- **장기 토큰 안**(`CLAUDE_CODE_OAUTH_TOKEN` 환경 변수, 위 두 사본 갈라짐을 피하는 길) — 적용할 때 다시 조사하지 않도록(DV-6918):
  - CLI 2.1.331은 이 변수가 있으면 갱신(refresh) 없이 그 값만 쓴다. `claude setup-token`으로 만든 토큰은 수명 1년(31536000초)이고 추론 전용이다.
  - Moonlet에서는 두 자리가 이 변수를 지워 자식 프로세스에 안 넘어간다 — **PR이 필요하다**: `news/ai.py`의 `ENV_KEEP`(남길 변수 목록에 없음), `ccengine/runner.py`의 `build_env`(`CLAUDE*`·`ANTHROPIC*`를 뺌).
  - `server.env`에 넣어도 `os.environ`에는 들어가지 않는다(`config.py` 167줄, issue #824) — 서버 설정 파일만으로는 안 된다.
  - tf runner는 `TF_*`만 빼고 엔진 환경을 그대로 넘긴다 — tf 쪽은 tf 엔진 launchd plist에만 넣으면 된다(plist 변경은 운영 설정이라 사람 승인 대상).
  - plist를 바꾼 뒤 `tf restart`로는 반영되지 않는다 — `launchctl bootout`→`bootstrap`이 필요하다(아래 "tf restart는 시작 환경을 다시 읽지 않는다" 절, DV-7999).
- **`claude setup-token` 흐름이 느리거나 실패하면 먼저 볼 것**(DV-14631):
  - CLI 2.1.331 `setup-token`의 프롬프트는 화면 제어 문자로 띄어쓰기 없이 그려진다. 출력을 정리하면 `Pastecodehereifprompted`로 붙어 나와 서버의 "Paste code" 판정이 맞지 않는다. 그래서 프롬프트는 3.2초에 떴는데도 서버 `start()`는 한도 30초를 다 기다린다.
  - `claude setup-token`은 SIGTERM(정상 종료 신호)을 받고도 10초 넘게 끝나지 않았다.
  - Android 앱의 `/api/ui/action`(SDUI 화면 동작 요청) 호출은 OkHttp 기본 읽기 한도 10초를 쓴다. 서버 처리가 10초를 넘는 SDUI 동작은 앱에서 network 오류로 보인다.
  - 확인 도구(인증은 바꾸지 않음): DV 홈 `python3 bin/dvops.py claude-login-probe app setup-token`.

## tf 엔진 동작 — 사용량 한도(quota) 정지가 층 전체에 미치는 영향
- Claude 사용량 한도(quota)는 moonlet tf 층 전체가 한 계정으로 함께 쓴다. 한 모듈이 한도에 걸리면 그 순간 층의 모든 모듈이 같은 until(한도가 풀리는 시각)까지 함께 멈춘다 — 2026-11-07 20:23~11-09 19:00 구간에 AR·AU·DV·LN·Leader·UX가 동시에 정지했다(AU-44 관찰 기록).
- 2026-11-04~11-11 한 주 동안 층이 한도 정지로 멈춰 있던 시간은 총 4,386분(그 주의 43%), 정지 구간은 12개였다. 이 중 /DV가 차지한 비용 몫은 74%다. 같은 주 /DV의 동시 실행 자리(7자리)가 모두 찬 시간은 97분(1%)뿐이었고, 15분 넘게 걸린 /DV 대기 24건 중 19건은 자리 부족이 아니라 이 한도 정지가 원인이었다(moonlet.AU-44).
- 즉 이 기간 /DV의 대기·쏠림은 동시 실행 수(concurrency)를 늘려도 거의 줄지 않는다 — 원인이 자리 부족이 아니라 층 전체가 함께 멈추는 한도 정지이기 때문이다. 대기·쏠림을 따질 때는 먼저 이 구간이 한도 정지와 겹치는지 확인한다.

## tf 엔진 동작 — 백그라운드 명령·실행 시간 제한(timeout)
- 모듈 실행 안에서 백그라운드로 돌린 명령(Claude Bash 도구의 `run_in_background` 포함)은 그 실행이 끝나면 함께 죽고 완료 알림도 오지 않는다(DV-536, DV-562에서 9회 반복 확인). 10분 넘게 걸릴 일(예: 그리핀 세션 엔진 재시작)은 실행 안에서 10분 이하로 나눠 기다린다(DV는 `dvops.py cc-wait-idle`, DV-536).
- tf 엔진 자체는 실행이 끝날 때 자식 프로세스를 죽이지 않는다(DV-566 시험: 부모를 SIGKILL해도 자식은 끝까지 삶). 그래서 `start_new_session`으로 새 세션에 띄운 프로세스 + 상태 파일로 이어 보면 오래 걸리는 일도 실행 밖에서 끝까지 간다(DV 앱 배포는 `bin/dvops.py release-run`, DV-566).
- 엔진이 모듈 실행을 120분 시간 제한으로 끊어도(종료 코드 -9) 그 안에서 띄운 claude 프로세스는 살아서 일을 이어 할 수 있다. 재실행은 앞 실행이 끝났다고 가정하지 말고 그 프로세스가 살아 있는지 먼저 확인해야 중복 처리를 피한다(DV-668 R-006058→R-006138, 2026-11-10, AU-41).

## tf 엔진 동작 — 실행 지표의 턴 수(turns)
- tf 실행 지표의 `turns`(CLI `num_turns`)는 API 응답 수가 아니라 도구 호출 수에 가깝다 — 2026-11-25 01:15 Leader 실행은 도구 25번, 응답 8번인데 감사에는 26턴으로 나왔다. 응답 수는 세션 기록에서 DV 홈 `tools/dv1831_atis.py`로 잰다(DV-1831, ST-267). 턴 수가 갑자기 늘면 응답 수부터 따로 잰다.
- 2026-11-25 01:15 뒤 Claude가 한 응답에 도구를 2~6개씩 묶어 부른다(그 앞은 1.2~1.6개). CLI 2.1.327·effort medium·시스템 글·도구 정의는 앞뒤가 같다. 세션 기록의 `atis` 값만 빈 값에서 채워졌는데, 이것이 원인인지는 모른다(DV-1831, ST-267).

## tf 엔진 동작 — 층 전체 실행 수 재기(tf observe)
- 층 전체 실행 수(모듈별 실행 기록)는 `tf observe --type run.`으로 바로 잴 수 있다. DV-1874에서 "못 봤다"고 했던 값이다. LN처럼 `tf observe`가 없는 모듈은 Leader·AU·DV에 맡긴다(LEADER-1131, ST-290).
- 엔진 #464(taskforce-engine)를 고친 뒤, 사용 한도 쉼 35분 동안 게이트(`[gates]` 스크립트) 실행 13번이 모두 1초 안에 끝났다 — 한도로 멈춘 동안에도 게이트는 Claude 없이 가볍게 돈다(LEADER-1131, ST-290).

## Moonlet 운영 환경 — 그리핀(ccengine) 세션 엔진 동작
- 그리핀(Moonlet Claude Code 세션) 쓰기 게이트: 2026-11-07(LEADER-604, Moonlet PR #397)부터 첫 쓰기 때 worktree/main을 묻지 않는다 — `git config ikran.policy`가 strict인 레포만 자동으로 worktree(`~/srv/moonlet/worktrees/<레포>/<id>`)를 쓰고, strict 여부는 앱의 레포 브랜치 칩에서 켜고 끈다(DV-608). 레포 밖 경로 쓰기는 게이트 없이 지나가고, `.claude/` 같은 보호 경로일 때만 Claude Code가 승인 MCP로 [허용]/[거부]/[항상] 카드를 띄운다(DV-377). 그 전 방식(묻는 게이트, PR #230)은 `archive/2026-11-18-compact-ST-200.md`.
- 그리핀 레포를 symlink 경로로 등록하면 엔진이 symlink를 풀어 진짜 경로로 저장한다. 이름을 안 주면 그 진짜 폴더 이름이 레포 이름이 된다(예: `~/workspace/ikran-worker` → `~/.ikran/worker`, 이름은 `worker`가 됨 — symlink 이름인 `ikran-worker`가 아니다)(DV-536).
- 진짜 claude(haiku)는 상대 경로 `.claude/x`를 세션 레포가 아니라 위쪽 폴더(`~/workspace/moonlet/.claude`)로 풀어 쓴 적이 있다 — 그래서 시험 프롬프트에는 절대 경로를 준다(`dvops.py cc-live-p2`, DV-377).
- 그리핀 워커 자산(context.md·스킬 플러그인·스킬 CLI `moonlet_cc.py`)은 moonlet 레포 `server/moonlet_server/ccengine/worker/`에 있다 — 새 스킬(예: tf 사용법, LEADER-479)도 그 밑 `skills/`에 넣으면 된다(DV-436).
- 그리핀 사용자 덮어쓰기 폴더는 `~/srv/moonlet/data/cc/worker/`(`context.md`·`skills/`·`plugins/`·`mcp/*.json`)이고, 매 턴 다시 읽어 재시작 없이 반영된다. `MOONLET_CC_WORKER_DIR`·`MOONLET_CC_MCP_CONFIG` 환경 변수로 위치를 바꿀 수 있다(DV-436).
  - 운영 엔진 launchd plist에는 `MOONLET_CC_WORKER_DIR`가 없어 기본값 `~/srv/moonlet/data/cc/worker`를 쓴다. 집주인 공통 맥락 층 `common.md`(말투 지침, LEADER-949)도 이 폴더에 있다. 엔진은 맥락 파일을 턴마다 새로 읽으므로 고치면 재시작 없이 다음 턴부터 적용된다(2026-11-19, DV-1258).
- 그리핀 OpenRouter 키 `~/srv/moonlet/secrets/openrouter.key`는 이크란(stella-forge/ikran) 키 파일 `/Users/stella/workspace/harness/novel/key`로의 symlink다(UP-192 A, 이크란 `.env`에 별도 경로 설정 없음). OpenRouter `chat/completions` stream에 `usage:{include:true}`를 주면 끝 청크에 `prompt_tokens`·`completion_tokens`·`total_tokens`·`cost`(달러)·`is_byok`·`cost_details`가 온다(2026-11-06 실측). 그리핀 엔진 DB `_MIGRATIONS` 3=`cc_tf_links`(DV-438), 4=`cc_session_backends`(DV-443) — 이 표에 줄이 없는 세션은 claude다. 운영 세션 확인은 `python3 bin/dvops.py cc-live-openrouter <ID>`(시험 세션은 지움)(DV-443). 엔진은 턴 비용을 소수 6자리로 저장한다(DV-443).
- grok CLI 1.0.50(`~/.local/bin/grok`, 네이티브 실행 파일)은 `--output-format streaming-messages-json`에서 글자 조각(stream_event)을 내지 않는다 — 그리핀 grok 세션은 메시지 단위로만 보인다. 그리핀 엔진(ccengine)은 launchd 환경에서 grok·tmux를 절대 경로(`grok_bin`·`tmux_bin`)로 띄워 동작하고, 운영 확인은 `python3 bin/dvops.py cc-live-backend <ID> grok|bash`로 한다(DV-453).
- Codex CLI는 npm 전역 `@openai/codex`로 설치(`/opt/homebrew/bin/codex`, node 스크립트 — launchd에서는 `/opt/homebrew/bin/node`로 띄움). 이 맥 `~/.codex`는 ChatGPT 로그인이 이미 돼 있다(2026-11-06, codex-cli 0.166.0). Codex의 workspace-write 샌드박스는 `.git`을 늘 읽기 전용으로 둬 worktree에서 git add·commit이 실패하고(`writable_roots`에 `.git`을 더해도 안 됨), 바깥 sandbox-exec로 감싸면 Codex 도구가 `sandbox_apply: Operation not permitted`로 죽는다 — 그래서 그리핀 Codex backend는 `danger-full-access` + 엔진 뒤 그물(grok_cut)만 쓴다. `codex exec --json`은 글자 조각 없이 메시지 단위 `agent_message`만 내고, 이어 하기는 `exec resume <thread_id>`(기록이 없으면 stderr에 `no rollout found`), 할 일 목록 도구는 `exec`에 없다. 실측 스크립트는 `python3 bin/dvops.py codex …`(DV 홈), 운영 확인은 `dvops.py cc-live-backend <ID> codex`(DV-471).
- Codex CLI가 받아 둔 모델 목록은 `~/.codex/models_cache.json`(`models[].slug`·`display_name`·`visibility`(`list`|`hide`)·`supported_reasoning_levels[].effort`·`default_reasoning_level`)에 있다. 2026-11-09 기준 모델 8개, 모델마다 노력 단계 구성이 다르다(`ultra` 단계가 있는 것·없는 것). 그리핀 엔진이 이 파일을 읽어 Codex 모델 칩을 만든다(DV-608).
- grok·Codex·OpenCode 세션별 MCP·스킬 주입은 CLI마다 방식이 다르다: grok은 프로젝트 `.grok/config.toml`의 `[mcp_servers]`(cwd에서 git root를 찾아 읽음, 헤드리스는 `--trust`가 있어야 읽힘, `env`에 `${VAR}` 확장 됨, `GROK_CONFIG`로는 못 넣음, 도구 호출은 스트림에 `use_tool {tool_name:"서버__도구", tool_input}`로 나옴) / Codex `exec`는 `-c mcp_servers.<이름>.command/args/env/env_vars/tool_timeout_sec`(`--ignore-user-config`여도 됨, MCP 자식에 환경을 다 안 물려줘 `env_vars`로 이름을 넘겨야 함, 기본 도구 기한이 짧아 긴 도구는 `tool_timeout_sec` 필요) / OpenCode는 설정 글 `mcp:{이름:{type:"local",command:[..],environment:{K:"{env:K}"},timeout:ms}}`(도구 이름은 `서버_도구`). 스킬은 세 CLI 모두 스스로 찾는다: grok `.grok/skills/`·`.agents/skills/`, Codex 작업 폴더 `.agents/skills/`, OpenCode `XDG_CONFIG_HOME/opencode/skills/`. 그리핀 엔진(PR #396, 커밋 6ce56a5)부터 이 세 backend 세션도 moonlet(ask_choice)·moonlet_tf(send/show/inbox/answer) MCP와 그리핀 스킬을 쓴다 — 운영 확인은 `python3 bin/dvops.py mcp-probe live <ID> <backend>`(DV-618).
- OpenCode 1.19.5 헤드리스(`opencode run`)의 권한 값은 `ask`와 `deny`가 다르게 움직인다(Moonlet #915 · PR #919 실측, DV-1883, ST-280): `ask`면 거절과 함께 턴이 답 없이 끝난다(9번 중 9번). `deny`면 도구 실패로만 돌아와 모델이 이어서 답한다(답 없이 끝난 것 6번 중 0번).
  - OpenCode 세션은 막힌 밖 파일도 `moonlet-files send-file`로 보낸 복사본은 읽을 수 있다. 비밀 폴더는 `filestore.sendable`이 막는다(DV-1883).
- kimi CLI 2.5.2는 `-p` stream-json 출력에 토큰·사용량 줄이 없다(turn.usage는 MoonshotAI/kimi-code#3080 제안, 미구현) — 값은 `~/.kimi-code/sessions/*/<session_id>/agents/main/wire.jsonl`의 `usage.record`·`token_counting.turn_recorded`(비공식 꼴)에 있고, 도구를 쓴 턴은 `session.resume_hint` 줄이 나온 뒤 프로세스가 닫힐 때 그 기록을 마저 쓰므로 프로세스 종료 뒤에 읽어야 한다. kimi acp(ACP 서버 모드)는 턴이 끝날 때마다 공식 `usage_update` 알림(`used`=지금 컨텍스트 토큰, `size`=모델 max_context_size)을 보내지만 입력·출력 토큰과 비용은 주지 않는다(2.5.2 `dist/main.mjs` `emitUsageUpdate`)(DV-661).
- 진짜 claude(Claude Code 2.1.281) -p stream-json 모드에서 stop_task 제어 요청을 보내면 그 백그라운드 작업 프로세스가 사라지고 끝 줄이 온다(2026-11-06 운영 엔진 실측) — 다만 stop_task로 멈춘 뒤에는 claude가 새 result를 내지 않으므로 엔진이 stdin을 닫아야 턴이 끝난다. 멈춘 작업의 끝 줄은 두 번(task_updated status killed 뒤 task_notification) 오는 것으로 보여, 같은 task_id 끝 줄은 한 번만 처리해야 한다. `--replay-user-messages`를 주면 첫 메시지와 답 뒤 stdin에 쓴 메시지 모두 `isReplay true`로 되울려 오고, 답 끝 상태에 쓴 메시지는 약 2초 안에 답을 받았다(DV-466).
- 그리핀 엔진 이벤트 시각은 `python3 bin/dvops.py cc-events <세션> [개수]`, 서버가 받은 요청(기기·화면·ms)은 `python3 bin/dvops.py requests <시작> <끝>`(KST)으로 본다(읽기 전용). 웹소켓 로그에서 같은 기기가 연결→(앞 연결)종료를 1~2초마다 되풀이하면 같은 기기 ID의 앱 둘이 서로 밀어내는 것이다(서버 닫기 코드 4000 replaced) — 2026-11-06 Windows PC(device 280458f4)에 Moonlet.exe가 둘(같은 초 10:26:19 시작) 떠 있었다. 앱의 SDUI 갱신 알림은 순번·재전송이 없어 놓치면 화면이 지난 상태에 머문다 — #327부터 그리핀 대화 화면은 턴이 도는 동안 refresh 5초 안전망이 있다(DV-480).
- 그리핀 첨부 업로드 한도(`UPLOAD_MAX`·`CHUNK_MAX`)는 tf 엔진이 아니라 Moonlet `server/moonlet_server/ccengine/runner.py`에 있다 — PR #345 뒤 파일 하나 500MB, 한 요청 20MB(앱은 8MB 조각으로 `/v1/uploads` → `/v1/uploads/{id}/append` 호출). 첨부가 세션까지 가는지는 `python3 bin/dvops.py cc-live-video <ID>`로 휴대폰 없이 운영 세션 엔진에서 확인한다(DV-522).
- 그리핀 세션 엔진(com.stellaforge.moonlet.ccengine)만 재시작되면, 그 사이 앱이 대화 화면을 다시 받을 때 서버가 "세션 엔진이 꺼져 있어요" 화면을 통째로 내려 대화가 사라졌다 돌아왔다. Moonlet PR #420(커밋 e5223b1)부터는 서버가 마지막 대화를 메모리에 기억해(세션 20개) 그대로 그리고 "다시 연결 중"을 띄운다. 서버가 재시작된 뒤 처음 여는 대화·목록 화면은 여전히 꺼짐 화면이지만 3초마다 다시 받아 저절로 이어진다(DV-644).
- 그리핀 세션 엔진(`com.stellaforge.moonlet.ccengine`)을 재시작해도 쉬고 있는 대화는 그대로 이어진다. 끊기는 것은 그 순간 돌고 있던 턴(running·queued 상태)뿐이고 `interrupted`로 바뀌며, 답을 기다리던 열린 질문은 만료된다(`store.recover`). 재시작해도 되는 "빈 때"인지는 `/v1/health`의 running+queued가 0인지로 판단한다(DV-878).
- Claude Code headless(claude -p, 맥미니 운영 엔진)에서 `--resume <대화ID> --resume-session-at <assistant 줄 uuid> --fork-session`이 실제로 동작한다: init 줄에 새 session ID가 오고, 앞 답까지의 문맥이 이어지며, 그 뒤 `--resume <새 ID>`가 같은 ID를 잇는다(2026-11-10 dvops cc-live-regen 실측). stream-json의 assistant 줄에는 uuid와 session_id가 실려 있다 — 그리핀 세션 엔진은 PR #425부터 text 이벤트 data에 uuid·session으로 저장해, 대화 마지막 Claude 답의 "다시 받기"(재생성) 기능이 이 uuid를 fork 지점으로 쓸 수 있다(DV-652).
- 그리핀 스킬은 Skill 도구로 불러오기만 해서는 아무 일도 안 한다 — 글을 읽어 왔을 뿐, 그 안에 적힌 명령을 실제로 돌리지는 않는다. Haiku로 연 예약(스케줄) 세션이 `moonlet-notify` 스킬을 불러오기만 하고 명령을 안 돌린 채 "보냈다"고 답한 적이 있다. 그래서 스킬 글·예약 프롬프트에는 "스킬을 써라"가 아니라 실행할 명령 자체를 적어야 한다(DV-697, PR #461). 그리핀 예약이 여는 세션은 예약을 만든 세션의 backend(grok·codex 등)와 상관없이 늘 claude로 열린다 — model·effort만 물려받는다(Moonlet issue #464). 운영 서버에서 한 번짜리 예약·알림이 실제로 어떻게 도는지 보는 법: `python3 bin/dvops.py cc-live-once-notify <ID> [claude|codex|codex-now]`(DV 홈) — 시험용 레포·세션은 끝나면 지우고, 집주인 휴대폰에 `[시험]` 알림이 하나 간다.
- claude CLI(진짜 claude) 2.1.281 init 줄의 `per_turn_effort_active`는 effort(생각 깊이) 단계 값이 아니라 **보내는 방식** 표시다 — true면 effort를 턴 안에 실어 보내 effort를 바꿔도 프롬프트 캐시가 유지되고, false면 맨 위 파라미터로 보내 effort를 바꾸면 캐시 앞부분을 다시 쓴다(근거: 설치본 안 SDK 스키마 설명). 실제 effort 단계(low…max, 모델에 맞춰 낮춘 뒤 값)는 init 줄이 아니라 훅 입력 공통 필드 `effort.level`과 `CLAUDE_EFFORT` 환경 변수에 있다 — 그리핀은 PR #491부터 PreToolUse 훅에서 이 값을 읽어 기본 effort 칩에 보여 준다(DV-756).
- 그리핀 각 에이전트 CLI가 모델·노력을 안 받았을 때(기본값)의 실제 값은 에이전트마다 보는 곳이 다르다(2026-11-11 실측, DV-763): **Claude Code** — 모델은 stream-json init 줄의 `model`, 노력은 Stop 훅 입력 `effort.level`(훅 env `CLAUDE_EFFORT`; 대화 기록 jsonl에는 노력 값이 없다). **Codex** — `~/.codex/sessions/<날짜>/rollout-*-<thread>.jsonl`의 `turn_context`(`model`, `collaboration_mode.settings.reasoning_effort`; 노력을 안 주면 null이라 `~/.codex/models_cache.json`에서 그 모델의 `default_reasoning_level`을 봐야 한다). **Kimi Code** — `~/.kimi-code/config.toml`의 `default_model`·`[models.<모델>].default_effort`, 턴이 끝난 뒤 `sessions/*/<id>/agents/main/wire.jsonl`의 `llm.request`(`modelAlias`·`thinkingEffort`). **grok** — init 줄의 `model`, `~/.grok/sessions/<cwd URL인코딩>/<id>/summary.json`의 `current_model_id`·`reasoning_effort`. 2026-11-11 실측 기본값: Claude `claude-opus-5-5[1m]`·medium(2026-11-10 보고한 high는 틀렸다), Codex `gpt-6.1-sol`·low, Kimi `kimi-code/kimi-for-coding`(K2.8 Preview)·max, grok `grok-4.7`·high. 운영 엔진의 실제 세션으로 다시 확인하는 명령: DV 홈 `python3 bin/dvops.py cc-live-defaults <ID> claude codex kimi grok`.
- 그리핀 서버(`cc.py`의 이벤트 flush)는 엔진 이벤트 하나마다 `admin.cc` 주제(SDUI 갱신 알림 단위)를 무효화한다. 그래서 다른 세션이 턴을 도는 동안 그리핀 홈·세션 목록·새 세션 화면은 최대 1초마다 화면 전체를 다시 받는다 — 새 세션 화면은 한 번 받을 때마다 git 명령 7개를 돈다(DV-922, 그리핀을 일반 Android 구조로 바꿀 검토 중 확인).
- 그리핀 엔진의 `GET /v1/sessions`(세션 목록)가 500을 내는 것(`store._event`에서 data가 NULL이라 TypeError, 또는 UTF-8 decode 실패)은 sqlite 연결 하나를 잠금 밖의 cursor로 나눠 읽은 탓이다. Moonlet #574 1단계 PR #605가 고쳤다 — 엔진을 재시작하기 전(이전 코드로 도는 동안)에는 계속 난다(2026-11-16, DV-947, LEADER-813). 목록만이 아니라 동시 요청 때 `cc_events.data`가 None·깨진 JSON으로 읽혀 엔진 500(엔진 로그 `TypeError`/`JSONDecodeError` in `_event`)이 났던 것이고, #605의 `_Result`가 들어간 엔진 재시작(11-16 19:23) 뒤로는 재발이 없다(DV-1032).
- 서버·엔진 500 조사에서 볼 곳: 서버 로그 `~/Library/Logs/moonlet-server.log`, 엔진 로그 `~/Library/Logs/moonlet-ccengine.log`. 이용 기록(usage)의 5xx 시각은 `dvops.py usage-week`로 뽑아 엔진 예외 시각과 맞대 본다(DV-1032).
- 그리핀 답 흘림(답 글자가 조금씩 나타나는 것)이 덩어리져 보이는 원인을 가리는 디버그 기록이 Moonlet PR #694(커밋 `1378b0e`)로 엔진에 들어갔다(DV-1102, LEADER-878). 기록은 `~/srv/moonlet/data/cc/live-trace.jsonl`과 `.1` 두 파일(각 512KB까지 돌려 씀)에 남는다.
  - 줄 종류: `start`(턴 시작) · `live`(엔진이 live 신호를 보낼 때의 글자 수) · `get`(서버가 `/v1/sessions/{sid}`를 받아 갈 때의 글자 수 — 턴 끝 60초 안이면 완성본) · `end`(턴 끝). 모든 backend가 같은 `Engine._live` 경로를 지나므로 claude·codex·grok 등 함께 남는다.
  - 보는 법: 배포 클론 `~/srv/moonlet/app/server/`에서 `uv run python -m moonlet_server.ccengine.livetrace <세션> [턴]` — 엔진 DB `cc_events`의 text·turn_end 줄과 시간순으로 나란히 보여 준다.
  - 한계: `get`은 서버가 받은 시각이다. 앱이 받은 시각·화면에 드러낸 시각은 남지 않는다 — 앱 쪽 지연은 이 기록으로 가릴 수 없다.
- 그리핀 엔진 `GET /v1/repos`(레포 목록)는 Moonlet #687부터 `?git=true`를 줄 때만 레포마다 `git rev-parse`를 돌려 git 칸을 붙인다 — 이를 청하는 곳은 레포 관리 화면뿐이다(DV-1079, issue #684).
- 그리핀 입력어 추천(다음에 보낼 말을 CLI가 제안하는 기능) 검토 실측(2026-11-21, DV-1428, LEADER-973):
  - claude CLI 2.1.327(구독 로그인)은 `--prompt-suggestions`를 켜도 print/stream-json 모드에서 `prompt_suggestion` 메시지를 보내지 않는다(6가지 설정·13턴). 추천용 추가 모델 호출도 없다. 다시 재기: DV 홈 `python3 bin/dvops.py prompt-sug <ID> var A`.
  - codex·grok·kimi CLI 도움말에는 다음 입력 추천 기능이 없다.
  - claude `--resume` 턴의 `result.total_cost_usd`·`modelUsage`는 대화 누계이고, `usage`만 그 턴 값이다 — 턴 비용을 잴 때 누계를 턴 값으로 읽지 않는다.
- 그리핀 롤플레이(grok) 답 앞 진행 안내 문장(캐릭터 밖에서 장면 진행을 설명하는 메타 문장) 원인(2026-12-03, DV-5508, 기록 ST-311·ST-310):
  - grok backend(`server/moonlet_server/ccengine/backends/grok.py`)는 도구 호출 앞에 쓴 글도 text 이벤트로 내보내 화면에 보인다. 세션 340 1~5턴의 진행 안내 문장은 `tools/rp turn` 호출 바로 앞(같은 ms)의 text 이벤트였다(확인: DV 홈 `python3 bin/dvops.py cc-events 340`).
  - 어긋남(둘 다 남김): LN-312(ST-310)는 "AGENTS.md 금지 지침만으로는 못 막았다 — 출력 단계에서 걸러야 한다"(DV-5474 → DV-5508)고 봤다. DV-5508은 AGENTS.md에 "첫 동작은 rp turn, 그 앞에 한 글자도 쓰지 말라"고 적은 뒤(롤플레이 레포 커밋 `f5c2716`) 세션 342 12턴에서 도구 앞 글이 0번이었다 — 지침을 도구 호출 순서로 구체적으로 적자 잡혔다.
  - 다시 나오면 다음 방법: grok backend에서 롤플레이 세션만 마지막 도구 호출 앞 글을 거른다(맡김 DV-5520).
- 노바 파일 보내기(2026-12-10, DV-10419, 지시 LEADER-1304, 기록 ST-332): 노바가 만든 파일(HTML 보고서 등)을 집주인이 여는 길.
  - 도구: 엔진 MCP(모델이 부르는 도구 서버) `moonlet_share`의 `save_file(name, content)`. 대화 outbox(내보낼 파일 폴더)에 쓰고, 대화에 file 줄(📎 [받기])을 낸다(Moonlet PR #1016, 커밋 `d14e93c`).
  - [받기] 링크는 대화를 그릴 때마다 새로 서명하는 `/api/cc/file` 10분 링크다 — 그래서 시간이 지나 열어도 된다.
  - 운영 실측(다시 고치거나 의심될 때): DV 홈 `python3 bin/dvops.py cc-live-share <ID>` — 시험 노바 대화 한 턴 → 엔진·서버 양쪽에서 링크 받기(200·`text/html`·inline·sandbox 확인) → 시험 세션·outbox 정리.
- 노바 서류 묶음 시험 파일(`novatest_yeonmal_*`, Moonlet issue #1084 확인용, 2026-12-17, DV-14469, 기록 ST-357): 작업 PC가 아니라 **맥미니**에 만든다 — 작업 PC가 켜지길 기다리지 않는다.
  - 만들기: DV 홈 `tools/mk_bundle_files.py` + `files-check nova-put <ID> Downloads`(맥미니 다운로드 폴더에 둠). 치우기: 시험 뒤 `nova-clean`으로 휴지통에 보낸다. 다시 시험하려면 다시 만든다(남아 있다고 가정하지 않는다).
  - 작업 PC를 쓰지 않는 까닭: 2026-12-17 집주인 Windows PC DESKTOP-P6RCEVE(기기 ID `280458f4`)는 켜져 있었지만 노바의 파일 찾기(find)가 매번 10초 안에 다 못 찾아 결과가 0개였다.

## Moonlet 운영 환경 — 운영 맥 메모리·스왑(첫 요청 지연)
- 2026-11-17 운영 맥(맥미니)은 스왑(디스크를 메모리처럼 쓰는 공간) 17.4GB 중 16.6GB가 차 있고 빈 메모리는 약 66MB였다. 이 때문에 쉬던 Moonlet 서버·그리핀 엔진의 첫 요청은 무엇을 먼저 부르든 1~3.5초 걸렸다 — 그리핀 `/api/cc/state`가 가끔 수 초 걸리는 것(Moonlet issue #684)의 주원인으로 봤다. 측정은 DV 홈 `python3 bin/dvops.py cc-time [n] [first] [idle초]`(DV-1079).
- 주원인은 moonlet tf가 아니라 tf 밖 사람 터미널의 claude 세션 하나(pid 86510, 2026-07-14 tmux에서 뜸, 약 40GB)와 부모 없이 남은 `uvx chroma-mcp` 113개(약 6GB)였다. moonlet tf 몫(claude·Gradle·Kotlin daemon 합)은 빌드 중에도 8GB 안팎이다(DV-1083).
- 2026-11-17 DV-1096에서 둘 다 껐다 — 빈 RAM이 0.06GB에서 20.1GB로 늘었다. 다시 메모리가 모자라면 먼저 오래 켜 둔 터미널 claude 세션과 고아 chroma-mcp(`ps`에서 PPID 1, 명령줄 `uv tool uvx ... chroma-mcp`)부터 본다. 정리는 DV 홈 `python3 bin/dvops.py mem cleanup`(DV-1096).
- 메모리를 누가 쓰는지는 DV 홈 `python3 bin/dvops.py mem`(top의 phys_footprint를 묶음별로 합산)으로 잰다. `ps`의 RSS는 스왑으로 나간 몫을 빼서 실제보다 작게 나오므로 쓰지 않는다(DV-1083).

## Moonlet 운영 환경 — AI CLI 업데이트 방식(AI 사용량 [업데이트] 대기)
- 이 맥의 AI CLI는 업데이트할 때 옛 파일을 다루는 방식이 다르다(DV-1173 확인):
  - Claude Code: brew cask가 새 버전 폴더를 깔고 옛 버전 폴더를 지운다(Caskroom에 버전 하나만 남음).
  - Codex·Kimi·OpenCode: `npm install -g`가 `/opt/homebrew/lib/node_modules` 아래 패키지 폴더를 통째로 바꾼다.
  - grok: `~/.grok/downloads`에 새 파일을 받고 링크만 바꾼다 — 옛 파일이 남는다.
  - 그래서 AI 사용량 화면의 자동 업데이트는 대화(턴)가 도는 동안 grok만 빼고 기다린다(grok은 돌고 있는 옛 파일이 지워지지 않으니 바로 해도 된다).
- AI 사용량 업데이트 대기 요청은 `~/srv/moonlet/data/agent-updates.json`에 저장된다(Moonlet PR #722, `agent_updates.py`, DV-1173).

## Moonlet 운영 환경 — 배포 판단 도구(dvops.py)
- DV의 `dvops.py release-due`(배포가 필요한지 판단)는 클라이언트 시험 소스만 바뀐 경우(`**/src/*Test/**` 경로만 달라짐)를 배포 대상에서 뺀다 — 테스트만 고친 머지는 앱 배포를 일으키지 않는다(DV-288).
- 엔진 코드(`server/moonlet_server/ccengine/` 등) PR 머지 뒤 엔진 재시작은 `dvops.py cc-restart <이전 배포 클론 커밋>`으로 한다(설계 AR-30 6.2, 상시 승인 UP-188, DV-377). `dvops.py server-deploy`는 메인 서버만 재시작하고 그리핀 엔진은 건드리지 않으므로, ccengine 코드가 머지됐으면 `cc-restart`를 따로 돌려야 한다(턴이 빌 때까지 최대 15분 기다림, DV-436). — 어긋남(둘 다 남김): 층 규칙(rules.md 2절 "운영 서버 반영", UP-188)은 "DV는 이 순서(서버·엔진 재시작)를 `dvops.py server-deploy`로 한 번에 한다"고 적는다. DV-436 뒤 server-deploy가 엔진까지 맡게 바뀌었을 수 있다 — 지금 동작은 DV 홈 `bin/dvops.py`가 기준이다.
- moonlet-server 로그(`~/Library/Logs/moonlet-server.log`)의 시각: 2026-11-06 Moonlet #327부터 앱 줄 앞에 시각이 붙는다(uvicorn 자체 줄은 여전히 시각 없음, DV-480). 그 전 줄에는 시각이 없어, 그 무렵 사건은 재시작 경계(`Started server process`) 줄로만 전후를 가늠한다(DV-366). 오류가 정확히 언제 났는지는 운영 DB `usage_events.at`(UTC)로 보고, DV는 `python3 bin/dvops.py usage-errors <날짜>`로 읽기 전용 조회한다(DV-301, DV-303). 앞에 시각이 붙은 뒤로는 Moonlet 로거의 `WARNING`·`ERROR`를 줄 맨 앞 글자로 찾으면(`^WARNING` 등) 놓친다(DV-1817).
- moonlet-server 로그의 요청 줄은 2026-10-29(Moonlet PR #72)부터 2026-11-25 08:45(PR #887 반영)까지 남지 않았다(DV-1820). 원인은 `rc_local.py`의 `access_log=False`(issue #886, DV-1817) — `uvicorn.Config(access_log=False)`는 그 서버만이 아니라 같은 프로세스의 `uvicorn.access` 로거 전체를 비운다(DV-1820).
  - 그 기간 로그의 "요청 0줄"·"401 0줄"은 요청이 없었다는 근거가 못 된다(DV-1817, DV-1820). 2026-11-12에도 `/api/cc/sessions/<id>/op/send`를 이 로그에서 찾지 못해 원인 조사를 흉내 낸 시험으로 했다(DV-881).
  - 요청이 왔는지는 이용 기록(운영 DB)으로 본다: `dvops.py auth-codes`·`action-rows`·`owner-log`(DV-1817), `dvops.py requests`(위 그리핀 절).
  - 이용 기록에도 빈칸이 있다: `/agent/`·`/download/` 길과 웹소켓은 남기지 않는다. 이 길들은 이용 기록 0줄도 근거가 못 된다(DV-1817). VPN 노드가 붙었는지는 `dvops.py vpn-nodes`(운영 DB에 등록된 노드 수)로 본다 — 2026-11-25 08:35에 0개(그 시각 값, DV-1817).
- 운영 서버가 언제 재시작됐는지는 배포 클론(`~/srv/moonlet/app`)의 git reflog(`pull --ff-only` 시각)로 알 수 있다 — server-deploy가 pull 직후 재시작하기 때문이다(DV-301, DV-303).
- 배포 클론 `~/srv/moonlet/app`에서 도는 launchd 서비스는 셋이다: 메인 서버(`server`), 그리핀 세션 엔진(`ccengine`), LAN 프록시 Caddy(`lanproxy`, 설정 `ops/caddy/`). 각각 언제 띄워졌는지는 `python3 bin/dvops.py svc-age`로 확인한다(DV-878).
- 집주인 전용 화면(`/api/claude/status` 등)은 DV가 로그인 없이 부를 수 없다. 계산 로직 확인은 `dvops.py claude-quota`(배포 클론 코드를 직접 돌림)로, 운영 프로세스에서 실제로 불렸는지는 `dvops.py owner-log`(마지막 재시작 뒤 상태 코드·경고)로 본다(DV-301, DV-303).
- Moonlet 운영 서버(`~/srv/moonlet`)는 코드 반영 뒤 재시작하면 서버가 응답하기까지 보통도 18.8~22.4초가 걸린다(일시적 지연이 아니라 평소 소요 시간, DV-679 측정). 운영 반영 스크립트의 `/health` 확인 창을 20초로 두면 이 정상 범위와 바짝 겹쳐 타임아웃 실패가 난다 — 실제로 두 차례(LEADER-660 PR #426, LEADER-668 PR #436) 재시작 뒤 확인이 타임아웃으로 실패했다가 몇 분 뒤에는 정상이었다. DV-680에서 `dvops.py`의 `/health` 확인 창을 60초로 늘려 고쳤다.
- 운영 DB(SQLite)를 읽을 때 날짜 비교 함정: DATETIME 열을 바인딩한 문자열 `'9999'`와 비교하면 그 값이 정수로 바뀌어 비교가 늘 거짓이 된다(결과 0줄). "끝 없음" 값은 `'9999-12-31 00:00:00'`처럼 날짜 문자열로 쓴다(DV-2085).

## Moonlet 앱 배포 — 데스크톱 빌드(GitHub Actions)
- `scripts/release-desktop.sh`는 Windows MSI 빌드 GitHub Actions 실행을 이름(`"windows <버전> (<code>)"`)으로 찾아 고른다. 같은 이름의 예전 실행이 남아 있으면 새 실행 대신 그 예전 것을 집어 기다리므로, 예전 실행이 실패였으면 지금 올린 새 빌드와 상관없이 배포가 실패로 끝난다(DV-465, run 42145403631). 다음 데스크톱 배포 전에 같은 이름의 예전 실행이 남아 있는지 먼저 확인해야 한다.
- GitHub Actions 산출물(artifact) 저장 한도가 차면 upload-artifact 단계가 `Artifact storage quota has been hit`로 실패한다(vulpeszerda/moonlet Windows MSI 빌드) — 산출물을 지워도 사용량 재계산에 6~12시간이 걸려 바로 다시 빌드해도 또 실패하고(2026-11-06 세 차례 재발: DV-473→478→479→505), `total_count`(아티팩트 개수)·billing API로도 quota가 풀렸는지 확인할 방법이 없다(DV-514). "기다리는" 대책(release-quota-wait, DV-505)을 세 차례 거친 뒤 네 번째로 근본 대책을 넣었다(PR #346, DV-525) — MSI를 Actions artifact가 아니라 draft 릴리스 자산으로 올려 애초에 quota 한도에 들지 않게 바꿨다(브랜치 시험 run 42230080830 성공, 같은 시각 main 옛 경로 run 42230183841은 여전히 실패해 대조 확인). 이와 함께 데스크톱 버전을 Mac(`version.properties`)·Windows(`version-windows.properties`)로 나눠 센다. 조사 과정 전문은 `archive/2026-11-06-artifact-quota-detail.md`.

## tf 엔진 동작 — board·tickets 출력
- tf 엔진의 human board·tickets 출력(`_row`)에는 trace(흐름 뿌리) 컬럼이 없다. 흐름 단위로 집계·표시하는 moonlet tf 기능(예: UP-161의 열린 흐름 수 타일)은 엔진 issue(trace 컬럼 추가, taskforce-engine#265)가 먼저 끝나야 만들 수 있다(DV-245).
- tf board JSON으로 "멈춤"(실제로 처리가 막힘)을 판정할 때 쓸 수 있는 신호와 없는 신호(DV-1104, LEADER-879):
  - 모듈 항목에는 `paused`·`concurrency`·`backoff_until`(종료 코드 75로 쉬는 중일 때만 있음)·`backoff_attempt`가 있다.
  - 티켓 항목에는 `fail_count`·`run_id`가 없다 — 이 둘은 `tf show`에만 있다.
  - 엔진은 실행이 2번째 실패하면 그 티켓을 dropped로 닫는다. 그래서 2회 이상 실패한 열린 티켓은 생기지 않는다.
  - 엔진은 모듈 `concurrency` 말고도 층 `max_concurrency`(엔진 기본 20, moonlet tf 설정은 10 — 10 유지 결정은 owner-decisions.md LEADER-1107. 2026-11-25 기준 기다리기만 하는 `tf await`도 이 자리를 쓴다, 근본 수정은 엔진 issue #462)와 기기 전체 Claude 세션 상한(다른 tf·그리핀과 나눠 씀)으로 실행을 줄 세운다. 이 두 값은 board에 없다 — 이 때문에 줄 선 티켓은 board만으로 "막힘"인지 가릴 수 없다.
  - board 맨 위 `claude_quota.limited_until`은 Claude 사용량 한도가 풀리는 시각(유닉스 초)이다(한도 정지가 층 전체에 미치는 영향은 위 "사용량 한도(quota) 정지" 절).

## tf 엔진 동작 — 인스턴스 멈춤·다시 켜기(instance pause/resume)
배경: Moonlet 앱의 tf 노드 멈춤·다시 켜기 버튼을 만들며 엔진 코드와 실제 biz-tf로 확인했다(DV-1253, 2026-11-19).
- 멈춤(`taskforce instance pause`, taskforce-engine#448)은 엔진 프로세스를 끄지 않는다. 새 실행·타이머·자동 업그레이드만 쉬고 하트비트는 계속 쓴다.
- 다시 켜기(`instance resume`)는 그 노드의 taskforce CLI로 바로 된다. 그래서 moonlet 노드 자신도 Moonlet 서버가 다시 켤 수 있다.
- 멈춘 노드는 `~/.config/taskforce/nodes.toml`에 `state = paused`로 적힌다. `nodes --all --tree`에는 "(일시 멈춤)"으로 나온다(꺼진 노드는 "(멈춤)").
- 엔진 감시는 멈춘 노드를 응답 없음으로 보지 않는다(biz-tf를 100초 멈춰 확인).
- 멈춘 시각·이유는 `taskforce ticket summary`의 `paused {by, reason, at(ISO +0900)}`에 있다.
- 다시 켠 뒤 업그레이드하는 동안(`instance:resuming`)은 노드 목록·summary에 안 나온다. watch 사건 `instance.resumed` → `instance.resume_upgraded`로만 보인다.
- Moonlet 서버 `tf.Node`: `alive`는 running일 때만 참이고, `paused`·`up`·`resuming` 속성이 따로 있다(PR #741).
- 운영에서 멈춤·다시 켜기 시험: DV `python3 bin/dvops.py tf-pause-try <트리> <노드> <이유> [초]` — 끝에 늘 다시 켠다.

## tf 엔진 동작 — 모듈 홈 안의 별도 .git
- 모듈 홈 안에 별도 `.git` 폴더가 있으면 tf 엔진이 그 홈을 인스턴스 레포 버전 관리에서 건너뛴다(관찰 기록 `vcs.home_skipped`). ST 홈에 옛 `.git`이 남아 2026-11-20부터 12번 건너뛰었다(AU-89 감사). 2026-11-30 DV-4470이 옛 `.git`을 홈 밖으로 옮겼고(UP-360 승인), 다음 엔진 커밋 `9e0ae4f`에 ST 파일 200개가 담겼다. 그 뒤 건너뛰기 0건(ST-306, 출처 DV-4470).
- 결과 글로만 넘긴 일은 끊긴다: 이 `.git` 치우기를 ST-156이 결과에 "Leader에 맡김"이라고만 쓰고 `tf send`를 안 해, 받을 티켓이 없어 18일간 아무도 안 했다(AU-89, 신호 LN-307). 같은 방향의 집주인 결정은 owner-decisions.md "moonlet tf 운영" 절 LEADER-984(못 한 확인은 열린 티켓으로 맡긴다).

## tf 엔진 동작 — tf restart는 시작 환경을 다시 읽지 않는다
- `taskforce run`은 재시작 요청(`tf restart`)을 받으면 `os.execv(sys.executable, sys.orig_argv)`로 **같은 pid·같은 환경 변수**로 다시 뜬다(`cli.py` run, DV-7999).
- 그래서 launchd plist 변경이나 시작 스크립트가 넣는 환경 변수(예: `CLAUDE_CODE_OAUTH_TOKEN`)는 `tf restart`로 반영되지 않는다. `launchctl bootout`→`bootstrap`으로 프로세스를 새로 띄워야 한다(DV-7999). 실제로 1년 토큰 적용 때 이 착각으로 반영을 놓쳤다(LEADER-1273).
- 재시작한 순간은 `.taskforce/events.jsonl`의 `engine.restarting` 줄로 안다. 그 뒤 1초 안에 `engine.started`가 찍힌다(DV-7999).

## tf 엔진 동작 — 새 모듈 설치(tf install)
- `tf install`(새 모듈 설치)은 승인 decision 티켓의 `data.module`이 모듈 이름과 글자 그대로 같아야 받아들인다. 주소처럼 앞에 `/`를 붙이면(`/SentryWatcher`) 거절되니 `SentryWatcher`로 쓴다(DV-1165).
- tf 엔진은 도구 목록이 빈 팩(모듈)을 거절한다. 도구 없는 노바 팩을 설계·머지했다가 운영 시험에서 발견됐다(LEADER-997, 2026-11-22). 허용할지는 tftf가 taskforce-engine issue #772에서 정한다 — 그때까지 팩을 설계할 때 도구를 하나 이상 넣는다.

## Moonlet 운영 환경 — 맥 전체 비밀 토큰 저장소
- 맥 전체 비밀 토큰 저장소는 `~/.secrets/vault.json`(0600, 폴더 0700), 감사 기록 `~/.secrets/vault-audit.jsonl`이다. 값은 `secret get NAME`(`~/.local/bin/secret` → 배포 클론 `scripts/secret`)으로 꺼낸다. 집주인은 Moonlet 앱 전체 → 비밀 토큰 화면에서 넣고 바꾼다(DV-535, 설계 AR-38·UP-214 결정에 따른 구현 — 결정 자체는 위 "운영 설정" 절 참고).
- 2026-11-07 기준(DV-535): `~/.secrets`는 그리핀 세션 엔진의 보호 경로(`ccengine/config.py` `protected_dirs` = `~/srv/moonlet/secrets`)에 들지 않았고, 기존 Moonlet 서버 비밀은 `~/srv/moonlet/secrets`에 있었다. 그 뒤 집주인이 서버 비밀도 `~/.secrets`로 옮기고 보호 경로로 지정하기로 했다(UP-219, owner-decisions.md "운영 설정") — 다 옮겼는지는 ST에 기록이 없다. 지금 상태는 `config.py`에서 확인한다.

## Moonlet 운영 환경 — 부동산계산기 API(calcapi.fran.kr)
배경: 부동산계산기.com 공식 API 41종을 Moonlet 메뉴로 넣는 일(지시 LEADER-1031)에서 DV가 조사했다(DV-1666, 2026-11-24).
- 주소는 `calcapi.fran.kr/v1`, 인증은 `Authorization: Bearer <키>` 헤더다.
- 영구 키는 위 맥 전체 비밀 토큰 저장소(`~/.secrets/vault.json`)의 이름 `MOONLET_REALCALC_API_KEY`에 있다. Moonlet 서버가 환경 변수로 읽는다. 콘솔(키 관리 사이트) 비밀번호는 `REALCALC_CONSOLE_PASSWORD`.
- 영구 키 한도: 1시간 500회·하루 3000회·한 달 50000회(KST 기준).
- 이용 조건: 계산 화면에 출처 표시 의무 — "부동산계산기.com" 글자를 `https://eznm.me/realestate` 링크로, 0.9rem 이상 크기로 보인다.
- 개발 문서(부동산계산기.com/developers)는 curl로 받으면 Cloudflare 봇 확인에 막힌다. Chrome 헤드리스(DV `dvops.py dump-dom`)로 받는다.

## Moonlet 운영 환경 — 토스증권 Open API(토큰·주문 멱등 키)
배경: 주식 메뉴(지시 LEADER-1081, 결정은 owner-decisions.md "기능 범위" 절)를 만들며 DV가 확인했다(DV-1787, 2026-11-25, 스펙 v1.2.28).
- **키(client)당 유효 토큰은 1개다.** 새로 발급하면 앞 토큰은 즉시 `401 token-revoked`가 된다(실측, 스펙과 같음). 같은 키를 쓰는 다른 곳이 있으면 먼저 "누가 토큰을 새로 받았나"를 본다.
- 주문 멱등 키(같은 주문이 두 번 들어가지 않게 붙이는 값) `clientOrderId`는 **10분만 유효하다.** 그 뒤 같은 값을 보내면 새 주문이 된다(DV-1787).
- 주문 목록·상세의 스펙 칸에는 `clientOrderId`가 없다(스펙 v1.2.28, DV-1787).
- 조회 실측 도구(DV 홈): `python3 bin/dvops.py toss who|route|probe`. **`probe`는 토큰을 새로 받아 쓰던 토큰을 끊는다** — 운영에서 쓰는 키로 돌릴 때 주의.
- **조회 응답의 칸은 문서 사본 v1.2.28을 그대로 믿어도 된다**: 실제 응답과 맞대어 다른 곳이 없었다. 본 것은 계좌·보유 요약·매수가능금액·시세·장 운영·종목 목록·종목 정보·일봉·환율이다(DV-1795, 2026-11-25). 이 목록에 주문(매수·매도·취소)은 없다.
- 종목 목록의 `KR_ETC` 시장은 200 응답에 0줄이었다(2026-11-25 한 번 봄, DV-1795).
- 응답을 문서와 다시 맞대는 도구(DV 홈): `python3 bin/dvops.py toss live-check`. 이것도 토큰을 새로 받아 앞 토큰을 끊으므로, `toss guard`가 0일 때만 돌린다(DV-1795).
- 집주인 증권 키는 2026-11-25 운영 DB 표 `stock_credentials`에 1행으로 등록됐다(승인 UP-312). 등록 명령은 다시 돌려도 아무것도 하지 않는다(DV-1795).
- **시세 자료로 받을 수 있는 것의 한계**(스펙 v1.2.28, UX-335, 2026-11-26) — 주식 화면에 무엇을 보일지 정할 때 먼저 본다:
  - 시장 지표(`market-indicators`)는 8종뿐이다: KOSPI·KOSDAQ·한국 국채 2·3·5·10·20·30년. **미국 지수는 없다.**
  - 봉(`candles`) 단위는 1분(`1m`)·1일(`1d`) 두 가지다. 한 번에 최대 200개를 최신순으로 준다.
  - 투자자별 매매동향(`stocks/{symbol}/investor-trading`)은 국내 종목만 된다. 값은 거래량(주) 기준이다. 당일 개인 값은 장중에 `null`이다.

## Moonlet 운영 환경 — 브리핑 해외 기사 번역 비용(실측)
배경: 집주인이 해외 기사를 서버가 Claude 구독으로 번역해 Moonlet 읽기 화면에 보이기로 정했다(UP-300, 결정은 owner-decisions.md 브리핑 절). DV가 구현(PR #808) 뒤 진짜 회차 1번으로 재었다(DV-1679, 2026-11-24). 다음 비용 판단의 기준값이다.
- 회차 1번에 기사 11개를 번역했다. 회차 시간은 166초 → 245초(+79초).
- 번역 출력 토큰은 약 25.9k다. 다른 단계를 모두 합친 출력(74.8k)에 35%가 더해지는 양이다.
- 본문을 못 가져와 번역하지 못하는 출처: bloomberg·ft·hn(Hacker News). 이 출처 기사는 원문 그대로 보인다.
- 회차별 번역을 가르는 법(DV-2085): 브리핑 회차는 기준 시각보다 먼저 시작한다(run 27: 07:00 기준 회차가 06:50에 시작). 번역(`news_translation`·`news_translation_pairs`)은 회차를 ok로 적은 **뒤에** 돈다. 회차별 번역은 회차 기준 시각이 아니라 `started_at` 구간으로 가른다(DV `dvops.py news-pairs`).

## Moonlet 운영 환경 — Sentry(오류 모음 서비스)
- 운영 Moonlet 서버의 Sentry DSN(오류를 보낼 주소)은 위 맥 전체 비밀 토큰 저장소의 이름 `MOONLET_SENTRY_DSN`에 있다 — 금고의 `SENTRY_DSN_SERVER` 값을 복사한 것이다. `server.env`에는 없다(DV-1162, 2026-11-18).
- 운영 서버가 Sentry를 켜면 서버 로그에 `moonlet_server.crash_report Sentry 켬: environment=production` 줄이 찍힌다. 켜졌는지는 `dvops.py server-log-grep "Sentry 켬"`으로 확인한다(DV-1162).
- Moonlet 앱 릴리스 빌드의 Sentry DSN은 `~/srv/moonlet/client.local.properties`의 `moonlet.sentryDsn.android`·`moonlet.sentryDsn.desktop` 줄(금고 `SENTRY_DSN_ANDROID`·`SENTRY_DSN_DESKTOP`)과, Windows MSI는 GitHub 저장소 시크릿 `MOONLET_SENTRY_DSN_DESKTOP`에서 들어간다. 넣는 명령은 DV `dvops.py sentry-dsn-put`(DV-1163).
- DSN이 빌드에 들어갔는지는 값을 보지 않고 확인한다: Android는 `build/generated/.../production/release/BuildConfig.java`의 `SENTRY_DSN`, Mac은 `Moonlet.app/Contents/app/Moonlet.cfg`의 `-Dmoonlet.sentryDsn=` 줄(DV-1163).
- Sentry 조직 `stellaforge`의 청구 주기는 매달 18일에 시작한다(customers API `billingPeriodStart` 2026-11-18). 2026-11 현재 체험 플랜이다(DV-1165).
- Moonlet 서버 pytest가 시험용 예외를 Sentry 프로젝트 `moonlet-server`에 `environment=production`으로 보낸다(Moonlet issue #717). 고치기 전까지는 production 서버 이벤트에 시험이 만든 가짜가 섞이니, 서버 오류를 셀 때 걸러 봐야 한다(DV-1165).
  - 원인과 고침(DV-1169, PR #718): 서버 `main.py`는 import될 때 `app = create_app()`을 부르고 거기서 `init_sentry`가 돈다. 그래서 pytest가 시험을 모으는 시점에 이미 Sentry가 켜져, autouse fixture(모든 시험 앞에 저절로 도는 준비 코드)로 환경 변수를 바꾸면 늦다. 시험에서 Sentry를 끄는 것은 `server/tests/conftest.py` 모듈 맨 위의 `os.environ['MOONLET_SENTRY_DSN']=''`로 한다. 2026-11-18 기록 때 DV-1169는 아직 진행 중이었다(머지 여부는 PR #718에서 확인).
- `moonlet-server` 이벤트의 `release`로는 시험과 운영을 가를 수 없다 — 시험 이벤트도 `release`가 main 커밋이다. 대신 스택(오류가 난 코드 위치 목록)의 파일 경로로 가른다: `~/srv/moonlet/app`이면 운영, `work/wt`·`work/moonlet`이면 DV 시험이다. DV `dvops.py sentry-issues`가 이 경로를 보여 준다(DV-1170).
- `SENTRY_AUTH_TOKEN`(Sentry API 토큰)에는 쓰기 범위가 있다: 이슈 상태 바꾸기(`PUT organizations/stellaforge/issues/<id>/`, `status=ignored`)가 HTTP 200으로 된다. 토큰 범위를 보는 `GET /api/0/`는 `us.sentry.io`에서 404라 범위 확인에 못 쓴다(DV-1170).
- **이벤트에 실리는 것**: 2026-11-25 PR #879(`d118d48`)부터 Moonlet 서버의 Sentry 이벤트에는 지역 변수·요청 본문·쿼리·명령 인자·SQL 값이 없다. **예외 문구와 ERROR 로그 글은 그대로 나간다**(DV-1788. 기록 때 DV-1788은 진행 중이었고, 운영 서버 반영 여부는 티켓에 없었다).
- 이벤트에 비밀 꼴 칸이 있었는지는 DV `dvops.py sentry-leak-scan <프로젝트>`로 본다. 값은 보이지 않고 건수·날짜만 나온다(DV-1788).

## Moonlet 운영 환경 — DV 실행 권한(샌드박스)
- DV 실행에서 `scripts/ui-snapshot.sh <홈 안 폴더>`는 돌아간다(2026-11-05, DV-374). 막히는 것은 따로 있다: 환경변수를 명령 앞에 붙이는 형태(`MOONLET_UI_SNAPSHOT_DIR=… uv run …`), Android emulator 명령, `~/.claude/settings.json` 읽기, 시험용 엔진 스모크 스크립트(`uv run python <파일>`) — 모두 권한으로 거절된다(DV-372, DV-374). 홈 밖(`/tmp`) 파일은 diff·grep이 막히므로 스냅샷·임시 파일은 늘 홈 안 폴더에 쓴다. 화면 JSON을 뽑아야 하면 임시 pytest 파일로 짜면 된다(DV-372).
- Ikran(stella-forge/ikran) 읽기 전용 클론은 DV 홈 `work/ikran-ro`(depth 1)에 있다. `gh repo clone`은 DV 권한으로 된다(AR은 막혔음)(DV-372).
- DV의 헤드리스(사람 없는 자동) 실행에서 ping·traceroute·arp·route get·scutil·networksetup·ipconfig·curl·socketfilterfw·plutil·defaults read(시스템 파일)·Python 소켓 연결이 전부 "승인 필요"로 막혀, 사람이 없으니 승인할 길이 없다. ifconfig·netstat·lsof·ps·whoami·ls·cat(홈 안)·git·mkdir은 막히지 않는다. `.claude/settings.local.json`에 Bash 허용 목록을 써서 넓히려는 것도 쓰기 승인이 필요해 막힌다(의도된 보안 경계로 보임). 그래서 능동적 네트워크 확인(traceroute·ping·curl·방화벽 상태 등)이 필요한 읽기 조사(ops investigate) 티켓은 이 제한에 걸린다 — 사람이 직접 명령을 돌려 결과를 주거나, 허용 범위를 넓히는 결정이 있어야 한다(DV-475).
- DV 실행에서는 운영 주소 curl(`https://moonlet.stella-forge.com`, `http://127.0.0.1:8790`)과 `~/srv/moonlet` 읽기도 권한 확인에 막혀, DV가 운영 응답 시간(ms)을 직접 재지 못한다(2026-11-12). 운영 ms는 이용 기록 요약 `~/srv/moonlet/data/usage/latest.md`(Leader가 읽음)나 서버 로그로 본다(DV-922). — 어긋남(둘 다 남김): 2026-11-06 DV-497은 DV 샌드박스에서 `curl https://<도메인>/cdn-cgi/trace`가 된다고 적었다(아래 "네트워크 지연 조사 방법" 절). DV 권한 목록이 그 사이 바뀌었을 수 있으니, curl이 되는지는 그때그때 DV 실행에서 확인한다.
- DV가 adb·emulator를 직접 못 쓰는 것도 같은 권한 제한(agent.toml allowed_tools)이지, 맥미니에 도구가 없는 것이 아니다 — Android SDK(~/Library/Android/sdk)에는 에뮬레이터·arm64 android-36 시스템 이미지·AVD moonlet_pixel이 이미 있고 HVF 가속도 된다. DV는 허용된 `python3 bin/dvops.py android shot …` 래퍼(Moonlet `scripts/android-shot.sh` 실행)로 에뮬레이터를 쓴다(DV-596).
- 모든 모듈 공통: 무인 실행에서 홈(작업 디렉터리) 밖 Write는 막히지 않지만, 홈 밖 `rm`은 "작업 디렉터리 밖 승인 필요"로 막힌다. 그래서 홈 밖에 잘못 만든 파일은 모듈이 스스로 지우지 못한다 — 홈 밖에는 쓰지 않는다. 실제로 DV가 층 공용 `notes/`에 만든 파일을 DV·Leader 모두 지우지 못했다(2026-12-03, AU-96, 기록 ST-319).

## Moonlet 운영 환경 — 데스크톱 실제 창 확인(desktop-shot·windows-try)
- 데스크톱 Moonlet 실제 창은 집주인 Windows PC(DESKTOP-P6RCEVE)의 Moonlet을 DV의 moonlet-rc(원격 조종)로 찍어 볼 수 있다: 배포된 앱은 `python3 bin/dvops.py desktop-shot <ID>`, 머지 전 코드는 `dvops.py windows-try <브랜치>`로 띄운 뒤 찍는다. PC가 켜져 있고 원격 조종이 허용돼 있어야 하며, 사람이 2분 안에 PC를 쓰고 있었으면 기다린다. 이 맥미니에서 DV 실행은 macOS `screencapture`를 쓸 수 없다(agent.toml 실행 권한 밖, launchd 실행에 화면 기록 권한도 없음) — 데스크톱 화면 확인은 늘 moonlet-rc 경로로만 된다. UX 모듈은 moonlet-rc 권한이 없어 데스크톱 실제 창 확인은 DV가 한다(DV-827).
- `windows-try`의 한계(위 문장을 좁힘): 시험 앱에 APPDATA(Windows의 앱 데이터 폴더)를 따로 주면 로그인 화면만 뜬다. 2026-11-24 PR #860부터 세션 토큰이 APPDATA 안 `Moonlet/session.dpapi`에 있어서다. 로그인 뒤 화면은 깔린 앱이 업데이트된 뒤 `pc-idle-wait`의 최소 버전 인자로 기다려 확인한다(DV-1884).

## Moonlet 운영 환경 — Android 에뮬레이터 화면 캡처(android-shot.sh)
- `scripts/android-shot.sh`(DV는 `dvops.py android shot …`으로 부름)는 시험 서버(개발용 로그인·가짜 세션 엔진)와 `-read-only` 헤드리스 에뮬레이터(포트 5584)를 띄워 `moonlet://<화면>`을 키보드를 연 채 찍는다. AVD에는 배포본이 깔려 있어 서명이 디버그 APK와 달라, 매번 기존 앱을 지우고 디버그 APK를 설치해야 한다(에뮬레이터가 `-read-only`라 이 설치는 AVD에 남지 않는다, DV-596).
- `android-shot.sh --no-build`를 쓰려면 그 APK가 시험 서버 주소로 미리 빌드돼 있어야 한다 — `dvops build gradle`에 `-Pmoonlet.apiBaseUrl.android=http://10.0.2.2:8791 -Pmoonlet.lanApiBaseUrl= -Pmoonlet.tailnetApiBaseUrl=`을 안 주면 개발용 이메일 로그인이 빠져 4/5 단계(로그인)에서 멈춘다(DV-753).
- `android-shot.sh`가 `@<글자>`로 누르는 동작은 uiautomator가 읽은 글과 정확히 같은 문자열을 찾는데, 그리핀 목록 줄(ListRow)의 한글 제목은 `keepWords`가 단어 사이에 WORD JOINER(U+2060, 보이지 않는 글자)를 끼워 넣어 글자가 안 맞는다 — 세션은 이름으로 못 찾으니 링크(`admin.cc/session?s=<번호>`)로 연다(DV-753).
- Moonlet Android의 FloatingAction(ExtendedFloatingActionButton) 글자는 uiautomator 덤프에 안 잡힌다(NAF 노드 — text·desc가 빈 채로 나옴). 그래서 `android shot`에서 FAB는 `@<글자>`로 못 누르고 `!x,y` 좌표로 누른다 — 폰 1080x2400 기준 오른쪽 아래 FAB는 약 (871, 2221)(DV-907).
- 주식 지문을 이어 보는 도구(DV 홈): `python3 bin/dvops.py android stockkey <worktree> <출력>`이 시험 서버(가짜 토스)와 에뮬레이터로 주식 지문의 등록·시험·주문을 차례로 본다. 앱은 Google 로그인만 가짜로 바꾼 임시 worktree의 디버그 APK를 쓴다(DV-1799, 2026-11-25). 지문·칩 증명을 쓰기로 한 결정은 owner-decisions.md 주식 메뉴(UP-311·UP-317).
- **에뮬레이터의 칩 증명은 운영 검사를 통과하지 못한다**: 에뮬레이터(Android 16)의 증명은 소프트웨어 수준이라 값이 `softwareEnforced`에만 있고, 운영 검사에서는 root로 거절된다(티켓 글 그대로 — 루트 인증서인지 개조(루팅)인지는 적혀 있지 않다). 우리 열쇠의 증명 값은 504=2이고 503·505는 없다(DV-1799, 2026-11-25).

## Moonlet 클라이언트 — Gradle 빌드 시간·캐시(worktree 사이 공유)
- Moonlet client의 로컬 Gradle build cache(`~/.gradle`)는 worktree 사이에 공유된다 — 새 worktree에서도 main과 같은 작업은 FROM-CACHE로 바로 끝난다(2026-11-10 실측, DV-678).
- 새 worktree 첫 빌드는 설정(configuration) 단계에 약 45초(iOS klib 의존성 해석이 37초)가 들지만, 같은 폴더를 다시 쓰면 configuration cache로 이 단계가 0초가 된다(DV-678).
- `shared:ui` jvmTest 전체는 약 70초, 관련 시험 하나만 돌리면 약 11초 걸린다. `assembleDebug`는 APK로 묶는 단계가 약 1.5분 걸리므로, android 컴파일만 확인할 때는 `compileDebugKotlin`으로 줄여도 된다(DV-678).
- DV의 Gradle 실행은 `python3 bin/dvops.py build gradle|snap`으로만 한다(빌드 자리 2개, 고정 빌드 worktree `work/build/b1`·`b2`, DV-678).
- DV 빌드의 Gradle daemon은 10분 쉬면 내려간다(idle timeout 10분, 메모리 상주를 줄이려고 DV-1083에서 정함). 새 daemon으로 하는 빌드는 살아 있던 daemon보다 중앙값 약 30초(5%) 느리다(DV-1083).

## Moonlet 앱 — 키보드(IME) 여백 중복과 스냅샷 한계
- Moonlet 앱 뿌리(MoonletApp)의 `safeDrawingPadding()`이 이미 키보드(IME) 높이만큼 본문을 줄인다. 그 안의 화면이 키보드 높이를 또 여백으로 주면 두 번 든다. 겪은 두 꼴:
  - `WindowInsets.ime` 높이를 또 더함 → 키보드 높이만큼 빈칸(그리핀 입력창, PR #252).
  - Android `WindowInsets.safeDrawing`(=appSafeInsets)의 아래 값에는 키보드 높이가 이미 들어 있는데 `asPaddingValues()`로 그대로 씀(`asPaddingValues`는 이미 쓴 inset을 빼 주지 않음) → 입력창·세션 필터창이 화면 위쪽까지 튐. 키보드를 뺀 safeBottom을 써야 한다(DV-593).
  - 시험으로 잡으려면 KeyboardInsetTest처럼 `LocalExtraInsets` 아래 값 = max(내비게이션 바, 키보드), `LocalKeyboardInsets` = 키보드로 흉내 낸다 — 아래 값을 0으로 흉내 내면 못 잡는다(DV-593).
  - 화면 스냅샷(`scripts/ui-snapshot.sh`)의 키보드 장면(`*.ime`)은 화면 높이만 줄여 그린 것이라 실제 IME inset 버그를 재현하지 못한다(DV-404).
- `scripts/ui-snapshot.sh`를 작업본 두 곳에서 동시에 돌리면 같은 Gradle 데몬을 같이 써서 출력 폴더(MOONLET_UI_SNAPSHOT_DIR)가 서로 섞인다(전·후 비교 그림이 같아짐) — 전·후 그림은 차례로 하나씩 그려야 한다(DV-494).
  - 같은 UX view(UX 모듈이 화면을 그려 보는 작업 자리)에서 view-sync와 스냅샷이 겹쳐 돌면 스냅샷 `jvmTest`가 `EOFException`으로 깨질 수 있다(추정). UX-440이 둘을 겹쳐 돌린 때 이 오류가 났고(AW-518), 같은 커밋 `9f5af31`을 DV 빌드 자리에서 혼자 돌리면 통과했다(PNG 290개, AW-531). 같은 `EOFException`이 다시 나면 코드보다 실행 겹침부터 본다(DV-14335).
- `scripts/ui-snapshot.sh`는 그리핀 알파의 넓은 창 두 칸(2-pane) 그림(GriffinDesktopTest, 출력 `build/griffin-desktop/`)을 찍지 않는다 — 두 칸 화면은 지금 스냅샷 도구로 눈으로 점검할 수 없고, 코드(테스트 단언)로만 점검된다(커밋 5839147 기준, UX-131).
- `scripts/ui-snapshot.sh`는 만화 리더 데스크톱 장면(ComicDesktopTest — `reader-comic-two-*`·`reader-comic-view-*`·`reader-comic-keys`, PR #1022)도 찍지 않는다. 이 장면은 `python3 bin/dvops.py build gradle <ID> <W> --snap-dir <work 아래 폴더> :shared:ui:jvmTest --tests *ComicDesktopTest`로 따로 찍는다(약 12초, origin/main 1ce6842 기준, DV-12123).
- `dvops build snap`은 돌릴 때마다 서버 화면 JSON을 새로 만든다. 그래서 시각이 든 화면 약 55개는 코드가 같아도 그림이 달라진다(PNG 510장 바이트 다름). 앱 코드만 바뀐 PR의 전·후가 같은지 보려면: before의 json을 snap-input으로 복사 → `dvops build gradle --snap-dir`로 새 코드로 다시 그림 → `snap-same`으로 바이트 비교(DV-1237: 1,810장 모두 같음).
- Moonlet 클라이언트 JVM 시험(ImageComposeScene, 기본 Dispatchers.Unconfined)에서 stick_bottom 대화 화면의 입력창 위치가 여러 프레임에 걸쳐 바뀌면, rememberStickBottom의 scrollToItem이 배치(layout) 도중 불려 `performMeasureAndLayout called during measure layout` 예외가 조용히 삼켜지고 그 뒤 애니메이션이 멈춘다. 대화 화면에서 입력창 아래 여백을 애니메이션하는 변경은 이 점을 고려해야 한다(DV-579에서는 대화 화면만 바로 숨김으로 둠). 원인은 `Dispatchers.Unconfined`가 LaunchedEffect를 배치 도중 바로 돌리는 것이라, 전환 중간 프레임을 그리는 시험(ShellSnapshotTest.drawPaneTransitions처럼 칸 폭이 바뀌는 동안 여러 프레임을 그리는 경우)에서는 기본 실행기 대신 Executor 큐 실행기를 주고 render 사이에 큐를 비워야 한다. 앱 실행기(실제 앱)에서는 이 문제가 생기지 않는다(DV-724).
- Compose 데스크톱 `ImageComposeScene` 시험에서 터치 누름(press)은 입력 칸 포커스를 놓고, 마우스 끌기(drag)는 `horizontalScroll`을 움직이지 않는다 — 가로 스크롤 시험은 `PointerEventType.Scroll`(scrollDelta x)로 해야 한다(DV-608).

## Moonlet 운영 환경 — Cloudflare Tunnel
- Moonlet 앱 업데이트 다운로드가 느린 원인은 Cloudflare Tunnel(cloudflared)이 쓰는 QUIC(UDP) 경로로 보인다(추정) — 서버 코드·파일 크기·집 회선이 아니다. 같은 파일이 로컬에서는 약 493MB/s, 집 회선은 업/다운 400Mbps대인데 공개 주소로는 0.6~2.1Mbps로 들쑥날쑥했다(0.6Mbps면 전체 약 18분). cloudflared metrics에 QUIC 패킷 reordering·timeout이 있어 ISP의 QUIC/UDP 억제로 추정했다(DV-259, DV-260, 2026-11-03).
  - 설정이 최근 바뀌어 생긴 일이 아니다: cloudflared 프로세스·config.yaml은 2026-10-15 20:53부터 그대로였고, 그 시각에 Android 기본 API 주소를 공개 주소로 바꾼 커밋(0a2fa23)부터 이 경로를 탔다. 눈에 띈 것은 실사용이 10-27에 시작되고 11-02~11-03 17시간에 Android 6개 버전이 몰렸기 때문이다(DV-260).
  - 대책 후보였던 `~/.cloudflared/config.yaml`의 `protocol: http2`는 시험하지 않았다 — 집주인이 QUIC 그대로 두기를 골랐다(UP-172, owner-decisions.md "운영 설정").
  - 이와 따로, 밖에서의 지연은 요청이 Cloudflare LAX 엣지로 가는 탓이다(DV-496, 아래 "네트워크 지연 조사 방법" 절). 직접 경로(LAN·Tailscale)는 아래 "LAN 프록시" 절.

## 네트워크 지연 조사 방법 — 경로를 먼저 맞춘다
- 두 네트워크 요청의 속도·지연 차이를 보고 원인을 해석하기 전에는, 둘이 같은 경로(엣지 위치 등)로 가는지부터 확인해야 한다 — 안 그러면 경로 차이를 로컬 네트워크(공유기 NAT 등) 문제로 잘못 돌릴 수 있다. 2026-11-06 DV-492가 1.1.1.1과의 connect 시간 차이 130ms를 hairpin NAT 문제로 해석했다가 사람이 정정했다(LEADER-522/526) — 실제로는 `cdn-cgi/trace`의 colo(Cloudflare 엣지 위치)가 moonlet 도메인은 LAX, 1.1.1.1은 ICN으로 서로 달랐을 뿐이었다. 재조사는 DV-496.
- 확인 방법: `curl https://<도메인>/cdn-cgi/trace`로 colo 값을 맞대 본다. DV 샌드박스에서는 ping·traceroute가 막혀 있어도 이 curl은 된다(DV-497).

## 운영 환경 — GitHub SSH 인증
- GitHub SSH 인증(`git@github.com`, 포트 22)은 레포와 상관없이(DV-329, DV-335) 간헐적으로 Permission denied(publickey)를 내는 문제가 있었으나(성공률 약 40~60%, 로컬 키·설정 문제 아님, HTTPS는 항상 성공), 엔진 PR #277(taskforce-engine#276, 머지 커밋 5293387, 2026-11-04)이 git ls-remote·pip install git+ssh 양쪽에 5초 간격 3회 재시도를 넣어 고쳤다 — 그 뒤로 설치본을 main으로 force-reinstall 하면 보통 재시도 안에서 성공한다(DV-333). 다시 겪으면 먼저 재시도하고, 그래도 안 되면 HTTPS로 가른다. 조사 과정 전문은 `archive/2026-11-04-github-ssh-detail.md`.

## Moonlet 소스 관리 — PR 머지
- 2026-11-06 Moonlet PR #286(DV-432)을 squash로 머지했을 때, 그 사이 main에 들어간 #280·#281·#283·#284·#285가 사라졌다(오래 산 브랜치가 그 PR들이 반영되기 전 main을 기준으로 떠 있었기 때문). #287이 3-way 머지로 다시 합쳐 복구했다. 오래 산 브랜치를 머지한 뒤에는 머지 커밋의 `git show --stat`이 그 PR 파일만인지 확인해야 한다(DV-443).

## Leader 절차 — incident 중복 조사 방지
- 같은 엔진 이상(GitHub SSH 실패로 tf 업그레이드가 막힘)이 incident(엔진 이상 알림)로 7번 들어왔고, 그때마다 새 incident ID가 붙어 /DV 조사가 4번 중복으로 생겼다. Leader는 같은 사건인지를 incident ID가 아니라 제목·원인으로 판단하도록 플레이북을 고쳤다: 같은 사건의 /DV 조사가 열려 있으면 새 조사 대신 `tf block`으로 그 뒤에 서고, 이미 끝났으면 그 결과로 답하며, 조사 뒤에도 같은 사건이 다시 오면 @up에 알린다(Leader `MODULE.md` "받는 일 > incident", LEADER-431).

## Leader 절차 — 원 지시 갱신이 넘김 전에 안 잡히면 빠짐
- 원 지시 티켓에 새로 붙은 comment·사람 note를 Leader가 하위 티켓(/DV 등)을 만드는 시점에 다시 확인하지 않으면, 그 내용이 하위 티켓에서 빠진다. 2회 확인: LEADER-439(첫 넘김 DV-368을 만들 때 새 comment를 안 보고 빠뜨려 DV-371로 다시 보냄), LEADER-463(실행 시작 24초 뒤 온 사람 note를 보내기 전 다시 안 읽어 DV-428에서 빠짐 — 사람이 LEADER-486으로 같은 지시를 다시 함). 2회째 뒤 Leader MODULE.md에 "보내기 전 점검" 줄을 넣음(LN-173).
- close-on-done(완료 즉시 닫혀 다시 안 깨어남) 티켓은 완료 이후 늦게 온 note를 반영할 기회가 구조적으로 없다 — 위 LEADER-463이 이 경우였다. 엔진 개선으로 제안됨(DV-445, LN-173).

## Leader 절차 — 그리핀 bash_writes 오탐, 세 번째 재발로 소급 연결(재발 추적용)
- 그리핀(Moonlet 안 개인 비서 기능) 셸 명령 감시 `bash_writes()`의 "모르는 명령 = 쓰기" 오탐 판정 기본값이 LEADER-627·663·682로 세 번 반복됐다 — 매번 집주인이 먼저 발견했다. 근본 대책(기본값을 다시 볼지 판단)은 Leader가 DV-729로 진행 중이다(2026-11-10, LN-211).
- LEADER-627·663은 ST·LN 장부에 이전까지 한 번도 기록된 적이 없었다 — LN-209가 LEADER-682를 "1회째"로 적어 되풀이 감지를 놓쳤고, LEADER-682 신호(LN-211)로 세 건이 처음 소급 연결됐다. 위 incident 중복 조사 절(LEADER-431)과 같은 종류의 함정(같은 사건을 매번 "처음"으로 봄)이 record 경로에도 나타난 사례다.

## Leader 절차 — IssueWatcher가 다른 모듈이 맡은 issue를 다시 넘김(재발 추적용, 3회)
- IssueWatcher(Moonlet GitHub issue 감시 스크립트 모듈)가 다른 모듈이 이미 맡은 Moonlet issue를 멈춘 것으로 잘못 보고 DV에 다시 넘긴 일이 3회 있었다: LEADER-373(DV ops 티켓이 맡은 issue), LEADER-376(DV ops가 직접 올린 #166), LEADER-824(/UX가 DV에 직접 보낸 DV-960이 맡은 #571 → DV-971 중복).
- 매번 그 발송 경로 하나만 막았다(DV-232, DV-973 issue 본문 담당 표시). LN이 담당 표시를 DV가 받을 때 쓰게 하자고 LEADER-846으로 제안했다(2026-11-17, LN-235). 다음에 또 나면 4회째로 센다.

## Moonlet 이용 요약·오류 조사
- Moonlet 주간 이용 요약(`~/srv/moonlet/data/usage/latest.md`)은 7일 이동 창이라 같은 오류가 다음 요약들에도 다시 "새 오류"로 보인다. 어느 날 생긴 것인지는 `daily/<날짜>.md`(전날 대비)로 가린다(DV-233).
- Moonlet 앱의 `MoonletApi.request()`는 코루틴 취소까지 `ApiException(0)`으로 감싼다 — 그래서 화면을 떠나면서 취소된 요청이 서버 오류가 아닌데도 `client_error network`로 기록된다(2026-11-04 기준, Moonlet issue #214, DV-301, DV-303).
- Moonlet 이용 기록의 화면 머문 시간(`screen_time`)은 클라이언트 `TrackScreen`(Compose `DisposableEffect`)이 화면에 들어올 때부터 떠날 때까지 잰다. 앱이 배경으로 가도 멈추지 않고, 30분이 넘을 때만 버린다(커밋 `6d03863` 기준). 그래서 앱을 여는 첫 화면(home)에 배경에 있던 시간이 몰려 평균 머문 시간이 부풀려 보인다 — 화면별 머문 시간으로 점검할 화면을 고를 때 주의한다(UX-181, 고침은 DV-952에서 진행 중).
  - 반대로 노바 대화 화면의 짧은 머묾(5초 미만)은 대부분 떠남이 아니라 지나감이다. `chat` = 노바 이전 대화 목록(서버 기록 `admin.cc`), `chat/new` = 노바 새 대화(`admin.cc/new`)이고, 주식·브리핑·계산기 앱 바의 [노바]가 `chat/new`를 연다. 11-26~12-02 `chat` 5건·`chat/new` 5초 미만 6건 중 실제로 떠난 것은 계산기→`chat/new`→계산기 1건뿐이었다. 나머지는 새 대화→이전 대화 목록→지난 대화로 건너가거나 뒤로 나온 것이다. 판정 명령: `python3 bin/dvops.py stay-buckets <시작> <끝> chat/new`(DV-5705, ST-312).
- Android `client_error network`가 몇 초~15초 간격으로 쌓이면 먼저 폰 쪽 끊김을 본다 — 스스로 다시 받는 화면은 폰이 오프라인인 동안 실패할 때마다 하나씩 남겨, 서버 재시작이 없어도 늘어난다. 확인된 화면: `admin.cc/session`(그리핀 대화, 몇 초 간격, DV-947), `admin.remote`(원격 조종 v93~, 15초 간격, DV-1142).
  - 가르는 법(화면 가리지 않음): 오류 뒤 3초 안에 앱이 낸 `net_route` probe(경로 확인)가 public까지 네 경로 모두 0(성공 없음)이면 휴대폰 자체 회선 끊김이다 — 서버·재시작 탓이 아니다. 확인 명령: `python3 bin/dvops.py action-rows "<오류 시각>" "<시각+1분>" % probe`(DV-1691, 2026-11-24).
- `client_error http`(주로 502)가 배포 클론 pull(운영 서버 재시작) 뒤 몇 초~20초 안에 몰려 있고 그 사이 서버 자기 기록에 5xx·요청이 없으면, 재시작 중 앞단(Cloudflare Tunnel)이 돌려준 짧은 오류다. `dvops.py usage-errors <날짜>`로 오류 시각과 pull 시각을 맞대 가른다(DV-769, DV-1030. DV-1254의 2026-11-19 사례는 2~8초 안). 2026-11-25 08:45 전 서버 로그의 "요청 0줄"은 근거가 못 된다(위 dvops.py 절) — 이용 기록으로 본다.
  - PR #501(11-11)부터 Android는 읽기 요청이 502·503이면 1.5초 뒤 한 번 재시도한다 — 11-12까지 몇 건 남았지만 11-13 이후 v86~v88에서는 재시작이 20번 넘게 있었어도 0건이다(DV-1030).
- 이용 요약의 `GET /api/cc/file` 응답 시간(ms)은 서명 링크로 파일을 끝까지 스트리밍한 시간이다(기기 ID 없음 — 브라우저에서 연 것). 느린 API로 보지 않는다(2026-11-16, DV-947, Moonlet #607).
- 이용 기록의 응답 시간(`usage_events.ms`)은 서버 `UsageMiddleware`가 요청 시작~응답 끝을 `perf_counter`로 잰 값이라, 휴대폰이 요청 몸통을 보내는 시간까지 들어간다. 그래서 큰 업로드는 서버가 멀쩡해도 느린 API로 잡힌다(DV-2643).
  - 그리핀 첨부 upload는 8MB 조각(base64로 약 11MB 요청)이라 휴대폰 회선이 약 3Mbps면 한 요청에 30초쯤 걸린다. 사례: 2026-11-24 13:16~13:17 `admin.cc/new` upload 3번(각 약 30초)은 25MB APK 하나를 3조각으로 올린 것이었다(이용 요약 11-20~11-26의 새 세션 p95 29.8초, DV-2643).
- Moonlet 전체 화면(`home/all`)은 그리핀 상태(cc state)를 함께 읽는다 — 그리핀 상태 읽기가 느리면 전체 화면 응답도 같은 초에 느려진다. 이용 요약에서 전체 화면 p95가 높으면 그리핀 상태 쪽을 먼저 본다(2026-11-18, DV-1142).
- Moonlet 배포 상태 화면(`home/deploy`)은 서버 재시작 직후 대기 목록 캐시가 비어 있어 첫 열기가 `git fetch`를 기다린다(Moonlet #708 전까지). 재시작 직후 한 번 느린 것은 이 때문이다(2026-11-18, DV-1142).
  - 같은 화면은 `release_queue` 캐시로 그려서, 게시(배포) 직후 첫 열람에는 이미 배포된 "기다리는 변경"과 [지금 배포] 버튼이 낡은 채 보일 수 있다. 그때 누르면 "배포를 기다리는 변경이 없어요"(400)로 거절된다 — 고장이 아니라 낡은 목록이다(11-17 20:21 사례, DV-1691은 추정으로 적음).

## Moonlet 운영 환경 — 기기 푸시(FCM)와 ack
- 서버의 기기 푸시 ack(기기가 받았다는 응답)는 채팅 메시지 전달(`deliveries`)에만 기록된다. 메시지 kind는 배포 알림 `app_update`뿐이라 ack 표본은 배포 때만 생긴다. 질문·작업 완료·지우기 푸시는 ack가 없고 로그의 `FCM sent`만 있다(2026-11-19, DV-1036).
- 만료로 안 보낸 푸시 수는 `PushSender.stats`의 `expired` 메모리 카운터뿐이다 — 로그·DB에 없고 서버를 재시작하면 사라진다(DV-1036).
- 푸시 전후 비교는 DV 홈 `python3 bin/dvops.py push-ack <경계 KST> <전 일수>`로 한다(읽기 전용, DV-1036).

## Moonlet 운영 환경 — LAN 프록시(집 Wi-Fi 직접 연결)
- DV-486에서 맥미니에 LAN(집 Wi-Fi) 경로를 추가했다: Caddy(launchd `com.stellaforge.moonlet.lanproxy`, 실행 파일·인증서 `~/srv/moonlet/caddy/`, 설정은 배포 클론 `ops/caddy/Caddyfile`, 로그 `~/Library/Logs/moonlet-lanproxy.log`) → `127.0.0.1:8790`. 바꾸기·지우기는 DV 홈에서 `python3 bin/dvops.py lan dns-set <IP>` / `dns-del`.
- **(2026-11-07, DV-599, PR #380·#381, UP-221) LAN 경로 이름이 둘로 늘었다** — 집 공유기가 둘(A·B)이라 맥미니가 유선(B)과 Wi-Fi(A) 두 주소를 동시에 갖는다: `lan.moonlet.stella-forge.com` → `192.168.0.3`(유선, 공유기 B), `lan-a.moonlet.stella-forge.com` → `172.30.1.58`(Wi-Fi, 공유기 A). Caddy가 둘 다 `:8443`에서 받고, 앱은 둘을 동시에 확인해 먼저 닿는 쪽을 쓴다. `net_route` 이벤트의 target 값도 `lan`·`lan-a`로 구분한다.
- 2026-11-06 맥미니에서 잰 값(당시는 `lan` 하나, Wi-Fi `172.30.1.58`): `/health` 중간값 LAN 7ms vs Cloudflare 747ms, `/download/desktop`(82.9MB) LAN 0.3초(283MB/s) vs Cloudflare 5.5초(15MB/s) — 집 안에서는 LAN 경로가 훨씬 빠르다.
- **(2026-11-09, DV-617, PR #393, LEADER-613) 집 밖에서도 맥미니로 직접 붙는 Tailscale 경로를 추가** — Moonlet 앱의 ServerRoute 직접 경로 순서는 LAN(`lan`·`lan-a`) → Tailscale(`ts.moonlet.stella-forge.com:8443`, 맥미니 tailnet IP `100.97.142.127`) → 공개(Cloudflare)다. 모두 함께 1.5초 안에 확인하고(Tailscale만 뒤에 3초 — 아래 DV-665), LAN이 모두 실패할 때만 Tailscale을 쓴다.
  - 이 경로는 휴대폰에 Tailscale이 켜져 있어야 이어지는 것으로 보인다(DV-665·DV-779 실측이 휴대폰 Tailscale을 전제함). 앞서 여기 있던 "가족 기기에 Tailscale 설치가 필요 없다"는 받은 기록(raw ST-118)에 없는 말이라 뺐다(2026-11-25 ST-283) — 집주인의 "가족 기기마다 설치" 거절(UP-208)을 피해 가는 길이라는 근거로 쓰지 않는다.
  - 2026-11-09 맥미니에서 잰 `/health`: Cloudflare 경로 약 1.0~1.5초(LAX 엣지), 맥미니 자기 tailnet IP 경유 Caddy 약 0.01~0.15초(휴대폰 RTT 제외).
  - 로컬 서버로 Android APK를 만들 때는 `-Pmoonlet.lanApiBaseUrl=`과 `-Pmoonlet.tailnetApiBaseUrl=`을 둘 다 비워야 운영으로 새지 않는다.
  - (2026-11-10, DV-665) 휴대폰 Tailscale은 쉬던 길을 확인할 때마다 다시 열어야 해서 `/health` 확인이 0.3~1.5초 걸린다(실측) — 그래서 ServerRoute의 Tailscale 확인 제한을 3초로 두었다.
  - (2026-11-11, DV-779) 휴대폰(기기 91995e3c)의 Tailscale 경로는 11-10 09:44:53 KST 마지막 성공 뒤로 v68(PR #431 전)부터 계속 실패했다 — **PR #431 코드가 원인이 아니다.** 맥미니 쪽 tailscaled는 11-09 19:33부터 재시작 없이 떠 있고 tailnet IP로 `/health` 200을 준다 — 서버 쪽은 정상이라 휴대폰 쪽 Tailscale이 꺼져 있는 것으로 추정한다(기기 미확인). net_route로 "집 밖" 판정할 때 LAN(lan·lan-a) 성공을 ts 실패의 원인 근거로 세면 안 된다 — 그 LAN 성공은 집 안에서 잡힌 것이다(11-10 11:46~11-11 12:45 확인 148번 중 90번이 LAN 성공). 맥미니 tailscaled 시작 시각은 `tailscale status`(DV 실행 권한에 막힘) 대신 `/var/run/tailscaled.socket`의 path-mtime으로 본다(dvops.py).
- `net_route`(앱이 어느 경로로 붙었는지) 이벤트: 2026-11-06에는 서버 `routers/usage.py`의 `APP_EVENTS`가 받지 않아 버려졌다(DV-486). 2026-11-10에는 기록이 남아 조사에 썼다(DV-665, DV-779) — 11-06 무렵의 0줄은 근거가 못 된다.
  - detail `update`는 앱 업데이트 내려받기이지 경로 바뀜이 아니다. 경로가 실제로 바뀐 것은 PR #431(Android versionCode 69~)부터 detail `switch`로 남는다(DV-665).

## Moonlet 운영 환경 — 앱 링크·그리핀 글 속 tf 티켓 번호 링크
- 앱에서 눌러 안 열린 서버 화면(SDUI route)은 `~/Library/Logs/moonlet-server.log`의 "ui 화면 거절 route=<route>: <이유>" 줄로 원인을 볼 수 있다(LEADER-684에서 LEADER-1119 없는 티켓임을 이 줄로 확인).
- 그리핀(그리핀 세션) 글 속 tf 티켓 번호를 링크로 바꿀 때, 번호에 인스턴스 접두어가 없으면 지금 board의 접두어(인스턴스 접두어 `moonlet.`을 뗀 것, 예: `DV-123`)로 보고, 그 접두어의 가장 큰 번호보다 큰 번호나 다른 인스턴스 접두어(`tftf.X`)는 링크하지 않는다. 접두어 없이 쓴 다른 인스턴스 번호가 마침 moonlet에도 있으면 어느 쪽인지 구별하지 못한다(DV-699, PR #463).
- DV 홈 `bin/dvops.py cc-links <ID> <세션> <server 폴더>`로 실제 그리핀 대화를 실제 tf board에 대고 그려, 링크가 몇 개 잡히고 각각 열었을 때 새 앱/옛 앱 중 무엇이 뜨는지 읽기 전용으로 볼 수 있다(DV-699).

## Moonlet 운영 환경 — 그리핀 말풍선·대기열 UI
- 그리핀(SDUI·알파 모두) 내 말풍선 사진 썸네일은 120dp 정사각형 가운데 자르기다 — 가운데가 흰 세로 폰 캡처를 붙이면 흰 빈 칸처럼 보인다. 로딩 실패와 구별: 로딩 실패는 흰 칸이 아니라 말풍선 회색으로 보인다(시험 GriffinBubbleTest.tallScreenshotThumbnailShowsItsWhiteMiddle, DV-798).
- 그리핀 알파 대화 데이터 `composer.queues`는 지금 보내면 대기열로 감(답하는 중일 때)을 뜻한다 — 알파는 이때 보내자마자 띄우는 말풍선을 대화가 아니라 입력창 위 대기열에 둔다(PR #513, DV-798).
- Moonlet Compose LazyColumn: 항목을 SelectionContainer(SelectableText)로 감싸면 화면 위로 벗어난 항목 하나가 layoutInfo.visibleItemsInfo에 함께 들어온다. 보이는 첫 줄을 셀 때는 visibleItemsInfo.first 대신 index >= firstVisibleItemIndex로 거른다(그리핀 스크롤 자리 기억이 한 줄 위를 적던 원인, PR #530, DV-825).
- Moonlet 입력창(Composer)의 아랫줄 칩(모델·브랜치)은 입력 칸에 포커스가 있을 때만 펼쳐 보인다 — 포커스 없이 찍은 화면 그림에 칩이 없어도 데이터 누락이 아니다(DV-907).

## Moonlet 앱 — 다크 모드 면 높이 단계(시트·카드 구분)
- 다크 모드에서는 그림자가 거의 안 보여, 겹친 두 면(바텀시트와 그 안 카드)을 가르는 것은 사실상 두 면의 색 차이뿐이다(LN-237).
- LEADER-850 고침(시트 면 1dp·카드 3dp)의 실제 색은 시트 `#21262C`, 카드 `#272C32` — 채널 차이 6/255로 눈에 안 보여 집주인이 다시 지적했다(LEADER-857, LN-237). **높이 순서(카드 > 시트)만 시험하면 이런 차이를 못 잡는다** — 두 면의 실제 색 차이(최소 명도차)를 시험해야 한다. 고침은 UX-206·DV-1061(시트 면 0dp, 다크 층 최소 명도차 ΔL* 5를 시험으로 지킴)에서 진행 중(2026-11-17 기준).

## 미디어 도구 — RunPod Serverless로 Ideogram 4 돌리기(실측, 2026-11-24)
공용 GPU 디스패처(작업을 모델별로 줄 세워 GPU에 보내는 장치) 3단계를 위해 DV가 잰 값이다(DV-1711). Serverless = 요청 때만 켜지는 RunPod 방식, Pod = 빌린 GPU 서버 한 대.
- 일꾼 이미지: `runpod/worker-comfyui:5.10.0-base`(ComfyUI 0.34.0)에 Ideogram 4 노드가 다 들어 있어 그대로 그려진다 — v0.46.2 이미지는 필요 없다.
- 이 일꾼은 Network Volume(여러 일꾼이 함께 붙이는 디스크)에서 `models/unet`·`models/clip`·`models/vae`만 본다. `diffusion_models`·`text_encoders` 폴더에 두면 못 찾는다.
- 속도(Ideogram 4, 1024px, 20스텝, RTX 4090, 이미 켜진 상태): 장당 Serverless 약 21초, Pod 약 19초. 볼륨에서 모델 29.5GB를 올리는 데 약 59초(콜드 스타트 비용).
- Serverless 응답의 시간 필드는 `delayTime`(줄 서 기다린 시간)·`executionTime`(실행 시간), 단위 ms.
- 모델이 든 볼륨 `xazolcsm19`(EU-RO-1, 40GB)는 2026-11-24 3단계부터 운영용이다 — 지우지 않는다(DV-1733). 앞선 "2026-12-08까지 3단계를 시작하지 않으면 지운다"(DV-1711)는 대체됐다.
- RunPod 템플릿은 그 템플릿을 쓰던 엔드포인트를 지운 뒤 약 90분이 지나야 지워진다.
- `rest.runpod.io` DNS 실패가 2026-11-24에도 이어져, 작업은 GraphQL API로만 했다.

## 미디어 도구 — 공용 GPU 디스패처 운영(2026-11-24부터)
DV-1733에서 디스패처가 운영에 들어간 뒤 남긴 사실이다.
- 미디어 도구(image-gen·shorts-factory)의 GPU 작업은 2026-11-24부터 공용 GPU 디스패처가 돌린다. launchd `com.stella.media-gpu`, 코드는 media-kit 레포 `media_kit/gpu`. 도구마다 있던 worker는 꺼져 있다.
  - 상태 보기: `python3 bin/dvops.py media gpu status --json`(DV 홈). 옛 방식(도구 worker)으로 되돌리기: `media switch off`.
- **디스패처 멈춤·풀림을 집주인에게 알리는 것은 Moonlet 서버 `gpu_watch.py`다**(PR #899, DV-1843, 기록 ST-272). 1분마다 `dispatcher.json`의 heartbeat(살아 있다는 신호 시각)만 읽고, 5분 넘게 멈춰 있으면 한 번 알린다.
  - DV 타이머 `gpu-watch`는 다른 일을 한다: /Leader에 원인 조사를 부탁하는 report만 보내고, 집주인 알림(@up)은 부탁하지 않는다.
  - DV-1843은 이 기록 시점 doing이다.
- 운영 중인 Serverless 엔드포인트: `media-gpu-sls-ideogram`, id `jre42azyxrhsph`(RTX 4090, 일꾼 최소 0·최대 1, 쉬면 5초 뒤 내림, 볼륨 `xazolcsm19` EU-RO-1).
- **Ideogram 4(image-gen 모델 `ideogram`)는 프롬프트를 Ideogram JSON 캡션 형식으로 줘야 한다.** 일반 문장을 주면 오류 대신 "Image blocked by safety filter"라는 글자가 그려진 그림이 나온다 — 실패처럼 보이지 않으니 결과 그림을 봐야 안다.
- launchd로 띄운 프로세스에는 `RUNPOD_API_KEY` 환경 변수가 없어 `runpodctl`이 `api key not found`로 실패한다. 그래서 `media_kit.runpod`가 `~/.runpodkey`(키 파일 — 내용은 기록하지 않음)를 읽어 자식 프로세스 환경에 넘긴다.
- `launchctl bootout` 바로 뒤 `launchctl bootstrap`은 `5: Input/output error`로 실패할 수 있다 — 서비스가 다 내려가기 전이라서다. 내려갈 때까지 기다렸다 다시 시도한다.
- **잔액 대조 경고는 GPU를 안 쓴 날에도 뜬다**(DV-1750, 기록 ST-329). 잔액 대조 = RunPod 계정 잔액이 하루에 준 만큼과 디스패처 장부(GPU 사용 시간 기록)의 합을 견주는 것.
  - 2026-11-28~12-09 GPU를 안 쓴 날: 계정은 매일 $0.0933씩 줄었고(12-09는 $0.0989) 장부는 $0이라, 차이 100%로 경고가 났다.
  - 원인 추정(미확인): 볼륨 `xazolcsm19` 저장 요금. 장부는 GPU 시간만 적어서 이 요금이 빠진다.
  - GPU를 쓴 온전한 하루(11-26): 계정 $0.8031, 장부 $0.5904, 차이 26%로 경고가 났다.
  - 그래서 하루 약 $0.09 차이 경고는 장부 누락이 아닐 가능성이 크다. 이보다 크게 벌어질 때 진짜 누락을 의심한다.
  - `media-gpu.log` 줄에는 날짜가 없다. 어느 날 줄인지는 장부 합을 맞춰 보고 정한다.
- `rest.runpod.io` DNS는 2026-12-09 00:03에도 풀리지 않았다. 디스패처는 GraphQL API를 대체 길로 쓰고 있다(DV-1750).

## 미디어 도구 — GPU 대기열로 영상 만들 때 ComfyUI·Pod 실측(2026-11-26)
GPU 대기열(디스패처)로 shorts-factory 영상을 처음 돌리며 DV가 잰 값이다(DV-2235). 다음 설계와 예상 시간에 쓴다. ComfyUI = 노드를 이어 그림·영상을 만드는 생성 서버.
- shorts Pod의 ComfyUI `/history` 응답에 `status.status_str`·`completed`가 있다. 성공이면 `success`·`True`다 — 끝났는지·성공했는지를 이 둘로 판단할 수 있다.
- `/interrupt`는 돌고 있는 Wan 2.2(영상 모델) 장면을 약 0.6초 만에 멈춘다.
- 같은 Pod에서 Wan 영상 뒤에 realvis(이미지 모델) 첫 장은 28초 걸린다. 모델이 이미 올라가 있을 때(웜)는 5초 — 모델을 바꿔 다시 올리는 데 약 23초가 든다.
- 이미지 전용으로 띄운 Pod에 영상 모드로 `pod.sh up`을 불러도 ComfyUI를 다시 띄우지 않는다(이미 실행 중이라서). 영상용 노드가 반영되는 재시작은 **새 Pod의 첫 `up`에서만** 일어난다 — 이미지용 Pod을 영상에 돌려쓰면 영상 노드가 없을 수 있다.
- 비용·시간: shorts 영상·키프레임을 실제로 만든 2장면 한 편(2초 클립)이 장부상 $0.145, 약 10분.

## 미디어 도구 — LoRA 학습 실측과 고아 Pod 원인(2026-11-26)
LoRA 학습을 GPU 대기열에 넣으며 DV가 잰 값과 찾은 원인이다(DV-2236). LoRA = 큰 이미지 모델에 덧붙이는 작은 추가 학습분. 고아 Pod = 일이 끝났는데 지워지지 않고 돈이 나가는 Pod.
- 시간(RunPod Secure 4090):
  - kohya sd-scripts(LoRA 학습 도구) 새 설치는 174초. 설계 때 추정은 5분이었다.
  - SDXL LoRA 학습(해상도 1024, batch 2)은 스텝당 약 1.15초. 24장×10회×10에폭(1200스텝)이면 약 23분으로 추정 — 문서 값 17분보다 길다.
- 학습 멈추기: Pod 안에서 학습을 `setsid`로 띄우면 묶음 TERM(`kill -TERM -<pid>`)으로 accelerate 자식 프로세스까지 10초 안에 모두 꺼진다.
- **고아 Pod 원인**: 두 도구의 `pod.sh`는 SSH 접속 정보를 10분 동안 못 받으면 Pod를 지우지 않고 끝났다. 2026-11-26 고쳤다(shorts-factory `6a7be97`, image-gen `5cab335`). 남은 고아는 DV 홈 `python3 bin/dvops.py media orphan-delete <POD_ID>`로 바로 지운다.
- Community 4090 호스트가 `CUDA unknown error`로 셋업에 실패한 일이 2026-11-26에 있었다. shorts `pod.sh`는 이때 다른 호스트로 다시 시도하지 않는다(이 기록 시점 기준).

## Moonlet 앱 — SDUI(서버가 내려준 화면)로 그릴 수 있는 아이콘의 한계
- SDUI `icon_button`은 서버가 준 **한 색 path**를 테마 색으로 칠해서만 그린다(클라이언트 `UiNode.kt`의 icon_button). 그라데이션 노바 문양(NovaGlyph)처럼 여러 색이 든 그림은 SDUI 화면에 넣을 수 없다 — 렌더러 34의 glyph 속성(DV-1522)이 앱 배포로 나가기 전까지는 앱 배포가 필요하다(UX-274, 2026-11-22 기준). DV-1522가 배포되면 이 한계는 풀린다.

## Moonlet 앱 — SDUI `chart` 노드의 선 색 이름
- 쓸 수 있는 색 이름은 `chart_1`~`chart_6`·`success`·`warning`·`danger`뿐이다. **`info`(파랑)는 없다** — 서버 `figure.py`와 앱 `Figures.kt` 둘 다에 없다(UX-335, 2026-11-26, 커밋 `44a721a` 기준).
- 계열 색이 파랑 없이 시작하는 것은 집주인 결정이다(UP-324, owner-decisions.md 차트 절).
