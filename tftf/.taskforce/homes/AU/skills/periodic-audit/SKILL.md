---
name: periodic-audit
description: "정기 audit 티켓(@timer)을 처리할 때 쓴다 — gate.output 읽는 법, 근거 모으기, R&R 등록본·홈 차이, 홈과 tf 코어 팩 차이, 층 규칙 준수 표본 점검, no-red-test PR 점검, 기록·report."
---

# 정기 audit (하루 2회 09:40·21:40)

주기: 하루 2회(사람 지시 LEADER-878, tf 팩 기본값 #142). 매시 임시 주기는 LEADER-1065로 끝냈다. 급한 구조 문제는 incident·audit-request로 받는다.
비용·헛 실행은 직접 세지 않고 Leader의 매일 사용량 보고(usage-report, 09:15 → @up)를 근거로 읽는다(LEADER-1065).

## 1. 새 근거가 있는지 (사전 확인 스크립트)
새 근거는 **사건**만 센다. 일상 타이머 실행(`@timer`가 만든 티켓 — 예: EW 5분 감시 "처리할 issue 없음")과 AU 자신이 보낸 티켓은 세지 않는다(AU-4).
팩 `tools/audit-gate.py`(agent.toml `[gates]` audit — AU-55·AU-150, 설치된 팩 것을 그대로 부른다)가 claude보다 먼저 아래 넷을 본다(S = 지난 감사 시각).
1. 티켓: S 뒤 `ticket.created` 중 `@timer`·`/AU`가 보내지 않은 것 — 사람·모듈·엔진(incident)이 보낸 티켓.
2. R&R·규칙·목표 변경: S 뒤 `module.*` 중 `backoff`·`backoff_ended`(엔진의 정상 재시도)가 아닌 것.
3. 실패한 실행: S 뒤 `run.ended` 중 종료 코드가 0도 75(일시 실패 — 엔진이 다시 시도)도 아닌 것.
4. (팩, tf issue #494) S 뒤 engine-fix done 결과에 `no-red-test: <이유>` 줄이 있는 티켓 — `no-red-test 점검(since …): N건 [티켓]` 줄.

홈 `tools/audit-gate.py`가 팩 gate를 감싸 PR 쪽 세기를 더한다: S 뒤 머지된 PR 본문의 `no-red-test` 줄(3절) — 있으면 팩 gate 없이 claude로 온다.
두 세기는 출처가 다르다(팩 = DV done 결과, 홈 = 실제 PR 본문). 그래서 `no-red-test 점검` 줄이 두 개 나올 수 있다. 표본은 둘을 합쳐 고른다.
프롬프트 크기는 gate가 보지 않는다. claude가 도는 감사마다 rules-and-prompt-check 7절로 고정 기준선과 견준다.
모두 비면 스크립트가 감사 기록("새 근거 없음" + no-red-test 세 값 한 줄)을 쓰고 done한다. 그래서 claude가 받은 `gate.output`은 셋 중 하나다.
- `새 근거 있음(since …): 티켓 …`(근거 목록, 다음 줄에 팩의 no-red-test 티켓): 명령을 다시 돌리지 말고 그 목록에서 시작한다.
- `새 근거 있음(since …): no-red-test PR …`: 팩 gate가 안 돌았다 — 세 명령을 직접 돌린다(engine-fix 결과 줄은 PR 표본으로 덮인다).
- `사전 확인 실패…`: 세 명령과 `tools/no-red-test-scan.py`(await로)를 직접 보고, 스크립트 고장을 note로 남긴다.
어느 쪽이든 `no-red-test 점검(since …)` 줄(머지 PR·코드 PR·no-red-test 수)을 감사 기록에 옮긴다.

명령·기록 형식을 바꾸면 스크립트도 같이 고친다(기록의 `감사 시각(다음 감사의 "지난 감사 시각"): <시각>` 줄을 스크립트가 읽는다).

## 1.5 짧은 길 — 근거가 내 지적의 후속뿐일 때 (목표 10턴 안팎, AU-213)
gate는 내 지난 지적이 낳은 후속(내가 보낸 티켓에서 이어진 decision·ops·engine-fix·머지 보고·팩 변경 incident, 나에게 온 improve)도 새 근거로 센다.
trace만으로는 못 가린다(EW가 issue를 집어 낸 engine-fix는 trace 뿌리가 EW 타이머다) — 그래서 claude가 한 번에 판정한다.
1. gate 목록의 티켓을 한 번에 본다: `python3 tools/show-brief.py 200 <ID…>`.
2. 모두 지난 감사 기록의 소견·보류 항목 후속이고 `module.*`·실패 실행·no-red-test가 0이면 짧은 길. 하나라도 아니면 2절부터 평소대로.
3. 짧은 길에서 할 것만 한다:
   - 소견마다 닫혔나(머지·판정·drop)와 남은 일. 닫힌 뒤 새 문제가 보이면 짧은 길을 멈추고 평소대로.
   - R&R·규칙·팩 차이·프롬프트 크기: `module.*` 0이고 홈 변경이 없으면 "지난 기록 그대로"라고만 적는다(명령을 다시 돌리지 않는다).
   - 층 규칙 표본: 1번에서 본 결과로 활동한 모듈마다 1건.
   - 기록(4절 형식, 감사 시각 줄 포함)만 남기고 done. 새 지적이 없으니 report도 없다.

## 2. 근거 모으기
**도구 출력은 그 뒤 모든 턴이 다시 읽는다 — 한 번에 수천 자를 넘기지 않는다.** (AU-143 `--stats` 1.2만 자 → AU-145, AU-177 jq 2.6만 자 → AU-178, AU-199 `ls work` 1.2만 자 → AU-202)
- `tf observe`·`tf dir`·`tf show` 출력은 화면으로 받지 않고 `work/<티켓>-*.json`에 저장한다. work/ 바로 아래 파일은 엔진이 7일 뒤 지운다(하위 폴더는 안 지우니 만들지 않는다 — AU-203).
  폴더(work/·notes/audits/)는 `ls`·통째 Grep 하지 않고 Glob 패턴(`work/<티켓>-*`, `notes/audits/<날짜>-*`)으로 좁힌다.
- jq도 큰 칸을 통째로 펼치지 않는다. 먼저 개수(`length`, `group_by(.module)|map({m:.[0].module,n:length})`)를 보고, 필요한 것만 펼친다.
  펼칠 땐 칸을 골라 글은 자른다. `.summary` 같은 객체는 `del(...)`로 빼지 말고 쓸 칸만 고른다.
  예(run.ended): `jq -r '.[]|select(.exit_code==0 and .module!="EW")|"\(.at[:16]) \(.module) \(.summary.note // "" | .[:120])"'`
- 지난 감사 시각: notes/audits/의 가장 최근 정기 감사 기록(없으면 7일 전).
- `tf observe --since <지난 감사 시각> --type ticket.created --limit 1000 > work/<티켓>-tc.json` — `--limit` 없이 부르면 **가장 최근 200건만** 오고 앞 구간이 말없이 빠진다(AU-9).
  사건 티켓만: `jq -r '.[]|select(.from!="@timer" and .from!="/AU")|"\(.at) \(.ticket) \(.from)→\(.to) \(.kind)"'`
- `tf dir > work/<티켓>-dir.json` → 모듈 목록: `jq -r '.[]|[.address,(.accepts|keys|join(",")),.paused]|@tsv'`. 스키마 원문은 필요한 모듈만 `jq '.[]|select(.address=="/DV")|.accepts'`.
- `tf observe --since S --stats > work/<티켓>-stats.json` → `jq -c '.prompt_chars'`, 그룹은 `jq -c '.groups[]|select(.usage.runs>0)|{to,kind,runs:.usage.runs,cost:.usage.cost_usd,failed:.usage.failed.runs}'`.
- 플레이북의 "어떻게 판단하나"를 모두 본다(합치거나 없애면 무엇이 깨지나·실제로 쓰이나·코드로 되는 일을 LLM이 하나·더 적은 실행·단계·파일로 되나). 규칙 충돌·프롬프트 크기(질문 6·7) 상세는 → 스킬 **rules-and-prompt-check**. `sizes`의 기준선 대비 %와 줄임:더함 비율을 감사 기록에 남긴다. `notes/AU-56-prompt-chars.md`·`notes/AU-65-skills.md`·`notes/prompt-carry.md`가 있으면 그 할 일도 한다.

## 3. 함께 하는 점검
- **R&R 등록본·홈 차이**(Leader 요청 AU-1): `tf dir`의 모듈마다 `tf charter <모듈>`.
  `differs: true`면 그 모듈이 decision을 올렸는지 관찰 기록에서 확인하고, 안 올렸으면 그 모듈에 improve로 알린다.
  `registered`가 비어 있으면(R&R 미등록) 목록으로 report에 적는다.
- **홈과 tf 코어 팩 차이**(tftf 층 규칙 2절): 관찰 기록·티켓에서 보이는 코어 모듈(Leader·AU·AR·DV·ST·LN)의 개선 중 범용인데 tf issue로 안 올라간 것을 찾아 report에 적는다(남의 홈은 못 보니 티켓·`tf rules <모듈>` 근거로만).
- **층 규칙 준수 점검**(사람 지시 T-000034, Leader 요청 T-000035):
  1. 기준은 그때의 `tf rules` 최신본이다(규칙이 바뀌었으면 바뀐 것을 기준으로 삼고, 바뀐 사실을 기록에 적는다).
  2. 표본: 지난 감사 이후 활동한 모듈마다 최대 2건 — 가장 최근 done/drop 결과 1건, 그 모듈이 보낸 가장 최근 티켓 body 1건(`tf observe`로 찾고 `tf show`로 읽는다). AU 자신도 포함한다.
  3. 판정: 규칙의 "꼭 지킬 것" 항목별로 지킴/어김/해당 없음. 어김에는 원문 한 줄을 인용하고 고친 예를 붙인다. 애매하면 지킴(기준 독자가 읽고 이해되는지가 기준).
  4. 알림: 어긴 모듈에 improve 1건(사례를 모아서). Leader의 어김은 `@up:AU`로. 어김이 없으면 보내지 않는다.
  5. 결과: 모듈×항목 표를 감사 기록과 report에 넣는다. 같은 모듈이 2회 연속 같은 항목을 어기면 report에 따로 적는다(규칙이 모호하다는 신호일 수 있다 — 그러면 규칙 문구 개선을 제안한다).

- **no-red-test 점검**(사람 지시 LEADER-1329, AU-195): DV 머지 관문(DV 홈 `tools/engine-fix.py`)은 코드 `.py`만 되돌려도 PR이 바꾼 테스트가
  다 통과하면(green — 바꾼 테스트가 없을 때 포함) PR 본문 `no-red-test: <이유>` 줄로만 머지된다. 그 줄을 DV가 직접 쓰니 감사가 본다.
  1. 세기(스크립트, gate.output): 구간 S 뒤 tf 레포·agentport에 머지된 PR **모두** — 분모 머지 PR·코드 PR(테스트 아닌 `.py`를 바꿈), 분자 `no-red-test` PR 목록과 이유 원문.
  2. 표본: 3건까지는 전부, 넘으면 이유가 가장 짧은 2건 + 가장 최근 1건. `gh`는 못 쓰니 PR이 나온 DV 티켓(`/DV` engine-fix 결과)과 이유 원문으로 본다.
  3. 약한 이유: 왜 테스트가 수정 전 코드에서 실패할 수 없는지 말하지 않는다(“테스트 어려움”·“리팩터”·“N/A”만) · 결과·제목이 동작 변화를 말하는데 “동작 변화 없음”이라 한다
     · 코드는 바꿨는데 테스트를 안 바꾼 이유가 없다 · 같은 문구가 여러 PR에 되풀이된다. 타당: 동작이 안 바뀌는 정리, 테스트 밖 환경(launchd·네트워크·실제 claude)에서만 보이는 변화라고 구체적으로 말함.
  4. 알림: 약한 이유가 1건이라도 있으면 /DV improve(사례·고친 예). 코드 PR 대비 비율이 30% 이상(코드 PR 3건 이상일 때)이거나 2회 연속 약한 이유가 나오면 정기 report(/Leader)에 적는다.

## 4. 기록·보내기
- 감사 기록은 notes/audits/에. 맨 끝에 `감사 시각(다음 감사의 "지난 감사 시각"): <시각>` 줄을 꼭 넣는다(스크립트가 읽는다).
- 정기 report(/Leader)는 새 지적이 있을 때만 보낸다(없으면 기록에만).
