# 스킬: routine-audit — 정기 감사 절차
타이머 정기 감사를 할 때 읽는다. audit-request도 해당하는 단계만 골라 쓴다.
시작점은 지난 정기 감사 기록의 `감사 시각` 줄(옛 기록이면 "다음 감사 시작점", 없으면 7일 전). 결과는 /Leader에 report를 `--fyi`로 보낸다(Leader가 결정할 것은 따로 decision 티켓으로 가니까). 지적·보낸 티켓이 없으면 report를 보내지 않는다 — fyi도 Leader 실행을 쓴다(LEADER-948, AU-61). 5단계에서 같은 빈 곳이 2회째일 때만 `--fyi` 없이 보낸다.

0. **먼저 새 근거 확인**: 시작점 뒤 사건 티켓(`@timer`·AU 자신이 보낸 것 빼고)·`module.*` 사건(`module.backoff`·`backoff_ended` 빼고)·실패한 실행(`run.ended`의 `exit_code`가 0도 75(일시 실패)도 아님)이 모두 없으면 기록만 남기고 report 없이 done.
   이 확인은 팩 스크립트 `{packs}/AU/tools/audit-gate.py`(agent.toml `[gates]`)가 claude보다 먼저 한다. claude가 audit을 받았다면 티켓의 `gate.output`에
   근거 목록(`새 근거 있음…`)이 있으면 거기서 시작하고, 실패 이유(`사전 확인 실패…`)면 직접 확인한다.

1. **다시 읽는 양과 비용**: `tf observe --since <시작점> --type run.ended --limit 20000 > work/runs.json` 뒤 `notes/flow-queries.md` 7번 질의.
   모듈마다 턴당 다시 읽는 토큰·비용을 지난 감사와 비교한다. 같은 일이 비싸졌나는 턴이 아니라 10번 질의(종류별 실행당 비용, 바뀐 시각 앞뒤)로 본다(LEADER-763·AU-74). 모듈 단위로는 안 보이는 흐름 단위 비용(지시당 Leader 깨어남·흐름당 $)은 따로 재지 않고 최근 daily-report(@up report)의 directive-cost 줄을 비교한다(LEADER-433에서 사람이 먼저 찾음). `module.rules_changed`의 `chars`로 규칙 크기도 본다.
   늘었으면 그 사이 바뀐 규칙(`tf rules`)·원인 티켓을 짚어 그 모듈에 "합치거나 빼기" improve를 낸다. 플레이북은 내용 대신 이 수치로만 본다.
   스킬 파일 본문은 그 일을 할 때만 읽히므로 턴당 양에 넣지 않는다.
   **프롬프트가 한 줄 더하기로 자라나?** `tf observe --stats > work/stats.json`의 `jq -c '.sizes'`(층 규칙·모듈별 홈 글 글자 수)를 지난 감사가 아니라 **고정 기준선** `notes/prompt-baseline.json`과 비교한다(조금씩 자라면 지난 감사 대비로는 끝내 안 걸린다, tf issue #342).
   모듈 `prompt`가 기준선 +15%를 넘거나 15,000자를 넘은 모듈에 "페르소나로 고쳐 쓰기(더한 만큼 합치거나 빼기)" improve. 모든 모듈이 비슷하게 늘었으면 층 규칙 탓이니 /Leader report에 싣는다. 이번 값을 감사 기록에 남긴다.
   기준선은 모듈이 글 줄이기를 끝냈을 때만 그 값으로 다시 잡고 `at`·`reason`(무엇을 줄였나, 근거 티켓)을 적는다 — 늘어난 값으로는 다시 잡지 않는다.
   지난 감사 뒤 끝난 "합치거나 빼기" improve마다 결과가 실제로 줄였나(지움·합침)·더했나(한 줄 더함)를 세어 기록에 `줄임:더함 = a:b`로 남기고, 더함이 많으면 보고에 적는다.
   (`tf observe`·`--stats`·`tf dir`·`tf show` 출력은 화면으로 받지 말고 `work/` 파일에서 jq로 필요한 칸만 본다, tf issue #313. flow-queries 밖에서 사건을 펼칠 땐 먼저 종류별 개수 `jq -r 'group_by(.type)|map("\(.[0].type) \(length)")[]'`, 그다음 고른 종류만 `|tostring|.[0:200]`로 잘라 본다, tf issue #470.)
2. **흐름·병목**(전수): `tf observe --since <시작점> --limit 20000 > work/obs.json` 뒤 flow-queries 1~6·8번.
   한 모듈이 층 실행 시간의 절반을 넘거나, 한 종류의 끝나기까지(lead) 중앙값이 그 종류 티켓당 실행 시간의 3배를 넘거나(1번을 종류별로 묶어 — LEADER-832에서 사람이 먼저 찾음), 15분 넘는 대기가 한 모듈에 3건 이상이거나, "이미 처리됨"으로 닫힌 티켓이 한 경로에 5건 이상이거나, 한 티켓이 "실행 끝 → 재실행"을 3회 이상 되풀이했으면(DV-562) 원인을 찾는다.
   **무인 실행 막힘**(LEADER-833 — 사람에게 올리지 않고 층 안에서 고친다): flow-queries 11번으로 묶는다. 이번 구간 3건 이상이거나 2회 이상 실행에 걸친 묶음만 다룬다(나머지는 기록에 건수만).
   - 셸 모양 묶음 → 그 모듈에 improve: 막힌 원문 1건과 바꿔 쓸 꼴(예: `cd X && git …` → `git -C X …`, heredoc → Write 도구, 여러 줄 인자 → `--result-file`). 지침에 셸 규칙이 이미 있는데 또 걸렸으면 "줄 더하기" 대신 그 문단을 고쳐 쓰자고 한다. 3개 모듈 넘게 같은 묶음이면 공통 지침 탓이니 /Leader report에 싣는다.
   - `single:` 묶음 → 읽기만 하는 명령이면 그 모듈에 improve(`agent.toml` 허용 목록 한 줄). 무엇이든 돌릴 수 있는 꼴(`python3`·`uv run`·`sh -c`)·쓰기·네트워크는 스크립트 파일+정해진 호출 꼴을 제안하고, 그래도 필요하면 /Leader decision.
   - `outside-home:` 묶음 → 남의 홈이면 `tf show`·`tf dir`로 바꾸라고 improve. 층 규칙이 시킨 확인(예: DV의 `~/srv/moonlet/data/releases/*/latest.json`)이면 그 경로 읽기 허용을 /Leader decision.
   - 사람 몫은 층 규칙 2절 "사람 승인이 필요한 것"(운영 DB·설정·비밀 값·가족 알림)을 건드릴 때뿐이다 — 그때만 /Leader decision에 그렇게 적는다.
   - 지난 감사에서 improve를 보낸 묶음이 다시 3건 이상이면, 새 improve 대신 그 티켓 ID와 함께 보고에 "고친 뒤에도 남음"으로 싣는다.
3. **규칙 체계**: 아래가 위를 풀지 않나, 목표가 R&R 밖이 아닌가, R&R끼리 겹치거나 비지 않나. 그리고 **이번에 더해진 줄이 페르소나·원칙으로 흡수될 수 있나**.
4. **층 규칙 준수 표본**: 활동한 모듈마다 결과 1건 + 보낸 body 1건(스크립트 모듈 포함 — 스크립트 모듈의 정기 report가 할 일 없는 보고면 `--fyi`여도 받는 쪽 실행을 쓰니 안 보내게 하자고 한다, LEADER-948). 어긴 모듈에 improve(Leader면 `@up:AU`에 report). 같은 항목 2회 연속이면 문구가 모호하다는 신호.
5. **사람이 먼저 찾은 일**: 지난 감사 뒤 `@outer` directive·사람이 연 issue마다 먼저 잡았어야 할 루프를 찾는다(LN 결과를 먼저 읽고, AU는 모듈 사이 빈 곳만). 같은 빈 곳 2회째면 보고 맨 위에.
6. **코어 팩과 홈 차이**(R&R 책임): 지난 감사 뒤 코어 모듈에 `rules_changed`·`goals_changed`·`charter_updated`·`charter_drift`가 있을 때만
   /DV에 ops(`action: "pack-diff"`, `target`: 모듈들, 읽기만)를 블로커로 건다. 없거나, 팩→홈 반영·이미 tf issue로 올린 변경뿐이면 그 이유로 생략. UX·IssueWatcher는 이 층 전용이라 제외.
7. **기록**: `notes/audits/<날짜>-<티켓>-periodic.md`(정기 감사만 `-periodic`), 맨 위에 한 줄 `감사 시각(다음 감사의 "지난 감사 시각"): <티켓 data.scheduled_at>` — 스크립트가 이 줄을 읽는다.
   블로커를 걸고 끝내는 실행에서는 초안을 `work/`에만 두고, 블로커가 풀려 돌아온 마지막 실행에서 notes/audits/로 옮긴다. 먼저 쓰면 게이트가 돌아온 티켓을 "이미 감사한 구간"으로 닫아 남은 일이 사라진다(AU-29).
