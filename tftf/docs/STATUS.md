# tftf 진행 상황 · 이어받기 (2026-10-28)

새 세션은 이 파일 → `CLAUDE.md` 순서로 읽는다. tf 설계·구현 단계(STAGE1 7-1)는 tf 레포 `docs/STAGE1.md`에 있다.

## 이름과 자리 (2026-10-28)
| 이름 | 무엇 | 어디 |
|---|---|---|
| **tf** | 범용 멀티에이전트 라이브러리(엔진·인터페이스·SDK·코어 팩·설계 문서) | GitHub `vulpeszerda/taskforce-engine` |
| **tftf** | tf를 개선하기 위한 tf 인스턴스(= 옛 "프로젝트 #0") | `~/workspace/tftf` (이 폴더) |
| tf 설치본 | tftf가 쓰는 tf. `pip install git+ssh://…@main`(클론 없음) | `~/workspace/tftf/.venv` |
| tf 작업본 | DV가 브랜치·구현·PR을 하는 클론 | DV 홈 `work/taskforce-engine` |

옛 `~/workspace/taskforce`는 나뉘어 `~/workspace/_archive/`에 보관. 개발용 클론(`~/workspace/taskforce-engine`)과 실행본 클론은 지웠다.
층(인스턴스·중첩 층)마다 티켓 DB·엔진·번호 공간이 따로다. 중첩 층은 연결부(거울 티켓)로만 통한다.

## 지금 어디까지
| 단계 | 상태 |
|---|---|
| S1-0~S1-3 | 완료 — tf 레포, 엔진, SDK, 코어 6모듈 |
| S1-4 셀프 호스팅 | **완료**(tf PR #40) — ④ 네 경로 모두, tftf가 tf issue를 직접 처리(#23~#33) |
| S1-5 루프 실측 | 진행 중 — Leader 08:30·09:00 첫 실행 정상(10-28). 초기 운영용으로 LN·AU 매시(:10·:40), ST 매일 03:00(사람 지시 10-28, LEADER-824 — S1-5 실측 뒤 다시 정함) |
| S1-6 데모 인스턴스 | 종료(10-30, 사람 지시) — `~/workspace/tf-demo`·launchd `com.stella.taskforce-demo`·노드 `tf-demo:/` 모두 내리고 지움 |

## tftf가 tf issue를 처리하는 체계 (T-0101)
```
EW(스크립트, cron */5) ─ 열린 issue 1건 + in-progress 라벨 ─▶ DV(engine-fix)
DV: 작업본에서 브랜치 → 구현·테스트 → PR(Closes) → squash 머지 → .venv에 다시 설치 → tf restart
실패·설계 변경이면 needs-human 라벨 + Leader 보고
```
- 한 번에 issue 하나, 오래된 것부터. EW는 claude를 안 써서 issue가 없으면 비용 0.
- `tf restart`(#33): 도는 실행이 끝나면 엔진이 스스로 다시 뜬다. 10:04 재시작부터 엔진이 이 기능을 가짐.
- 10-28 오전 사람 요청으로 들어간 것(모두 tftf가 처리): #36 역할 접두어 번호(LEADER-4 같은 형식), #37 진행 한 줄, #38·#45 엔진 전체 사건 훅·`taskforce watch`,
  #39 대시보드(`bin/taskforce dashboard .`, 127.0.0.1), #46 티켓 진행 스레드(에러 포함), #33 `tf restart`.
- 10-28 오후: #78 노드 트리, #79·#83·#87 명령줄 사람 창구(JSON), #80·#81 사용량 한도 연쇄 incident 수정 — 모두 머지.
- **사람 창구는 moonlet**(`~/workspace/personal/moonlet`, tf 모니터링 메뉴)이 맡는다 — `~/.config/taskforce/nodes.toml`(노드 목록)과 각 노드의 `cli`로 읽고 처리한다.
  그래서 tf 웹(대시보드·허브·터널)은 상시로 띄우지 않는다(사람 결정 10-28). 대신 **엔진은 상시 실행**해야 노드 목록에 보인다.

## 사용량
- 10-28 하루(00:00~10:40) 실행 115번, 실행 요약 기준 약 42달러 — 대부분 DV의 tf issue 처리(건당 0.5~2달러)와 Leader 조율. 병렬 처리가 들어가면 시간당 사용량이 2~3배.
- 예산 상한은 아직 없다(T-0061: 1단계는 수집만).

## 층 규칙 (T-0099)
- `.taskforce/rules.md`(사람만 고침) — 엔진이 모든 모듈·안쪽 층에 전달, claude 모듈은 프롬프트 맨 앞에.
- 0절: tf와 tftf가 무엇인지. 1절: 글쓰기 — 배경을 모르는 IT 고등학생도 이해하게. 2절: 개선은 먼저 tf(엔진·SDK / 코어 팩)에 올릴지 판단하고 이유를 적는다.

## 결정해 둔 것 (요약)
- 사람 창구는 tftf 몫이 아니다 — `@up`으로 사람 inbox에 올리는 데까지. 보드·시각화는 사람 쪽 도구(tf issue #20 닫음).
- 완료 기준 ④는 건수가 아니라 경로별 1회, 채우려고 일부러 만들지 않는다(T-0097·T-000026).
- 엔진은 상시 실행(launchd `com.stella.taskforce-p0`, 데모는 `com.stella.taskforce-demo`). 사람 창구는 moonlet, tf 웹은 안 띄움.
- 남은 문제: LN이 근거 티켓을 열람하지 못함 — LN이 learn 때 제안하면 사람이 결정.

## 일하는 방식(사람의 선호 — 반드시 지킬 것)
- 답변은 한국어 존댓말, 20대 초반 여대생 말투, 이모지 없음, 과한 칭찬 없음.
- **사람이 의견을 물으면 내 의견을 먼저 분명히 말한다.** 선택지만 늘어놓지 않는다.
- **자꾸 묻지 않는다.** 확정된 결정에서 따라 나오는 세부는 처리하고 알린다. 정말 사람 결정만 묻는다.
- 공유 문서는 HTML + SVG, `share-file`로 링크, 이전 링크는 내린다.
- tf 변경은 tftf(EW→DV)가 한다. 개발 세션은 tf 문제를 발견하면 issue만 올린다.
- 모듈 홈은 블랙박스 — 개발 세션이 직접 고치지 않는다(지시는 `ticket send`로 Leader에게, Moonlet 앱 세션에서는 `mcp__moonlet_tf__send`).

## 실행 방법
```bash
cd ~/workspace/tftf
launchctl kickstart -k gui/$(id -u)/com.stella.taskforce-p0   # 엔진 재시작
launchctl bootout gui/$(id -u)/com.stella.taskforce-p0        # 멈춤(도는 모듈 실행도 정리됨 — #24)
bin/taskforce module pause . <모듈> --reason "…" / module resume . <모듈>   # 모듈 하나 멈춤·재개(#27)
launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/com.stella.taskforce-p0.plist   # 다시 켜기
bin/taskforce ticket send . "…"           # 사람 → Leader
bin/taskforce ticket inbox .              # 사람에게 온 것(@up)
bin/taskforce ticket answer . <id> "…"    # 결정·보고 하나에 답
bin/taskforce ticket apply . answers.txt  # 답변 여러 건 반영
```
로그: `~/Library/Logs/taskforce-p0.log`
