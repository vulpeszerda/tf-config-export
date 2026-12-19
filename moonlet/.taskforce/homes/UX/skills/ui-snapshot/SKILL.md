---
name: ui-snapshot
description: "화면을 점검할 때(screen-review·sweep) — 스냅샷, 코드 읽기, 첫 화면 표, 실제 모양 확인, 일곱 질문 보는 법, 고칠 곳 찾기"
---

# 스킬: ui-snapshot — 화면 하나를 실제 모습으로 점검하기

화면을 점검하는 실행(screen-review·sweep)에서 읽는다. 판단 기준(일곱 질문·숫자 기준)은 RULES.md에 있고, 여기는 그 답을 얻는 방법이다.
실행 요령(권한에 걸리는 명령 등)은 `notes/how-to.md`.

## 쓰는 이름
- R = `vulpeszerda/moonlet` · C = `/Users/stella/workspace/moonlet/.taskforce/homes/DV/work/moonlet`(DV 작업본, git 읽기만)
- V = `/Users/stella/workspace/moonlet/.taskforce/homes/UX/view/moonlet`(UX 홈의 읽기 전용 클론). 없으면 홈에서 한 번 `git clone https://github.com/vulpeszerda/moonlet view/moonlet`.
- 스냅샷 `snapshots/<커밋 앞 7자>/`: `json/<이름>.json`(화면 JSON) · `png/<이름>.phone.png`(360×780dp 첫 화면) · `png/<이름>.full.png`(360dp 폭, 끝까지). 시험 데이터로 앱과 같은 Compose 렌더러가 그린 것.
- SDUI 화면 코드 `server/moonlet_server/ui/screens/*.py`, 등록 목록 `screens/__init__.py`.
- DS 기준: `git -C C show origin/main:docs/design-system.md`와 `CLAUDE.md`의 디자인 시스템 규칙. 홈에 사본을 두지 않는다. 어느 것을 봤는지 note에 적는다.

## 1. 스냅샷
1. `python3 tools/view-sync.py`를 **글자 그대로**(인자 없이) 부른다. V를 fetch → `checkout --detach origin/main` 하고 마지막 줄에 커밋 앞 7자를 찍는다. tf가 V에 직접 부르는 `git fetch`·`checkout`을 막아서(tf #518·#521, UX-404·405) 이 스크립트로만 한다(UX-406).
   같은 V에서 `ui-snapshot.sh`가 돌고 있으면(다른 UX 티켓의 await 등) 맞추지 않고 exit 2로 끝난다 — 겹쳐 돌면 렌더러 시험이 깨진다(UX-441: AW-518 EOFException). 그때는 받아 둔 스냅샷으로 보거나, 끝난 뒤 다시 부른다. 스냅샷은 이 실행에서 view-sync가 성공한 뒤에만 돌린다.
   실패하면 `git -C V rev-parse --short=7 origin/main`(마지막으로 받은 것)으로 보고, 결과 `## 확인`에 "V 맞추기 실패: <에러 첫 줄>, 받아 둔 <7자>로 봄"을 적는다.
2. `snapshots/<7자>/`가 있으면 다시 돌리지 않는다. 없으면(이것도 전체 경로로 시작해야 허용 줄에 맞는다) `/Users/stella/workspace/moonlet/.taskforce/homes/UX/view/moonlet/scripts/ui-snapshot.sh <UX 홈>/snapshots/<7자> > <UX 홈>/notes/<티켓>-snapshot.log 2>&1`(run_in_background, 몇 분).
3. 스냅샷은 앱보다 낮은 렌더러 버전으로 그려질 수 있다(UX-36: 시험 `X-Moonlet-UI: 3`, 앱 5 — 렌더러 5에서만 나오는 복사 버튼이 스냅샷에 없어 놓침). 대상 화면 코드의 `client_version`·`*_RENDERER` 조건을 Grep으로 찾아, 스냅샷 버전에서 빠진 노드는 3절 "실제 모양"으로 따로 그린다.
   대상 화면의 `phone.png`·`full.png`를 Read로 보고 `json`을 읽는다. 상태별 스냅샷(예: `tf-module-paused`)도 본다. 네이티브(`native:…`)는 코드로만 본다.
4. 실패하거나 V·스크립트가 없어도 멈추지 않는다. 2의 첫 화면 표로 대신 하고, note·결과에 `스냅샷 실패: <에러 첫 줄>`(또는 `스냅샷 없음: …`)을 적고 /Leader에 report한다 — Leader가 DV에 넘길 일이 생긴다.
5. 돌린 명령과 본 파일을 `tf note`에 남긴다.

## 2. 코드와 첫 화면 구성
- 파일 내용·찾기는 1에서 맞춘 V를 Read·Grep으로 본다. 이력(`log`·`show <커밋>`)만 C에서 보되, C는 fetch하지 않는다(DV가 당긴다) — C의 `origin/main`이 V보다 뒤면 그만큼은 V 파일로 본다. V가 없으면 C에서 `git -C C show origin/main:<경로>`·`ls-tree -r --name-only origin/main -- <폴더>`. 둘 다 없으면 "Moonlet 소스 없음"으로 drop.
- 읽을 것: 대상 화면 파일, `server/moonlet_server/ui/nodes.py`·`icons.py`, 렌더러 `client/shared/ui/**/sdui/Style.kt`·`ServerScreen.kt`, 테마 `client/shared/ui/**/theme/Theme.kt`.
- 스냅샷이 있으면 `phone.png`에서 위부터 노드 순서·대략 높이·강조를 적고, 780dp 아래로 밀린 것은 `full.png`로 적는다.
- 없으면 첫 화면 표: 줄마다 `노드 · 높이 dp(근사) · 누적 dp · 강조`, 누적 780dp에 "첫 화면 끝" 선. 목록 개수를 모르면 흔한 경우(예: 5개)로 잡고 그렇다고 적는다.
- 이용 기록 요약 `/Users/stella/srv/moonlet/data/usage/latest.md`(Read로 이 파일만)에 대상 화면이 나오면 그 수치를 note에 적는다. 없거나 막히면 `이용 기록 요약 없음: <에러 첫 줄>`.

## 3. 실제 모양 확인
화면 코드가 데이터로 갈라지는 곳(`if`·개수·상태·선택지)을 꼽고, 갈래마다 실제로 나오는 모양을 `tf show`·`tf dir`·`gh` 조회나 그 데이터를 만드는 코드로 확인한다.
`json/`에 없는 모양은 그 모양으로 첫 화면 표를 그려 점검하고, issue에 "시험 데이터 보강: <빠진 모양>"을 적는다. 본 갈래·빠진 모양을 note에 남긴다.

## 4. 일곱 질문(RULES.md)에 답하는 법
| 질문 | 보는 법 |
|---|---|
| 1 온 이유 · 2 자주 쓰는 동작 | `phone.png`(없으면 첫 화면 표)에서 위치·누적 dp. 1의 "빠진 것"은 화면 코드가 부르는 서버 모듈(외부 API 클라이언트·DB 표)이 가진 값·부를 수 있는 기능과 `nodes.py` 노드 목록을 화면에 보이는 것과 맞대 "안 쓰는 것" 목록으로 적는다. 바깥 API 문서·남의 홈 파일은 못 여니 코드에 있는 것까지만 보고, 더 필요하면 가진 모듈에 첨부로 달라고 한다. 다시 보기 점검도 1은 앞 답을 "구조가 같다"로 옮기지 않고 새로 답한다 |
| 3 위험·가끔 쓰는 동작 | 맨 위·가장 큰 버튼·채운 강조색 버튼에 멈춤·삭제·취소·끄기가 있나. 목록 줄의 `icon_button`(누르는 칸 48dp)은 줄의 주 동작인가 — 아니면 문제 |
| 4 조건부 버튼 | 버튼을 감싼 `if`를 찾아 조건이 맞을 때·안 맞을 때 둘 다 그림. 맞을 때 첫 화면 안인지, 주변보다 묻히지 않는지 |
| 5 이동·늘어남 | 등록된 다른 메뉴까지 누르는 수(홈을 거쳐야만 가면 문제). 메뉴를 2~3배로 늘린 360dp 표. 메뉴 목록을 정하는 곳을 V의 `client/shared/ui`·`server/moonlet_server/ui`에 Grep 도구로 찾기(`git grep`은 막힌다) |
| 6 고정 영역 | 스크롤해도 따라오는 줄 수. 한 장으로 안 보이면 `full.png`와 코드(노드가 스크롤 영역 밖인지, 렌더러가 제목을 따로 그리는지) |
| 7 일마다 누르는 수 | 일 2~3개 × (하단 탭부터 끝까지 누름·스크롤) 표 |
답과 근거(그림 위치·누적 dp·노드 순서)를 `tf note`에 적는다.

## 5. 나머지 관점
여백·정렬, 글자 sp, 대비(테마 hex로 직접 계산 — 계산해 둔 값은 `notes/how-to.md`), 360dp 대응, 문구, 화면 사이 일관성.
DS: 화면 코드의 hex·크기 숫자 직접 쓰기, 목록에 없는 모양(sweep이면 지난 점검 뒤 새로 생긴 것), 배치 규칙 위반(위험 동작 채운 버튼, 조건부 버튼은 같은 자리에 흐리게 등).

## 6. 고칠 곳 찾기(진행 건)
- 모양: (가) DS 기존 컴포넌트·토큰 → (나) 기존 컴포넌트에 변형 → (다) 새 컴포넌트·토큰. (나)·(다)는 갈래 B.
- 위치: (1) SDUI 화면 코드만 → (2) `nodes.py`에 이미 있는 속성(padding·spacing·style·color 토큰·`row(wrap)`·weight)을 화면 코드에서 쓰기 → (3) 렌더러·테마·네이티브·`nodes.py`·`icons.py` 고치기(갈래 B, 렌더러·네이티브는 앱 배포). (3)이면 "SDUI로 하면 어디까지 되는지"도 적는다.
- 갈래와 그 이유를 note에 적는다.
