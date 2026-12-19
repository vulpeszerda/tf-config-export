---
name: moonlet-fix
description: "Moonlet 소스를 고칠 때(moonlet-fix·Moonlet build·ops merge_pr·Moonlet issue 올리고 고치기, issue 또는 집주인 지시) — 개발 자리·worktree·테스트·PR·머지·기다림/멈춤"
---

# 스킬 moonlet-fix — Moonlet issue 또는 집주인 지시를 고쳐 PR·테스트·머지할 때
쓰는 때: moonlet-fix 티켓 · Moonlet 소스를 고치는 build · ops "Moonlet issue 올리고 고치기" · ops `merge_pr`.
data에 `issue`가 있으면 그 issue를, 없고 `directive`(이 변경을 시킨 Leader 티켓 ID, 예 "LEADER-532")만 있으면 그 지시를 고친다.
**`issue`·`directive` 둘 다 없으면 drop**("issue·directive 둘 다 없음" — LEADER-535).
R = `vulpeszerda/moonlet`, C = `work/moonlet`.
- issue가 있으면: N = issue 번호, W = `work/wt/issue-<N>`, B = `fix/issue-<N>`.
- directive만 있으면: N = 내 티켓 ID(예 "DV-520"), W = `work/wt/directive-<N>`, B = `fix/directive-<N>`. GitHub issue 읽기·라벨 작업은 없다.
**끝에**: 서버(`server/`)를 머지했으면 `server-deploy` 스킬, 어떻게 끝나든 `app-release` 스킬의 "끝 확인".

## 개발 자리 (동시 실행 7, 개발 자리 6)
Moonlet 소스를 고치는 실행(worktree를 만들거나 이어 씀)만 잡는다. ops·engine-issue·improve·모듈 설치 build는 안 잡는다.
- 잡기: `python3 bin/dvops.py slot take <내 ID>` — 0이면 경로 출력. 2(주인 출력)이면 `tf progress <내 ID> "개발 자리 대기: <주인>"` → `tf block <내 ID> <주인 하나>` → 끝. 깨어나면 다시.
  `tf block`이 거절되면 자리 없이 진행하고 결과에 "개발 자리 대기 불가: <에러>".
- 풀기: `python3 bin/dvops.py slot free <내 ID>` — done·drop 직전(실패여도), 다른 블로커를 걸고 끝낼 때. worktree는 둔다.
- 공용 작업본 C는 fetch·worktree 관리만(`cannot lock ref`면 잠깐 뒤 다시). 고치는 건 W에서만.

## 절차
0) 개발 자리 잡기.
1) C가 없으면 `gh repo clone vulpeszerda/moonlet work/moonlet`. `git -C C fetch origin`. W가 있으면 이어 쓴다.
   원격에 B가 있으면 `git -C C worktree add -B B ../wt/issue-<N> origin/B`, 없으면 `git -C C worktree add --no-track -b B ../wt/issue-<N> origin/main`.
2) 읽기: issue가 있으면 `gh issue view <N> -R R --comments`. directive만 있으면 티켓 title·body와 thread(Leader note)가 원문이다. 열린 PR이 있으면 `gh pr view B -R R --comments`. W 안의 Moonlet `CLAUDE.md`를 따른다.
   - IssueWatcher가 보내지 않은 티켓(`from_addr` ≠ /IssueWatcher — /UX 단계 티켓 등)이 issue를 고치면, 본문 끝에 담당 표시 `<!-- moonlet-tf:ticket <내 짧은 ID> -->`(예 `DV-960`, `moonlet.`을 붙이면 IssueWatcher가 못 읽는다)를 단다. 이미 다른 ID 표시가 있으면 그 줄을 바꾼다(본문은 `--json body`로 받아 표시만 더하고 `--body-file`로). IssueWatcher는 남이 보낸 티켓을 볼 수 없어, 표시가 없으면 `in-progress` 1시간 뒤 "DV 멈춤"으로 라벨을 떼고 다시 넘긴다(DV-973). #N이 열린 채 끝내고 이어 받을 단계가 없으면 끝내기 전에 `in-progress`를 뗀다.
   - 화면에 보이는 것이 바뀌는 일이면 아래 "UX 명세 확인"부터(명세가 없으면 구현하지 않는다).
   - `design` 라벨이면 본문 `sha256:` 해시로 `tf fetch`해 그림대로(다르게 하면 PR에 이유). `on-hold`는 기다리지 않는다(사람이 "진행"한 것만 온다).
   - 모호함 / 운영 DB·설정·Cloudflare·Google/Firebase를 바꿔야만 됨 / 비밀 값이 있어야 빌드·테스트됨 → "멈출 때".
   - 열린 다른 issue·PR이 먼저 끝나야 함 → "기다릴 때".
   - 티켓 comments에 Leader가 덧붙인 같은 화면 UI 지시도 이 일이다(LEADER-433 — 작은 UI 수정을 PR 하나로). 같은 W·B·PR에 넣고(PR이 열려 있으면 커밋을 더해 push), 맞대 보기·done 결과에 지시마다 "원문 → 한 것"을 한 줄씩 적는다. 이미 머지했으면 새 issue 번호 없이 `fix/issue-<N>-2` 브랜치로 새 PR을 내고 결과에 "머지 뒤 덧붙음 → 새 PR"이라 적는다.
3) 구현: 가장 단순하게, SDUI로 되면 그쪽 먼저. 테스트를 더한다.
   버그를 고치다 보이는 모습까지 바꿔야 하게 되면 거기서 멈추고 "UX 명세 확인"의 "없으면"(짠 코드는 B에 커밋·push해 남긴다).
   핵심 성질은 진짜 입력 두 개 이상(실제 서버 화면 정의·실제 티켓 데이터)으로 확인한다.
   화면 틀(하단 막대·메뉴·top app bar)을 바꾸면 사람이 고른 구성(예: UP-63, `PhoneTabsTest.kt`)을 지키는지 본다. 고정 시험이 없으면 결정 번호 주석과 함께 더하고 PR에 "지킨 사람 결정: …". 사람 결정을 바꿔야만 되면 "멈출 때".
   **화면 모양 확인은 일마다 하지 않고 모아서 한다**(집주인 결정 2026-12-03, LEADER-1238 — 작은 UI 일 3건이 스냅샷 전/후 두 번에 50분 넘게 걸림).
   "화면을 바꿨다"는 **앱이 그리는 것이 바뀌었다**는 뜻이다 — 서버 화면 정의(`server/…/ui/screens/`의 SDUI JSON)만 바꿔도 든다. `client/`를 안 건드렸다고 빼지 않는다(PR #812 → LEADER-1051, LEADER-685).
   - 이 일 안에서 `build snap … before/after`, px 대비 재기, 움직임 프레임, 레이아웃·키보드 에뮬레이터(`android shot --ime`)를 **하지 않는다**. 그것만을 위한 빌드도 더 만들지 않는다(어차피 도는 `--tests` 시험이 남긴 그림은 봐도 된다).
     대신 머지한 그 실행에서 장부에 적는다(아래 "머지" 4): `python3 bin/dvops.py screens add <내 ID> <PR> <원 지시 LEADER-…|issue #…> <바뀐 화면 — 스냅샷 장면 이름·route, 쉼표> "<볼 점 — 요청한 눈에 보이는 효과·움직임>" [--emu]`(레이아웃·키보드·여백이면 `--emu`, 집주인 화면 지적·재지적이면 `--now`).
     모양 확인(DV-228 코드만 보고 완료, DV-1046 색 차이 6/255)은 타이머 `screen-verify`가 `screen-verify` 스킬로 묶어 한다. 그래서 PR에는 "화면 모양: 머지 뒤 묶음 검증", done 결과에는 "화면 모양: 묶음 검증 장부 #<줄>"이라 적는다 — "확인 못 함"이 아니다.
     그 화면이 스냅샷에 없으면 지금처럼 `NativeSnapshotTest`·`ShellSnapshotTest`에 장면을 더한다(묶음 검증이 찍을 수 있게, 시험은 `--tests`로 돈다).
   - 동작(누르기·복사·이동): `ImageComposeScene`에 포인터 이벤트를 보내 그 결과(콜백·클립보드·상태)를 확인하는 시험을 더한다. "눌러지는 자리"(앱바 제목 등 실제로 사람이 누르는 곳)를 누른다.
   - 이동·동작 버튼(다른 화면·세션 열기 — 서버 JSON의 `navigate` 등)은 고치기 전에 **형제 경로**를 꼽는다 — 고친 기능(도착 화면·세션 종류)으로 사람이 들어오고 그 안에서 움직이는 모든 길: ① 그 기능을 여는 모든 메뉴·버튼 ② 도착 화면에서 한 번 더 누르는 길([⋮]·시트·목록 줄 메뉴·이전 대화·보관함·[+ 새 대화]) ③ 그리는 쪽 둘 — 앱 화면(native)과, 그것을 모르는 옛 앱·데스크톱이 쓰는 SDUI 경로(LEADER-1056, DV-1708이 ①만 보고 ②③을 빠뜨림). PR·결과에 표 "길 · 고침/그대로 둠 · 이유"(DV-1717 꼴)를 싣고, "그대로 둠"에는 이유를 쓴다. 이 점검은 있는 입구를 모두 같이 고치는 것이다 — 입구를 줄이자는 판단은 하지 않고 따로 묻는다(UP-303).
     표의 줄마다 **W의 실제 서버 JSON으로, 사람이 실제로 들어오는 메뉴에서** 눌러 도착 화면을 찍는다: `python3 bin/dvops.py android shot <W 폴더 이름> <출력> <이름>='<누르기를 시작할 메뉴 화면>@<버튼 글자>'`(W 서버를 띄워 연다. 시작 화면일 뿐 — ②의 길은 도착 화면에서 이어 눌러 그 줄 끝 화면까지 찍는다). 도착 PNG가 의도한 그 화면인지 보고 PR·결과에 붙인다. 같은 노드가 다른 메뉴에서 된다는 것, JSON 시험, 등록표 시험은 이것을 대신하지 못한다 — 앱은 어느 메뉴 스택에서 열렸는지(예 `MENU_SCREENS`)로 다른 화면을 그린다(LEADER-1051). 못 눌러 본 줄은 "확인 못 함: 앱에서 이동 — <길>"이라 적고 issue를 "고쳤다"로 닫지 않는다(움직임 요구와 같은 기준).
   - 레이아웃·키보드·여백(Moonlet `CLAUDE.md`의 에뮬레이터 규칙, DV-596)은 장부 줄에 `--emu`를 달아 묶음 검증이 `android shot --ime`로 본다. PR에 "에뮬레이터: 머지 뒤 묶음 검증".
   - 데스크톱 실제 창(넓은 창·두 칸 화면·폭 제한): 집주인 Windows PC의 Moonlet을 `moonlet-rc`로 본다(moonlet-remote 스킬). 머지 전 코드는 `python3 bin/dvops.py windows-try <B>`로 띄우고, 머지·배포된 앱(머지 뒤 "실기기 확인")은 그대로. 찍기는 `python3 bin/dvops.py desktop-shot <내 ID> [창 제목 일부]`(사람이 2분 안에 썼으면 2 — 기다렸다 다시, 화면 이동은 rc 루프로). 이 맥에서는 창을 찍지 않는다(`screencapture`는 실행 권한·화면 기록 권한 밖, DV-827). PC가 꺼졌거나 허용이 꺼졌으면 "확인 못 함: 데스크톱 실제 창(PC 꺼짐)".
   **사람이 쓴 원문과 맞대 본다**(위는 "만든 것이 동작하나", 이건 "사람이 말한 그것을 만들었나" — DV-239, 복사 기능이 요청과 다르게 두 번 구현됨):
   - PR 전에 사람이 쓴 원문 문장(issue 본문·코멘트, 티켓 body에 옮겨진 사람 말)을 다시 꺼내, 구현된 동작을 "어디서 · 어떻게 하면 · 무엇이 된다"로 한 줄씩 맞대 본다.
     원문은 처음 받은 티켓만이 아니다 — 실행 중에 Leader가 덧붙인 comment도 원문이다. PR 전과 done 직전에 `tf show <내 ID>`의 thread에서 새 note를 본다(DV-411, 실행 중 붙은 LEADER-455를 못 보고 끝냄).
   - 원문이 콕 집은 형식(예: "%로")은 값이 없거나 0·최대치인 경계에서도 그 틀 안에서 보인다. 맞대 보기는 예시 표(mock)로 끝내지 않고, 경계 중 적어도 하나를 운영 실제 상태(운영 API 응답·실제 데이터)로 그려 본다 — 못 하면 "확인 못 함: 운영 경계값"(DV-285, %를 요청받고 값이 없을 때 "여유" 글자로 바꿔 운영에서 걸림, LEADER-409).
     집주인 로그인이 있어야 열리는 화면은 로그인을 흉내 내지 않는다: 배포 클론 코드로 그 화면의 계산 함수를 직접 불러 본다(예: `dvops.py claude-quota`). launchd 프로세스에서만 다를 수 있는 것(키체인 등)은 반영 뒤 `dvops.py owner-log`로 다음 실제 요청의 상태 코드·경고를 본다(DV-303).
   - AI 답(롤플레이·노바 등)의 프롬프트·지침·모델·후처리를 바꿨으면, 규칙을 지켰는지 센 수치(카드 사용 수·금지어 0건)는 **대리 지표**일 뿐이다. 실측 답 5턴 이상을 실제로 읽고 따로 판정한다: 번역투(추상명사 주어·비유 직역) · 캐릭터 밖 진행 안내 · 규칙 때문에 꺾인 흐름(카드는 어울릴 때만, 이어지는 화제 금지 안 함 — LEADER-1213) · 캐릭터 말투 유지(UP-363). 걸린 항목마다 답 문장 1~2개를 그대로 붙이고, PR·결과에 "대리 지표"와 "읽기 판정"을 나눠 적는다. 수치만으로 "됨"이라 쓰지 않는다(LEADER-1213·1234 — 두 번 다 집주인이 먼저 읽고 찾음, DV-6344).
   - 재지적이면(RULES.md) 이 맞대 보기를 구현 **전에** 표로 한다: 줄마다 "원 지적 항목(또는 기준 앱 동작) · 지금 상태 · 고칠 것 · 확인 캡처". 앞선 고침이 다룬 줄만이 아니라 원 지적과 기준 앱 동작 전체를 줄로 세운다.
     확인 캡처는 짧은 시험 장면이 아니라 실제 크기의 입력(긴 실제 답변, 실제 화면 정의)으로 그려 표의 모든 줄을 덮는다(DV-404→411 마크다운 굵게·표·문단 간격 누락, DV-369→390→414 앱바·탭을 Gmail과 맞대지 않음 — LEADER-456에서 비교표로 풀림).
     모양 줄의 캡처는 장부 `--now` 줄로 묶음 검증이 바로(다음 20분 타이머) 찍는다 — 표의 "확인 캡처" 칸에 장부 줄 번호를 적고, 장면이 실제 크기 입력을 쓰게 스냅샷 장면을 더한다.
   - 원문과 다르게 한 곳(범위를 좁힘, 동작을 바꿈, 예외에서 형식을 바꿈)이 있으면 구현 사정으로 조용히 바꾸지 않는다. PR·결과 첫머리에 "요청과 다른 점"으로 드러내고, 결정이 필요하면 LEADER-96으로 머지하지 않고 아래 "머지 요청"(이유 "요청과 다름 — <무엇>").
4) 테스트(전부 통과해야 다음):
   - 서버: 홈에서 `python3 bin/dvops.py pytest work/wt/issue-<N>`(cd 없이 그 트리 server/에서 `uv run pytest`, 뒤 인자는 pytest로 — DV-1031. `cd`·`uv run --directory`는 쓰지 않는다: 막히거나 뒤 상대 경로가 깨진다)(#405부터 기본이 나란히·live 뺌, 한 번 약 1분 — DV-625). 고치는 동안은 바뀐 시험 파일만(`… pytest work/wt/issue-<N> tests/<파일> -n 0`), 전체는 PR 전 한 번.
     내가 안 건드린 시험 하나가 실패하면 그 시험만 `-n 0`으로 다시 돌려 통과하면 끝(전체 다시 안 함), PR·결과에 "흔들림: <시험>".
   - 클라이언트(`client/`를 바꿨을 때만 — 서버만 바꿨으면 Gradle 시험·묶음은 돌리지 않는다. 3)의 이동 버튼 `android shot`과 장부 적기는 서버만 바꿔도 한다): Gradle은 늘 `python3 bin/dvops.py build gradle <내 ID> <W 폴더 이름> <인자…>`로
     (빌드 자리 동시 3개에 줄 서고, 실행과 떨어져 돈다. 20이면 같은 명령을 그대로 다시 — 다시 띄우지 않고 이어 기다린다. 직접 `./gradlew`는 막혀 있다, DV-678).
     sdk.dir 한 줄·JAVA_HOME은 명령이 맞춘다. JDK 확인은 `… build gradle <내 ID> <W> --version`.
     **빌드는 티켓당 두 번이 기준이다**(DV-986: 티켓당 3.5~5.3번, 전체 묶음을 3~5번 돌려 줄이 30분씩 밀렸다 — 묶음 하나가 자리를 5~15분 쥔다):
     - 중간 확인: `:shared:<모듈>:jvmTest --tests '<바꾼 화면·관련 시험>*'` **만**. android·desktop·web compile을 붙이지 않는다. 컴파일만 보려면 `:shared:ui:compileTestKotlinJvm`.
       같은 시험이 실패하면 고쳐서 같은 명령을 다시 — 이것은 묶음이 아니라 몇십 초다. 거르개는 실제 시험 클래스 이름과 맞아야 한다(없으면 Gradle이 실패).
     - 전체 묶음(층 규칙 2절 "관련 Gradle 빌드·테스트"): **PR(push) 직전 한 번**. 바뀐 곳에 맞춰 한 명령으로 묶는다:
     | 바꾼 곳 | 전체 묶음 |
     |---|---|
     | `shared/core`만 | `:shared:core:jvmTest :apps:android:compileProductionDebugKotlin` |
     | `shared/ui` | `:shared:ui:jvmTest :apps:android:compileProductionDebugKotlin` |
     | `apps/android`·`androidMain`·Gradle 설정(`*.gradle.kts`·`gradle/`) | 위에 더해 `:apps:android:assembleProductionDebug` (#575부터 flavor `alpha`·`production` — 이름에 flavor를 넣는다, DV-928) |
     | `apps/desktop`·`apps/web` | 그 앱의 compile 작업(`:apps:desktop:compileKotlin` 등) |
     - 묶음이 실패하면 실패한 시험만 `--tests`로 고쳐 통과시킨 뒤 묶음을 한 번 더(그것이 마지막). 묶음 뒤 코드를 또 고쳤으면 그 시험만 `--tests`로 보고, 묶음은 머지 직전 rebase 때의 한 번으로 갈음한다.
     - rebase 뒤(아래 "머지" 3): 같은 묶음 하나. rebase는 머지 직전에만 한다 — PR을 연 뒤 main이 움직일 때마다 하지 않는다.
     빌드는 맡긴 순간의 W 내용(SHA)으로 고정 빌드 worktree에서 도니, 기다리는 동안 다음 고칠 것을 읽고 고쳐도 된다(아직 줄에 있으면 같은 명령을 다시 부를 때 내용만 바꿔 줄 자리를 지킨다). 2분 기준(tf guide "LLM이 기다리기만 하는 긴 작업")으로 나눈다(DV-706, DV-707 측정):
     `--tests` 중간 확인은 그 자리에서 기다린다. 전체 묶음·`android shot`(약 3분)은 줄까지 30분을 넘길 수 있으니
     `tf await <내 ID> --timeout 3h --then "<깨어나 할 일: 무엇을 보고 다음 무엇>" -- python3 bin/dvops.py build --wait=10740 gradle …`로 맡기고 실행을 끝낸다.
     `--timeout 3h`와 `--wait=10740`은 함께 준다(기본 30분이면 줄+빌드가 못 끝나 다시 맡김, DV-986). await 하나에 빌드 하나, `--group`은 주지 않는다.
     `<내 ID>`는 늘 같은 표기로(W 폴더 이름도 같아야 이어 기다린다). 깨어나면 exit·log_tail로 잇고, 20·-15면 같은 명령을 다시 await.
     nested tf는 await로 안 되는 여러 단계 흐름이 생길 때 Leader에 먼저 보고(LEADER-677, `notes/dv678-build-queue.md`).
   - 못 돌린 것(iOS 등)은 PR에 "확인 못 함".
5) 비밀 값 검사(층 규칙 2절) — 걸리면 커밋하지 않는다.
6) PR: 커밋(끝 줄 `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`) → `git -C W push -u origin B` → `gh pr create -R R`(열려 있으면 push만).
   본문: 첫 줄 요약 · (있으면) 요청과 다른 점 · 배경 · 바꾼 것 · 테스트 결과(명령·결과·확인 못 한 것, 화면을 바꿨으면 "화면 모양: 머지 뒤 묶음 검증") · 머지 뒤 운영 반영 · `왜 이 범위인지: …` · issue가 있으면 `Closes #<N>`, directive만 있으면 대신 `집주인 지시 <directive>` · 끝 줄 `🤖 Generated with [Claude Code](https://claude.com/claude-code)`.
7) 넘기기: issue가 있으면 `gh issue edit <N> -R R --add-label in-review --remove-label in-progress`, issue에 PR 링크 코멘트. directive만 있으면 이 단계는 없음. PR 준비 시각(`date "+%H:%M:%S"`).
8) LEADER-96 범위면(MODULE.md "넘지 않는 선") 같은 실행에서 아래 "머지" 2)~6)을 approval = `LEADER-96`으로. issue든 directive든 같다(LEADER-569). 제외면 머지하지 않고 아래 "머지 요청".
9) 정리: `git -C C worktree remove ../wt/issue-<N>`(directive만 있으면 `../wt/directive-<N>`) → `git -C C worktree prune` → `git -C C branch -D B` → 자리 풀기.
   기다림·멈춤·머지 요청으로 끝나면 worktree는 두고 자리만 푼다. 못 지운 worktree·남은 daemon은 타이머 `build-clean`(`dvops.py build clean`)이 매시 치운다.
   issue를 열어 둔 채 done하면(단계 PR `Part of #N` 등) done 직전 `gh issue view <N> -R R --json labels`에 `in-progress`가 없어야 한다 — 있으면 `--remove-label in-progress`. 남으면 1시간 뒤 IssueWatcher가 "DV 멈춤"으로 세고, 두 번째면 needs-human이 잘못 달린다(DV-1042 → LEADER-855). 떼면 다음 감시가 다음 단계를 다시 넘긴다.
   done 결과: issue 또는 directive·PR 링크·머지 커밋 7자·운영 반영 커밋과 /health·배포 버전·시간 "PR 준비 → 머지 → /health". 성공이면 report하지 않는다. 실패면 report → done.

## UX 명세 확인 (화면에 보이는 것이 바뀔 때, LEADER-734)
화면 변경은 Leader → /UX `ui-design` → UX가 명세·시안을 실어 /DV moonlet-fix로 보내는 흐름이다. DV는 받은 명세대로 만든다.
- **UX 먼저**(명세가 있어야 함): 배치·문구·색·컴포넌트·이동 흐름이 바뀌는 일 전부, 크기와 상관없이.
- **바로 해도 됨**: 보이는 모습은 그대로 두고 동작만 고치는 버그(버튼이 안 눌림, 데이터가 안 뜸, 앱이 죽음) · 머지된 PR 되돌리기 · SDUI 모양과 똑같이 맞추는 네이티브 이전(DV-804 — 일부러 다르게 할 곳이 생기면 그 자리에서 UX 먼저).
- 명세 있음으로 치는 것: /UX가 보낸 moonlet-fix(body에 명세) · `design` 라벨 issue(UX가 쓴 명세) · Leader가 body에 UX 티켓 결과를 실어 보낸 것. 사람이 연 UI issue라도 `design` 라벨이 없으면 명세 없음.
- 보이는지 아닌지 애매하면 명세 없음으로 친다.
- **없으면** 구현하지 않는다:
  1) (코드를 이미 짰으면) B에 커밋·push해 남긴다. PR은 열지 않는다.
  2) issue가 있으면 issue에 "화면이 바뀌는 일이라 UX 명세를 먼저 받아요(moonlet tf)" 코멘트, `--add-label on-hold --remove-label in-progress`(IssueWatcher가 다시 넘기지 않게).
  3) `tf send /Leader report --title "[UX 명세 필요] <무엇이 보이게 바뀌는지 한 줄>" --body "<배경 · 보이게 바뀌는 것 · issue #N 또는 directive · 남긴 브랜치 B(있으면)>"`.
  4) 자리 풀기 → `tf drop <내 ID> "[UX 명세 필요] <같은 한 줄>"`. Leader가 /UX `ui-design`으로 다시 보낸다.

## 머지 요청 (LEADER-96 제외 PR)
done 글에 "머지 요청"이라고만 쓰고 끝내지 않는다. Leader가 보낸 티켓이면 Leader 티켓의 블로커라, 엔진이 그 글을 답으로 보고 Leader 티켓까지 닫는다(DV-520 → LEADER-547이 승인 없이 닫혀 집주인이 다시 지시함, LEADER-557).
1) `tf progress <내 ID> "머지 요청 대기: PR #<P> — <이유>"` → 자리 풀기(worktree는 둔다).
2) `tf send /Leader decision --title "머지 요청: PR #<P> — <이유 한 줄>" --body-file <파일> --data '{"question":"PR #<P>를 머지할까요?","recommendation":"<승인|거절>","reasons":"<왜 LEADER-96 제외인지>"}' --blocks <내 ID>`.
   body: 배경 · PR이 바꾸는 것 · 제외에 걸린 이유 · 머지하면 운영에 생기는 일 · `## 확인`(PR 링크·테스트 결과).
3) 실행을 끝낸다(RULES.md — 같은 턴에서 이어 일하지 않는다).
4) 다시 오면 log의 `blocker_resolved` 결과를 본다. 승인이면 approval = 그 decision 티켓 ID로 아래 "머지" 2)부터. 거절이면 PR에 이유 코멘트 → PR을 닫고 W 정리 → done(첫 줄 "머지 거절: <이유>"). 아직 사람 답을 기다린다는 답이면 그 티켓을 다시 블로커로 건다(`tf block <내 ID> <그 ID>`).

## 머지 (ops `merge_pr`, 위 8), 또는 "머지 요청" 4))
`tf charter DV` registered에 머지 허용 줄이 있을 때만.
1) 승인: `tf show <approval>` — Leader가 done 했고 이 PR을 가리켜야 한다. `LEADER-96`은 `tf show`가 거절되니 범위·제외로 확인.
2) `gh pr view <PR> -R R --json state,mergeable,headRefName,statusCheckRollup` — 열려 있고 충돌 없음. 이미 머지됐으면 5)·6)만 하고 done.
3) 매번 `git -C C fetch origin`. `origin/main`보다 뒤처졌으면 W에서(없으면 만들고) `git -C W rebase origin/main` → 테스트 다시(서버 전체 한 번, 약 1분이라 생략 규칙을 두지 않는다 — DV-625) → `git -C W push --force-with-lease`.
   안 뒤처졌으면 PR 본문 테스트 결과로 충분. "main보다 뒤처짐"으로 거절되면 3) 다시. 못 풀면 "멈출 때".
   머지 직전 `git -C C diff --stat origin/main origin/B`에서 내가 고치지 않은 파일·지운 파일을 본다. 있으면 남이 머지한 변경을 덮어쓴 것이다 — 머지하지 않고 바탕 위에서 3-way로 다시 합친다(옛 바탕 파일을 새 main에 그대로 올리지 않는다. #286이 PR 5개를 지움, DV-438).
4) `gh pr merge <PR> -R R --squash --delete-branch`, issue 라벨 `in-review`를 뗀다.
   앱이 그리는 것이 바뀐 PR이면 바로 `python3 bin/dvops.py screens add …`(위 3)의 꼴)로 장부에 적고, 줄 번호를 done 결과에 싣는다.
   바로 `git -C C fetch origin` → `git -C C show --stat --format= origin/main`이 PR이 고친 파일만인지 본다. 그 사이 머지된 남의 파일이 지워졌으면(DV-443: #286이 PR 5개를 되돌림)
   반영하지 않고 "멈출 때" — 기준점(c)에서 3-way로 다시 합친 복구 PR을 먼저 낸다.
5) `server/`를 건드렸으면 `server-deploy` 스킬.
6) `app-release` 스킬 "끝 확인". 승인 티켓에 "배포는 묶어서 나중에"가 있으면 하지 않고 "앱 배포 남음".
7) 보고(PR·머지 커밋 7자·운영 반영·앱 배포 또는 남은 반영) → done.
   머지 뒤 내가 찾은 후속 고침(낡은 문구 등)은 같은 실행에서 새 worktree로 잇지 않는다. done 결과 "남은 일"에 적는다. Moonlet issue로 연 것은 거기서 끝 — IssueWatcher가 DV에 넘기니 report하지 않는다(LEADER-1287·1289가 "할 일 없음"으로 닫힘, AU-109). issue가 아닌 남은 일만 `/Leader report`로 한 번 보낸다(`--fyi` 없이, `--refs <지시 티켓>`) — 지시는 `--close-on-done`으로 결과만 남기고 닫혀 결과 속 남은 일은 아무도 안 읽는다(DV-608이 이어 가다 2시간 실행이 됨 — DV-625, 자동 닫힘 — AU-47). Leader가 comment로 덧붙인 지시는 2)대로.

## ops — Moonlet issue 올리고 고치기
다시 시작한 실행이 issue를 또 올리지 않게 한다(DV-182).
1) notes에 "issue #N 올림"이 있거나 `gh issue list -R R --state all --search "moonlet-tf:ticket <내 ID> in:body"`에 걸리면 그 #N을 이어 고친다.
2) 없으면 `gh issue create -R R -t … -b "<본문>"$'\n\n'"<!-- moonlet-tf:ticket <내 ID> -->" --label in-progress` → **바로** `tf note <내 ID> "issue #N 올림"`.
3) 그 #N으로 위 절차 0)~9)(라벨은 이미 `in-progress`). 머지 승인은 이 ops 티켓, 보고는 done 결과.
4) IssueWatcher는 이 ops 티켓을 볼 수 없어 끝날 때까지 처리 중으로 본다(DV-232). #N이 열린 채로 끝내면(drop 포함) 끝내기 전에 `in-progress`를 뗀다.

## 기다릴 때 (대상은 구체적인 `owner/repo#N`)
대상이 없고 tf 기능이 필요하면 먼저 엔진 issue(`engine-issue` 스킬)를 올려 그 번호를 기다린다. 그 밖에 대상이 없으면 "멈출 때". issue에 코멘트:
```
moonlet tf가 이 issue를 잠시 미뤄요. 아래가 먼저 끝나야 해요.
- vulpeszerda/taskforce-engine#131 — (한 줄 이유)
끝나면(닫히거나 머지되면) 5분 안에 자동으로 다시 처리해요.
기다릴 필요가 없으면 `waiting-on` 라벨을 떼고 본문 `## 의존` 절에서 그 줄을 지워 주세요.
<!-- moonlet-tf:waiting-on vulpeszerda/taskforce-engine#131 -->
```
(여럿이면 불릿과 표시 줄 대상을 공백으로 나란히.) `gh issue edit <N> -R R --add-label waiting-on --remove-label in-progress` → report → done(첫 줄 "의존 대기: <대상>").
directive만 있으면(issue 없음) 위 코멘트·라벨 없이 `tf note`로 같은 내용(대상·이유)을 남기고 → report → done.

## 멈출 때 (사람만 풀 수 있을 때만)
issue에 이유와 사람이 무엇을 하면 다시 움직이는지 코멘트, `--add-label needs-human --remove-label in-progress` → report → done(첫 줄 "사람 판단 필요: <이유>"). PR을 열었으면 열어 두고 W도 남긴다.
directive만 있으면(issue 없음) 위 코멘트·라벨 없이 `tf note`로 같은 내용을 남긴다.
