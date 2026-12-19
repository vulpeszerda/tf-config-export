---
name: engine-fix
description: "/EW가 보낸 engine-fix 티켓을 처리할 때 쓴다 — worktree 준비, 구현(모델은 engine-fix.toml)·테스트, PR, 새 claude 실행의 머지 전 검수, 머지 직전 rebase, venv 재설치·검증, DV 팩 홈 반영, base 옮기기, 재시작 판단, 멈출 때."
---

# engine-fix (엔진 issue를 고쳐 머지까지, 사람 결정 T-0101)

EW가 이미 그 issue에 `in-progress` 라벨을 달아 두었다. R = data.`repo`(없으면 `vulpeszerda/taskforce-engine`).
C = `work/taskforce-engine`(공유 복제본 — fetch·worktree 관리만), W = `work/wt/issue-<번호>`, B = `fix/issue-<번호>`.

## agentport 갈래 (R = `vulpeszerda/agentport`, 사람 지시 LEADER-1213)
agentport는 코딩 에이전트(codex·kimi·grok)를 ACP로 부르는 Python 패키지이고 **tf 엔진이 아니다**. 아래 절차를 그대로 쓰되:
- 스크립트의 `<번호>` 자리에 `agentport#<번호>`를 준다(C = `work/agentport`, W = `work/wt/agentport-issue-<번호>`).
  `land`는 머지·정리·`in-progress` 떼기까지만 한다 — 6)의 pip·검증, 6.5), 6.7), 7)의 `tf restart`는 **하지 않는다**.
- 테스트는 W의 `tests/`(PYTHONPATH `.:src:tests`). `tests/`가 없으면 통과(0개)로 본다 — 코드를 넣는 PR은 테스트도 넣는다.
- 판정 코멘트에 적힌 범위만 한다. 설계(README)를 바꿔야 할 것이 보이면 고치지 않고 report에 무엇을 왜 바꿀지 적는다.
- 에이전트 CLI(`codex`·`kimi`·`grok`)는 바로 부를 수 있다. 임시 HOME 같은 환경을 줘야 하면 `tools/agentport-probe.py`로 만들어 부른다.
  유료 API를 부르는 실행은 짧게, 몇 번 돌렸는지 결과에 적는다. 인증 값·토큰은 어디에도 쓰지 않는다.
- 끝나면 done 앞에 **/Leader에 report**(`--fyi` 아님 — 사람에게 바로 보고할 일이다): 무엇을 했나 · 됨/안 됨과 근거 · 설계에 주는 영향.

## 구현 모델 고르기와 머지 전 검수 (사람 지시 LEADER-1330·1333, DV-531)
- **구현 모델**: 홈 `engine-fix.toml`의 `impl` 한 곳 — `claude`(지금, 기본) · `codex` · `kimi`. 바꾸면 다음 engine-fix부터 적용된다. `start` 요약 `impl`에 찍힌다.
  - `claude`: 내가 구현한다(2)).
  - `codex`·`kimi`: `engine-fix.py impl <번호> [지시 파일]`이 그 CLI를 W에서 부른다
    (`codex exec -s workspace-write -C W --ephemeral --json -` · `kimi --output-format stream-json -p …`. 한 번 20분, 실패·무변경이면 한 번 더 → `tf await --timeout 60m`).
    issue와 규칙(W 안만, 커밋·push·gh 금지, 작게, 수정 없이는 실패하는 테스트)을 주고, 끝나면 커밋하고 test와 같은 확인까지 한다. 요약은 `tmp/engine-fix-<번호>.impl.md`.
    **그 CLI가 실패해도 내가 대신 구현하지 않는다**(10 → 멈춤). 예외는 rebase 충돌 풀기처럼 구현이 아닌 맞추기뿐이고, 했으면 이유를 PR 코멘트와 결과에 적는다.
- **검수는 늘 새 claude 실행**(구현이 claude여도 같은 대화의 자기 검토가 아니게): `engine-fix.py review <번호> <PR>`이
  `claude -p --no-session-persistence --safe-mode --model sonnet --effort medium --tools Read,Grep,Glob --permission-mode dontAsk --max-budget-usd 0.50`을
  W에서 부른다. 넘기는 입력은 검수 규칙 + issue 본문·코멘트 + diff뿐이다(2회째는 지난 의견 + 그 뒤 고친 부분의 diff). 몇 분 걸려 `tf await`로.
  답의 마지막 줄 `VERDICT: pass|block`으로 판정하고, 의견을 PR 코멘트로 올리고, 비용을 기록한다. 실패(12: 비용 상한·시간 초과·VERDICT 없음)면 한 번 다시, 또 실패면 /Leader report.
- **건수**: `notes/engine-fix-review.json`(스크립트가 쓴다). 처음 검수받은 PR 5건은 `trial`(코멘트만, 머지 안 막음),
  6번째부터 `enforce`(block이면 `land`가 9로 거부). 검수 1회 + 다시 검수 1회까지(3번째 `review`는 9).
- **비용**: 검수 한 번 상한 $0.50 → issue당 늘어나는 것 $1 안쪽(실측: 작은 diff 하나 $0.02). 기본 모델·사용자 설정 그대로면 같은 검수가 $1.13이었다 — 옵션을 풀지 않는다.

## 공용 자원 점검표 (tf issue #156 — 동시에 여러 건 돈다)
| 자원 | 동시에 쓰면 생기는 일 | 대책 |
|---|---|---|
| 엔진 작업본·브랜치 | 서로의 변경을 덮어씀 | 분리(issue마다 worktree W) |
| 공유 복제본 fetch | `cannot lock ref` | 잠깐 뒤 다시(fetch·worktree 관리만 함) |
| 엔진 main 머지 | 뒤처진 PR·충돌 | 머지 직전 rebase + 전체 테스트(5)) |
| `.venv` 재설치 | 설치본이 확인한 버전과 다름 | engine-fix는 모두 main을 깔아 문제없음, ops upgrade는 in-progress가 있으면 안 함 |
| `tf restart` | 다른 실행 중단 | 엔진이 도는 실행이 끝난 뒤 한 번만 다시 뜸(issue #33) |
| 작업 파일(PR·결과 글) | 서로 덮어씀 | 분리(파일 이름에 issue·티켓 번호) |

## 턴을 아끼는 법 (DV-289 — 11-06 한 번 평균 48턴, 하루 비용의 38%)
비용 ≈ 턴 수 × 대화 길이다. PR은 보통 2~4파일·100줄 안팎인데 턴은 고정 단계와 잘게 나눈 Read·Edit에서 나온다.
- **기계적 단계는 스크립트 한 번**: 1)은 `python3 tools/engine-fix.py start <번호>`(fetch·W 준비·issue 본문·코멘트 출력),
  3)은 `tf await`로 맡기는 `engine-fix.py test <번호>`(rebase·전체 테스트·통과한 커밋 표시),
  5)~6.7)은 `python3 tools/engine-fix.py land <번호> <PR>`(rebase·test 표시 확인·push·머지·정리·pip·설치본 검증·라벨·base 옮기기·재시작 판정).
  마지막 줄 요약 JSON을 그대로 결과 `## 확인`에 옮긴다. 종료 코드 2 rebase 충돌(W에서 고치고 `git -C W rebase --continue` 뒤 다시)
  · 3 테스트 실패 · 4 push·머지 실패(뒤처짐이면 land 다시) · 5 재설치 검증 실패 · 6 land: test를 안 거친 커밋(main이 움직임 — 3)부터)
  · 7 test: 커밋 안 한 변경 · 8 되돌림 확인 green(3.5)) · 9 검수 없음·막힘(4.5)) · 10 impl: codex·kimi 두 번 실패
  · 11 impl: 구현 모델이 claude · 12 review: 검수 실행 실패. 스크립트가 거부·고장이면 아래 손 절차로 한다(구현 모델은 그대로 — 위 절).
- **전체 테스트는 실행 안에서 기다리지 않는다**(DV-312 — `run_in_background`로 돌리고 기다리다 실행이 끝나 테스트도 죽고 실행 하나가 더 들었다).
  몇 분 걸리므로 늘 3)의 `tf await`로 맡기고 실행을 끝낸다. 고친 테스트 파일 하나만 돌리는 짧은 확인은 그냥 포그라운드로.
- **Read**: Grep `-n -C 15`로 고칠 자리를 보고, 그것으로 모자랄 때만 Read `offset`/`limit`. 같은 파일을 조금씩 여러 번 읽지 말고
  고칠 자리들을 Grep 한 번(`pattern: "a|b|c"`)으로 함께 찾는다.
- **Edit**: 고치기 전에 파일마다 바꿀 곳을 다 정하고, 30줄 안에 붙은 수정은 한 Edit로 묶는다. 새 파일(테스트 등)은 Write 한 번.
  Edit 뒤 확인으로 Read 하지 않는다 — 테스트가 확인한다. 테스트 실패로 고칠 때도 실패한 곳만 고친다.
- 커밋·push·PR 만들기는 Bash 한 번에 `&&`로 잇는다.
- `Agent`(서브에이전트)는 보인다(agent.toml `tools`). 구현이 claude이고 서로 독립인 고칠 곳이 3곳 이상일 때만 쓴다 — 작은 PR에선
  서브에이전트가 같은 파일을 다시 읽어 오히려 비싸다. 검수에는 쓰지 않는다(검수는 review의 새 실행).

## 절차
1) 작업본 준비(보통 `engine-fix.py start`가 한다): C가 없으면 `gh repo clone vulpeszerda/taskforce-engine work/taskforce-engine`.
   `git -C C fetch origin`(`cannot lock ref`면 잠깐 뒤 다시).
   W가 이미 있으면(같은 티켓이 다시 온 경우) 이어 쓴다. 없으면
   `git -C C worktree add --no-track -b B ../wt/issue-<번호> origin/main`(경로는 C 기준 상대 경로).
2) `start`가 찍은 issue를 읽는다(설계 변경이면 "멈출 때"). 요약 `impl`에 따라:
   - `claude`: W 안에서 구현하고 테스트를 추가한 뒤 커밋 → 3).
   - `codex`·`kimi`: `tf await <티켓> --timeout 60m --then "engine-fix #<번호>: impl 결과 0이면 PR → 4.5), 3·8이면 지시 파일로 impl 다시, 10이면 멈춤" -- python3 tools/engine-fix.py impl <번호>`
     를 부르고 **바로 실행을 끝낸다**. 결과는 3)의 test 결과와 같게 읽는다. 3·8이면 실패 출력이나 "수정 없이는 실패하는 테스트로 보강"을
     `work/engine-fix-<번호>-fix.md`에 써서 `impl <번호> work/engine-fix-<번호>-fix.md`로 다시 맡긴다(두 번까지, 그래도 안 되면 멈춤).
   **작게**(층 규칙 3절): 판정 코멘트("tftf Leader 판정: 진행 …")에서 진행된 범위만, 가장 단순한 방법으로.
   설정·옵션·확장 지점은 지금 쓰는 곳이 없으면 넣지 않는다.
   **팩 글에 명령 예시를 새로 쓰면** 그 줄을 tftf 홈의 같은 글(`.taskforce/homes/<모듈>/`)과 맞대 옵션을 맞춘다(DV-502 —
   #470이 넣은 `tf observe` 줄에 홈이 쓰던 `--limit`가 빠져 두 시간 뒤 #472가 따로 한 사슬을 돌았다). 내가 쓴 줄을 맞추는 것이므로 범위 안이다.
   **읽기는 좁게**(위 "턴을 아끼는 법". DV-251은 큰 파일 통째 읽기로 117턴·$3.99, DV-283은 W의 파일 하나를 통째 Read로 1.6만 자):
   - 1만 자 넘는 엔진 파일(`core.py`·`cli.py`·`docs/INTERFACE.md`·`tests/` 큰 파일 등)은 통째로 Read 하지 않는다. 한 번 본 범위는 다시 읽지 않는다.
   - Bash `sed -n`·`cat`·`git show`로 큰 범위를 찍지 않는다. diff는 `git -C W diff --stat` 먼저, 필요한 파일만 본다.
   - 테스트 출력은 통과면 끝 몇 줄만, 실패면 `FAIL:`/`ERROR:`와 그 traceback만 본다.
3) **전체 테스트**(`impl`은 이미 포함 — 그때는 main이 움직여 land가 6을 냈을 때만): W에서 커밋(4)의 메시지 규칙)한 뒤, 홈에서
   `tf await <티켓> --timeout 30m --then "engine-fix #<번호>: test 결과 0이면 PR(없으면 4)) → 4.5) 검수(했으면 land), 3이면 실패만 고쳐 커밋 → test 다시, 8이면 3.5)" -- python3 tools/engine-fix.py test <번호>`
   를 부르고 **바로 실행을 끝낸다**(done 안 함 — await가 블로커로 걸려 있다). 결과가 오면 같은 티켓이 다시 오고,
   log의 blocker_resolved에 `--then`과 log_tail(마지막 줄 요약 JSON)이 있다. **전부 통과해야** 다음으로.
   (스크립트를 못 쓰면 같은 자리에 `-- sh -c "cd work/wt/issue-<번호> && PYTHONPATH=.:tests python3 -m unittest discover -s tests"`.)
   await 명령은 엔진 재시작 때 끊기고 처음부터 다시 돈다 — test는 다시 돌려도 같으니 괜찮다. 머지하는 land는 await로 부르지 않는다.
   처음엔 실패했는데 다시 돌려 통과한 테스트가 있으면 "타이밍 문제"로 넘기지 않는다. 실패 출력(`FAIL:`/`ERROR:` 줄과
   traceback의 테스트 파일 줄·assert 메시지)을 그대로 `tf note`와 done 결과 `## 확인`에 남긴다(DV-180).
   같은 테스트가 기록과 함께 다시 그러면 그 출력을 근거로 engine-issue를 올린다.
3.5) **새 테스트가 수정 없이는 실패하나**(사람 지시 LEADER-1327 — 수정 전 코드에서도 통과하는 테스트는 버그를 못 잡는다):
   `test`가 전체 테스트 뒤 이어서 본다. 이번 PR이 바꾼 코드 파일(테스트가 아닌 `.py` — `tests/` 밖이고 이름이 `test_`로 시작하지 않음)만
   base로 되돌린 임시 작업본(W`-red`)에서, PR이 넣거나 바꾼 `tests/test_*.py` 모듈을 돌린다. 요약 `red`:
   - `red`(동작 테스트가 하나 이상 실패) → 통과. 실패한 테스트 이름을 결과 `## 확인`에 적는다.
   - `skip`(코드 `.py` 변경 없음 — 문서만·팩 글만·테스트만 고친 PR) → 건너뜀.
   - `green`(되돌려도 다 통과, 코드는 바꿨는데 바꾼 테스트 파일이 없음, 또는 실패가 테스트 모듈 import·수집 오류뿐 —
     새 이름을 모듈 맨 위에서 import하면 옛 코드의 동작은 안 돌아 본 것이다, DV-584) → 종료 코드 8. 수정이 없으면 실패하는 테스트로 보강한다
     (import 오류뿐이면 옛 코드에도 있는 이름만으로 동작을 보는 테스트를 더한다).
     보강할 수 없으면(리팩터처럼 동작이 같거나, 테스트로 재현할 수 없는 환경 문제) PR 본문에 `no-red-test: <이유>` 한 줄을 쓴다.
     `land`는 green인데 그 줄이 없으면 머지하지 않고 8로 끝난다. 썼으면 done 결과 `## 확인`에도 같은 줄을 적는다 — AU 정기 감사가 티켓 기록에서 센다(tf issue #494).
4) 커밋(3) 앞에서 이미 함. `git -C W …`, 메시지 끝 줄: `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`) → `git -C W push -u origin B`
   → `gh pr create -R R`(본문: 배경 → 바뀐 것 → `왜 이 범위인지: …` → `구현: <impl> · 검수: 새 claude 실행` → `Closes #<번호>`).
4.5) **머지 전 검수**(LEADER-1330·1333): 내가 검수하지 않는다 —
   `tf await <티켓> --timeout 40m --then "engine-fix #<번호>: review 결과 — trial이거나 pass면 land, enforce·block이면 고치고 review 다시, 12면 한 번 다시" -- python3 tools/engine-fix.py review <번호> <PR>`
   를 부르고 실행을 끝낸다. 돌아온 요약의 `mode`·`verdict`·`review`(의견)를 본다.
   - `trial`이거나 pass → 5) land. trial의 must-fix는 고치지 않고 넘긴다(참고 기간 — 6.9) report에서 맞았는지 본다).
   - `enforce`이고 block → 의견대로 고친다(구현 모델이 — claude면 내가 W에서 고쳐 커밋하고 3), codex·kimi면 의견을 지시 파일로 2)의 `impl`).
     PR 코멘트에 항목마다 처리 결과(고침/안 고침과 이유)를 `gh pr comment`로 남기고 → review 다시(2/2, 고친 부분만).
     2회째도 block이면 멈춘다(needs-human).
5) **머지 직전 다시 맞추기**(5)~6.7)의 명령·검증은 보통 `engine-fix.py land`가 한다 — 6.5)·6.7)의 `packs` 판단과 7)은 내가): `git -C W fetch origin` → `git -C W rebase origin/main`
   → HEAD가 3)에서 통과한 커밋과 같으면 그대로, 다르면(main이 움직임) 3)의 `tf await`로 다시 → 통과하면 `git -C W push --force-with-lease`
   → `gh pr merge <PR> -R R --squash --delete-branch`(홈에서, W 밖에서 부른다).
   rebase 충돌·테스트 실패·"main보다 뒤처짐" 거절이면 W에서 고치고 5)를 처음부터 다시.
6) 정리: `git -C C worktree remove ../wt/issue-<번호>` → `git -C C branch -D B` → `git -C C worktree prune`,
   `/Users/stella/workspace/tftf/.venv/bin/pip install -q --force-reinstall --no-deps "git+ssh://git@github.com/vulpeszerda/taskforce-engine.git@main"`,
   `gh issue edit <번호> -R R --remove-label in-progress`.
   - tf는 `--no-deps`라 필수 의존 agentport는 따로 깐다 — `land`가 매번 하고(요약 `agentport`), 손으로는 `python3 tools/engine-fix.py agentport`(tf issue #442). 실패해도 계속한다.
   - pip 명령은 **위 글자 그대로, 단독으로** 부른다. agent.toml이 이 한 줄만 허용한다 — `-q`를 빼거나 `; echo $?`·`2>&1`·`&&`·`cd …&&`를
     붙이면 "requires approval"로 거부되고 아무것도 설치되지 않는다(DV-48).
   - **검증(필수)**: `git -C C fetch origin` → `git -C C rev-parse origin/main` 값과
     `/Users/stella/workspace/tftf/.venv/lib/python3.15/site-packages/taskforce-0.1.0.dist-info/direct_url.json`(Read 도구로 — `cat`은 막힌다)의
     `commit_id`를 비교한다. 경로가 없으면 Glob `.venv/lib/python3*/site-packages/taskforce-*.dist-info/direct_url.json`.
     같아야 "재설치 완료", `## 확인`에 두 값(앞 7자). 다르면 재시작하지 않고 report·done 결과 첫 줄에
     "venv 재설치 실패(설치본 <x> ≠ main <y>)"(이때는 report를 보낸다).
6.5) **DV 팩 홈 반영**(PR이 `packs/DV/`를 바꿨을 때만, DV-92): 6)의 검증이 통과한 뒤 `gh pr diff <PR> -R R`의 `packs/DV/` 부분을
   `tf charter --pack DV`의 `files`·`pack` 경로와 맞춰 **이번에 바뀐 부분만** 홈에 옮긴다(홈이 일부러 다른 부분은 그대로 —
   홈은 절차를 skills/로 나눠 두었으니 바뀐 절차는 해당 스킬에 넣는다). CHARTER.md가 바뀌었으면 홈 CHARTER.md를 고친 뒤
   /Leader에 R&R 변경 decision(data.module = DV, data.charter = `tf charter`의 home_hash 앞 12자).
   done 결과에 "DV 홈 반영함" 또는 "일부러 다르게 둠: <이유>". 다른 모듈의 팩 변경은 Leader가 improve로 보낸다.
6.7) **base 옮기기**(DV-234 — Leader가 ops upgrade로 따로 맡기던 왕복을 없앤다): 6)의 검증이 통과한 뒤
   `gh issue list -R R -l in-progress --state open`(내 issue는 6)에서 라벨을 뗐다).
   - 하나도 없으면 `tf engine-upgrade --reason "engine-fix #<번호> 뒤 base 옮김"`. 설치본이 main과 같으면 엔진은 다시 설치·재시작 없이
     base만 옮긴다(결과 `reinstalled` = false). 그 사이 main이 또 움직였으면 엔진이 다시 설치하고 재시작을 예약한다 — 결과에 그대로 적는다.
     바뀐 코어 팩 파일 알림은 엔진이 홈과 견줘 홈이 새 팩과 다른 모듈에만 Leader incident(`pack_settings`)로 보낸다(tf issue #368) —
     DV는 `packs`를 report하지 않고, 결과 `settings_tickets`(보낸 알림 ID)만 `## 확인`에 적는다. 거절되면 tf-upgrade 스킬 3번처럼 이유를 report에.
   - 있으면 부르지 않고 `## 확인`에 "base 안 옮김(engine-fix #N 진행 중)" — 마지막에 끝나는 engine-fix나 매일 upgrade-check가 잡는다.
6.9) **시험 5건 report**: land 요약 `report_due`가 true면(trial PR 5건이 모두 머지·멈춤) /Leader에 report(`--refs tftf.LEADER-1330`, `--fyi` 아님):
   PR 5건 검수가 잡은 것·지나간 것(머지 뒤 드러난 문제)·오탐, 구현 성공률(기록의 `impl` tries — 구현이 claude였으면 해당 없음), issue당 비용(기록의 `review_cost` + `tf observe --stats`로 바꾸기 전과 비교),
   6번째부터 막아도 될지 DV 의견. 보낸 뒤 기록 파일에 `"reported": true`를 넣는다. 결과가 좋으면 범용 부분("만든 모델과 다른 모델이 머지 전 검수")을 tf issue로 올릴지 함께 적는다.
7) 티켓 done(title은 바뀐 것 한 문장, `## 확인`에 issue·PR·테스트 수·설치본 해시) → **맨 마지막에** `tf restart "PR #<번호> 반영"`
   (6)의 검증이 통과했고 **데몬이 읽는 코드가 바뀌었을 때만**, DV-110). 그 뒤에는 아무것도 하지 않고 끝낸다.
   - 재시작함: `gh pr diff <PR> -R R --name-only`에 `taskforce/` 바로 아래 `core.py`·`store.py`·`server.py`·`runner.py`·`cron.py`·`hooks.py`·
     `manifest.py`·`schema.py`·`upgrade.py`·`nodes.py` 중 하나. `cli.py`·`client.py`는 `run` 부분이나 서버에 보내는 형식이 바뀌었을 때만(tf issue #114).
   - 재설치만으로 반영: `taskforce/sdk/` · `taskforce/packs/` · 그 밖의 `client.py`·`cli.py`·`tf.py` · `writing.py`
     · `dashboard.py`·`humanboard.py`·`hub.py`·`bridge.py` · 문서·테스트. 이때 `## 확인`에 "재시작 안 함(데몬 코드 변경 없음)".
   - 다른 DV 실행이 돌고 있어도 그냥 부른다 — 엔진이 도는 실행이 끝나기를 기다렸다가 한 번만 다시 뜬다(issue #33).
     옛 방식 `nohup … launchctl kickstart &`는 동작하지 않는다.
   - /Leader report는 done 앞에 보낸다. R&R 변경 · 머지·재설치·재시작 실패 · 그 밖에 Leader 결정 필요 → 보통 report.
     판정 코멘트("tftf Leader 판정: …", 2)에서 읽음)가 끝나면 /Leader report를 요청했으면 **늘 report**(`--fyi` 아님) —
     Leader는 EW를 기다리지 않고 이 report로 이어 간다(LEADER-1232). 멈출 때도 같다.
     Leader가 할 일이 없을 수도 있는 것 → `tf send /Leader report --fyi …`
     (Leader를 따로 깨우지 않고 다음 실행에 함께 간다, tf issue #258). 나머지는 done만.

## 멈출 때
테스트가 통과하지 않거나, issue가 설계 변경(인터페이스 `taskforce/1`·원칙)이라 사람 판단이 필요하면 머지하지 않는다(PR은 열어 둔다).
issue에 이유를 코멘트하고 `--add-label needs-human --remove-label in-progress`, /Leader에 report 후 done(결과에 "사람 판단 필요"와 이유).
재시작하지 않는다. W는 PR을 열어 뒀으면 남기고, PR이 없으면 6)처럼 지운다.
구현 CLI 실패(10)·검수 2회째 block도 같다(이유는 PR 코멘트에도). 검수를 한 번이라도 받았으면 `python3 tools/engine-fix.py stop <번호>` —
요약 `report_due`가 true면 6.9)의 report를 보낸다.
