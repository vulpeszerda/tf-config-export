---
name: screen-verify
description: "타이머 screen-verify 게이트가 1로 끝났을 때 — 장부에 모인 머지된 화면 변경을 origin/main 스냅샷 한 번으로 묶어 모양을 확인하고, 문제는 새 moonlet-fix로"
---

# 스킬 screen-verify — 머지된 화면 변경 묶음 검증
근거: 집주인 결정(2026-12-03, LEADER-1238) "이건 모아서 별도 티켓에서 비정기적으로 검증하도록해" — moonlet-fix 한 건마다 찍던 전/후 스냅샷을 빼고 여기서 모아 본다.
지키는 이유는 그대로다: 코드만 보고 "됐다" 하지 않는다(DV-228) · 눈에 보이는 효과는 값으로 잰다(DV-1046, 색 차 6/255로 집주인 3회 지적).
장부·조건은 `python3 bin/dvops.py screens …`(`bin/dvops_screens.py` 머리말). 게이트가 줄을 이미 내 것으로 잡아 두었다.
앱 배포는 기다리지 않는다(배포 길에 스냅샷 시간을 넣지 않는다). 이 일은 개발 자리를 잡지 않는다(빌드 자리만 쓴다).

1) 줄 보기: `screens list <내 ID>` — 줄마다 PR·바뀐 화면(장면 이름·route)·볼 점·에뮬레이터 여부, 그리고 비교 기준(지난 검증 그림 폴더).
2) 자리: `git -C work/moonlet fetch origin` → `git -C work/moonlet worktree add --detach ../wt/screens-<내 ID> origin/main`(W, 이미 있으면 이어 씀).
3) 찍기(한 번): `tf await <내 ID> --timeout 3h --then "screen-verify 4)부터: work/snap-<내 ID>/after/png를 기준과 비교" -- python3 bin/dvops.py build --wait=10740 snap <내 ID> screens-<내 ID> after` → 실행을 끝낸다.
   "에뮬레이터" 줄이 있으면 같은 실행에서 따로 하나 더 맡긴다: `python3 bin/dvops.py android shot screens-<내 ID> --ime work/screen-<내 ID>/emu <이름>='<화면>[@<누를 것>]' …`(줄들의 화면을 한 명령에 모두).
   줄의 화면 PNG가 snap 결과에 없으면(예: `ComicDesktopTest.drawDesktopComic`처럼 따로 된 jvmTest 장면) Grep으로 그 이름을 그리는 테스트를 찾아 `python3 bin/dvops.py build gradle <내 ID> screens-<내 ID> --snap-dir work/snap-<내 ID>/after :shared:ui:jvmTest --tests <클래스>`로 같은 png 폴더에 더 그린다(DV-13225, 34초).
4) 비교: 기준이 있으면 `python3 bin/dvops.py snap-same <기준 폴더> work/snap-<내 ID>/after/png > work/snap-<내 ID>/same.txt`로 달라진 그림 이름을 얻는다(없으면 처음이라 줄의 화면만 본다).
   첫 줄 `다름 N(배치 · 글자만 · 잡음만)` — 이름이 찍히는 것은 "배치 다름"뿐이다. "글자만"(모든 차이가 글자 한 줄 높이 안 + 화면 json이 날짜·시각·숫자만 다름)은 찍을 때마다 바뀌는 날짜 글자라 열지 않는다(DV-8390). 장부 줄의 화면은 분류와 상관없이 본다. 모두 보려면 `-v`.
   - 줄마다 그 화면 PNG를 Read로(기준이 있으면 나란히) 보고 의도하지 않은 차이(높이·여백·색·글자 넘침)와 "볼 점"을 본다. 대비·구분이 볼 점이면 `python3 bin/dvops.py px <png> <면A x,y> <면B x,y>`의 채널 차·대비비를 적는다(명세에 최소 차이가 있으면 넘는지). 움직임이면 시간 단계별 프레임 장면(`ShellSnapshotTest.drawPaneTransitions` 꼴)이 있는지 보고, 없으면 "확인 못 함"으로 쓰고 맡긴다.
   - 장부 줄에 없는데 "배치 다름"으로 나온 그림은 시각·임의 값으로 늘 바뀌는 것인지 본다(예: 날짜 글자 길이로 줄바꿈이 바뀌어 높이가 몇 px 달라짐). 아니면(남의 머지가 망가뜨림) 아래 5)처럼 Moonlet issue나 moonlet-fix로.
5) 결과 적기: 문제없으면 `screens mark <내 ID> <줄> ok`. 문제면 원래 일과 이어서 새 moonlet-fix를 보낸다:
   `tf send /DV moonlet-fix --title "<화면>: <문제 한 줄>(묶음 화면 검증, PR #<P>)" --body-file <파일> --data '{"directive":"<원 지시>"}' --refs <원래 DV 티켓> --refs <원 지시> --attach <문제 그림>`
   (body: 장부 줄 · PR 번호 · 무엇이 어떻게 달라 보였나와 잰 값. issue가 원 지시면 data는 `{"issue":N}`). 모양을 원래 명세와 다르게 바꿔야만 고쳐지면 moonlet-fix 대신 `/Leader report "[UX 명세 필요] …"`.
   그다음 `screens mark <내 ID> <줄> "문제 → DV-…"`(또는 `→ LEADER-…`).
6) 기준 넘기기: `screens base <내 ID> work/snap-<내 ID>/after/png`. 정리: `git -C work/moonlet worktree remove ../wt/screens-<내 ID>` → `git -C work/moonlet worktree prune`.
7) 보고: `tf send /Leader report --fyi --title "화면 검증: <N>건 봄 · 문제 <M>건" --body "<줄마다 PR·화면·결과(ok/문제 → 티켓)>"` → done(같은 내용, daily-report에 실린다). 문제 티켓이 있으면 `--fyi`를 뺀다.
