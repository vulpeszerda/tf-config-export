---
name: app-release
description: "개발 티켓(build·moonlet-fix) 끝내기 직전 '끝 확인', ops release_app, 앱 배포 다음 실행의 점검"
---

# 스킬 app-release — 머지된 클라이언트 PR을 배포할 때
쓰는 때: 개발 티켓(build·moonlet-fix)을 끝내기 직전 "끝 확인" · ops `release_app` · 배포 다음 실행의 점검.
`tf charter DV`에 "앱 배포"와 "층 규칙 2절을 따른다"가 함께 든 줄이 있을 때만. 없으면 "R&R 등록 대기". C = `work/moonlet`.

## 끝 확인 (묶기, DV-168·UP-113·DV-261)
머지가 몇 분 간격으로 이어지면 기기가 그때마다 큰 파일을 다시 받는다(DV-261: 17시간 6번). 그래서 배포는
"다른 개발 티켓(build·moonlet-fix·ops)이 줄에 없고 마지막 클라이언트 머지 뒤 30분 조용할 때"만 한다(3시간 묵으면 무조건).
기다린 것은 타이머 `release-batch`(30분마다, gate가 배포할 때만 claude를 깨움)가 모아 배포한다.
P0가 아닌 build·moonlet-fix는 배포할 것이 있어도 늘 넘긴다(10 "앱 배포 넘김(release-batch)") — 큰 개발 맥락에서 release-run을 이어 부르면 턴마다 그 맥락을 다시 읽어 사용량을 쓴다(DV-788). 타이머는 sonnet·작은 맥락으로 배포한다.
`python3 bin/dvops.py release-due <내 ID>`:
- 10 "앱 배포 넘김(<ID>)"·"앱 배포 대기"·"앱 배포 보류: <앱> — #N(근거)": 결과에 그대로 적고 배포하지 않는다.
  "앱 배포 보류" 줄이 0과 함께 나오면 그 앱은 빼고 "배포 필요"에 나온 앱만 배포한다.
- 11 "배포할 변경 없음": 끝.
- 0 "배포 필요: <앱>": 아래 절차.
바로 배포: 내 티켓이 P0이고 클라이언트를 머지했을 때 · `release_app`을 받았을 때(10은 무시, 11이면 끝 — 보류는 무시하지 못한다, 2) prep이 다시 거른다).
`release_app`(Leader가 보낸 배포 지시. 배포 상태 화면 '지금 배포'·'다시 시도'는 PR #406부터 tf를 거치지 않고 서버가 `scripts/release-now.sh`를 바로 띄운다, LEADER-617): target(`android`·`desktop`=Mac·`windows`)에 든 앱만 배포한다 — 다른 앱이 "배포 필요"여도 손대지 않는다.
body(또는 Leader가 옮긴 data)에 "강제 업데이트(--mandatory): 예 — 집주인이 배포 상태 화면에서…"가 있을 때만 그 앱 스크립트에 `--mandatory`를 붙인다(그 배포의 사람 승인). 그 밖의 강제 업데이트는 사람 승인 티켓이 없으면 하지 않는다.
배포 중·실패는 스크립트가 서버 `releases/<앱>/status.json`에 남기고 화면이 보인다(실패 이유 = 스크립트 `✘` 줄) — 따로 쓰지 않는다.
타이머 `release-batch`로 깨어났으면 gate 출력이 release-due의 "배포 필요"다 — 바로 아래 절차, 끝나면 보고는 `--fyi` report.

## 배포 보류 (AR-37, LEADER-511)
사람이 머지된 앱 PR을 고치거나 되돌리라고 하면, 그 PR이 실린 앱은 고침이 머지될 때까지 기기에 내보내지 않는다(RULES.md).
보류 표시는 `~/srv/moonlet/locks/release-holds.json` 하나이고('지금 배포' 버튼의 `release-now.sh`도 이 파일을 읽는다, PR #406), 쓰기는 `python3 bin/dvops.py release-hold add|lift|list`로만 한다.
- 걸기: 받은 티켓 body에 "배포 보류: PR #N"이 있으면 **첫 단계로** `release-hold add <N> <내 ID> "<이유 한 줄>"`. ops `release_hold`(target "PR #N")도 같다.
- 풀기: 고친(또는 되돌린) PR을 머지한 뒤 같은 티켓에서 `release-hold lift <N> <내 ID>` → 바로 "끝 확인". ops `release_lift`도 같다.
- 보는 자리 셋(모두 같은 판정 — 마지막 배포..대상에 그 앱 경로를 바꾼 `(#N)` 커밋이 있나):
  `release-due`(3시간 강제 배포보다 먼저) · `release-prep`(P0·`release_app`도 거침) · 게시 직전 `--precheck`(빌드 중에 걸린 보류와 내 티켓의 `tf cancel` 요청도 잡음).
- 보류 하나가 그 앱 배포 전체를 붙잡는다(main을 통째로 빌드). 다른 앱은 그대로 나간다.

## 절차
0) `python3 bin/dvops.py lock take release <내 ID>`. 2(주인 출력)이면 "앱 배포 남음(다른 실행 <주인>이 배포 중)"으로 끝.
   8) 전에, 실패여도 반드시 `python3 bin/dvops.py lock free release <내 ID>`.
1) 앱은 release-due 출력대로(android: `client/apps/android`·`client/shared` · desktop(macOS)·windows: 둘 다 `client/apps/desktop`·`client/shared`).
   Mac·Windows는 버전 파일을 따로 둔다(`version.properties`·`version-windows.properties`, LEADER-551) — 한쪽이 실패해도 다른 쪽은 나가고, 실패한 쪽만 다음 release-due에 다시 뜬다.
2) `python3 bin/dvops.py release-prep <내 ID>` — 작업본 main·깨끗 확인 → `merge --ff-only origin/main` → 비밀 파일 symlink(내용 안 읽음) → 로컬 versionCode가 게시된 `latest.json` version_code보다 작지 않은지(작으면 지난 버전 PR이 main에 없음, DV-199) → 보류 확인 → 전 값 `tmp/rel-<내 ID>.json`. 1이면 "실패하면".
   - 3 "[앱 배포 보류] …"(변경 있는 앱이 모두 보류)이면 실패가 아니라 멈춤 — 아래 "멈추면". 0과 함께 "[앱 배포 보류] <앱>" 줄이 나오면 그 앱은 3)에서 돌리지 않는다.
   - 작업본에 커밋 안 된 `version.properties` 변경이 남아 있으면(끊긴 실행이 손으로 바꾼 흔적), 지우기 전에 게시된 `latest.json`과 값을 맞춰 본다 — 지난 끊긴 실행이 게시까지 했을 수 있다(DV-199·DV-392).
   - 1 "versionCode < 게시된 version_code"가 뜨면: 끊긴 실행이 게시만 하고 커밋을 못 넣은 것(DV-199·DV-392, 두 번째라 스크립트로 만듦) —
     `python3 bin/dvops.py release-catchup <android|desktop|windows>`로 그 버전 파일을 게시된 값에 맞추고, 5)처럼 "Android 0.1.x 게시 반영" 제목으로 커밋·PR·머지(새 빌드·게시는 하지 않음, PR 본문에 "DV-199와 같은 유형"이라고 적는다) → 다시 2)부터.
3) 버전 = 그 앱 버전 파일의 `versionName` 마지막 자리 +1(2)가 앱마다 현재 값을 출력. 데스크톱 스크립트는 OS마다 스스로 계산한다).
   변경 내용은 가족이 읽을 한국어 존댓말 한 줄 — release-due가 출력한 이번 배포의 커밋(PR)만 보고 새로 쓴다. 앞 배포·notes의 문구를 옮기지 않는다(LEADER-572, 같으면 release-run이 거절).
   먼저 `tf progress <내 ID> "앱 배포 중(게시 전) <앱> <버전>"`(Leader가 멈출 배포를 찾는 표시).
   스크립트는 직접·`run_in_background`로 부르지 않고 `release-run`으로만 띄운다(DV-566 — 백그라운드 셸은 실행이 끝나면 같이 죽어 DV-562가 Windows 빌드를 9번 다시 걸었다).
   release-run은 실행과 떨어진 프로세스로 띄우고 9분까지 기다린다. 이미 띄운 것이 있으면 다시 안 띄우고 그것을 기다린다. Bash `timeout` 600000:
   - `python3 bin/dvops.py release-run <내 ID> android <버전> "<변경 내용>" --precheck "python3 /Users/stella/workspace/moonlet/.taskforce/homes/DV/bin/dvops.py release-hold-check <내 ID> --app android"`
   - `python3 bin/dvops.py release-run <내 ID> desktop "<변경 내용>" [--only mac|windows] --precheck "python3 /Users/stella/workspace/moonlet/.taskforce/homes/DV/bin/dvops.py release-hold-check <내 ID> --app desktop --app windows"`
     desktop·windows가 둘 다 뜨면 `--only` 없이 한 번(알림 한 번), 하나만 뜨면 `--only mac`(=desktop) 또는 `--only windows`, `--app`도 그 앱만.
   종료 20(진행 중)이면 같은 명령을 다시 부른다 — 20이 나오는 동안 턴을 끝내지 않는다. 실행이 끊겨 다시 깨어나도 같은 명령이면 이어 본다(새 빌드 없음).
   - 종료 4 = 한쪽만 게시(출력 `✘` 줄이 실패한 쪽) — 게시된 쪽은 4)·5)를 하고, 실패한 쪽은 "실패하면"으로 report(같은 실행에서 다시 돌리지 않는다).
   - 종료 1 = 실패(문구 거절이면 문구만 새로 써 다시). 그 밖의 1은 다시 띄우지 않는다.
   - 종료 5 = 다른 배포('지금 배포' 버튼 등)가 그 플랫폼 잠금(`~/srv/moonlet/locks/release-<android|desktop>.lock`)을 쥠 — 실패 아님. "앱 배포 남음(다른 배포 중)"으로 결과에 적고 끝(다음 release-batch가 다시 본다).
   - 종료 6 = 다른 배포가 막 그 번호를 게시(버전 파일이 뒤처짐) — 실패 아님. 2) release-prep부터 다시.
   - 종료 3 "게시 전 확인이 멈춤"은 실패가 아니라 멈춤 — 그 앱은 게시·알림·버전 올림이 모두 없다. 아래 "멈추면".
   MSI는 artifact가 아니라 draft 릴리스 `msi-<run>`으로 넘어온다(저장 한도 대기 없음). 워크플로를 고친 PR은 머지 전 `python3 bin/dvops.py windows-build-check <브랜치>`.
- 멈추면(prep 3 또는 스크립트 3): 그 앱은 4)·5)를 하지 않는다(버전 PR 없음, 다음 배포가 같은 번호를 쓴다). 다른 앱이 남았으면 그 앱만 이어 한다.
  잠금 풀기 → /Leader에 report `[앱 배포 멈춤] <앱> <버전> — <release-hold-check·prep 출력 줄>`("기기에 나가지 않았다"를 함께). 내 티켓에 취소 요청이 있었으면 그 뒤 drop(이유 = 취소 요청).
4) `python3 bin/dvops.py release-verify tmp/rel-<내 ID>.json android=<버전> desktop=<버전> windows=<버전>`(게시한 앱만) — 1이면 실패.
5) 버전 PR: `git -C C switch -c release/<날짜>-<버전들>` → `git -C C add client/apps/*/version*.properties` → 비밀 값 검사 → 커밋(예: "Android 0.1.6 · 데스크톱 Mac 1.0.5 · Windows 1.0.5 게시", Co-Authored-By) →
   push → `gh pr create`(배포한 것·확인한 `latest.json` 값·운영 반영 "없음") → `gh pr merge --squash --delete-branch` → `git -C C switch main` → `git -C C branch -D <브랜치>` → `git -C C merge --ff-only origin/main`.
6) 잠금 풀기 → 보고 `## 확인`: 앱별 버전·version_code(전 → 후), 배포 커밋(origin/main 7자), 변경 문구, 버전 PR 링크, 보낸 screen-review, 4) 출력의 `changes.jsonl` 줄(있음/없음 — "없음"이면 /Leader report, DV-1431).
7) 화면 회귀 점검(DV-210, LEADER-296): release-due가 출력한 커밋별 "화면 파일"로 바뀐 route(`<메뉴 키>[/하위]`)를 골라, **배포 하나에 한 장**으로 묶는다
   (route마다 따로 보내면 UX 줄이 서서 집주인 지시가 45분 밀렸다 — AU-55, DV-1087).
   `tf send /UX screen-review --title "배포 <버전> 뒤 화면 회귀 확인(<route 수>곳)" --body-file tmp/sr-<내 ID>.md --data '{"route":"<route>, <route>…","concern":"배포 <버전> 뒤 회귀 확인 — 화면별 판정을 결과에"}'`(블로커로 걸지 않는다).
   body는 route마다 한 줄 `- <route>: <무엇이 바뀌었나> (PR #N)`.
   - 네이티브 화면(`me/`·`messages/`·`vpn/`·`claude/`·`admin/` 등) → `shell/Shell.kt` `Destination`의 그 메뉴 키.
   - 렌더러(`sdui/`)·`components/` → 그 PR이 고친 화면의 route(PR 제목·본문, 예: "tf 화면" → `tf`). 못 고르면 `home`.
   - `theme/`·`shell/` 전체 틀 → `home`(그 줄에 "전체 틀 변경").
   - 화면 파일 없음(업데이트·코어·빌드만) → 보내지 않는다. 배포 실패면 보내지 않는다.
- 실패하면: 더 손대지 않고 /Leader에 P0 report(`[앱 배포 실패] …`, 단계와 에러 원문 — 비밀 값 줄은 "비밀 값 포함으로 생략"). 게시에 성공한 앱이 있으면 그 앱 버전 파일만 5)대로(스크립트는 게시한 쪽 파일만 올린다).
- 빠지는 것(사람 승인): 강제 업데이트, 머지 안 된 코드, 빌드·테스트를 확인 못 한 PR.

## 배포 다음 실행에서
- `~/srv/moonlet/data/usage/latest.md`의 오류 줄에서 방금 버전의 새 오류를 Grep으로 보고 한 줄 적는다(서버 오류·느린 API는 따로 조사하지 않는다).
- 데스크톱을 배포했으면 `/Users/stella/.local/bin/moonlet-rc devices`와
  `/Users/stella/.local/bin/moonlet-rc ps 'Get-Process Moonlet -ErrorAction SilentlyContinue | Select-Object Path,ProductVersion | Format-List'`의 `ProductVersion`을
  `releases/windows/latest.json` `version_name`과 비교 — 같으면 "PC 새 버전 받음", 다르면 "앱 안 업데이트 고장 의심"(조사), 볼 수 없으면 "확인 못 함"(사람에게 묻지 않음).
