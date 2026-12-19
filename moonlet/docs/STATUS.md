# moonlet tf 진행 상황 · 이어받기 (2026-10-28)

새 세션은 이 파일 → `CLAUDE.md` 순서로 읽는다.

## 이름과 자리
| 이름 | 무엇 | 어디 |
|---|---|---|
| **Moonlet** | 가족용 개인 앱(서버 + KMP 클라이언트) | GitHub `vulpeszerda/moonlet`, 사람 체크아웃 `~/workspace/personal/moonlet` |
| **moonlet tf** | Moonlet을 개선하기 위한 tf 인스턴스(노드 `moonlet:/`) | `~/workspace/moonlet` (이 폴더) |
| tf 설치본 | `pip install git+ssh://…taskforce-engine@main` | `.venv` |
| Moonlet 작업본 | DV가 브랜치·구현·PR을 하는 클론 | DV 홈 `work/moonlet` (첫 작업 때 만든다) |

## 지금 어디까지
- 10-28 구축: tf 설치, `taskforce init`, 코어 6모듈(Leader·AU·AR·DV·ST·LN, 팩 기본값) 설치·등록, 층 규칙 작성, launchd 상시 실행.
- 사람 창구는 Moonlet 앱의 tf 메뉴(노드 목록으로 자동 노출). tf 웹(대시보드·허브)은 띄우지 않는다.
- 아직 없음: Moonlet issue 감시 모듈(tftf의 EW 같은 것). 필요하면 Leader에게 지시해 AR 설계 → DV 설치로 들인다.

## 타이머(팩 기본값)
Leader sweep 매일 08:30 · daily-report 매일 09:00, AU 감사 7일, ST 정리 7일, LN 학습 30일.

## 결정해 둔 것
- Moonlet 코드는 DV 작업본에서 PR로만. 사람 체크아웃은 건드리지 않는다.
- 운영 서버는 배포 클론 `~/srv/moonlet/app`에서 돈다(10-29 이전). 설정 `~/srv/moonlet/server.env`, 데이터 `~/srv/moonlet/data/`,
  두 체크아웃의 `server/.env`는 그 symlink. 이전 전 plist·`.env` 백업은 `~/srv/moonlet/*.bak`.
- 테스트 통과 후 머지된 서버 PR의 재시작은 상시 승인 — DV가 pull·재시작·health까지 한다(규칙 2절).
  데이터를 바꾸는 재시작·강제 업데이트·운영 설정·배포 외 가족 알림은 여전히 사람 승인.
- 빌드·테스트 통과 후 머지된 클라이언트 PR의 앱 배포도 상시 승인 — 실행·확인·버전 PR까지 DV(규칙 2절). 비밀 파일은 `~/srv/moonlet/{secrets,server.env,client.local.properties}`로
  옮겼고 사람 체크아웃의 `.secrets`·`client/local.properties`·`server/.env`는 그 symlink(`.secrets`는 `.git/info/exclude`에 추가).
- 10-29 배포: Android 0.1.5(6) · 데스크톱 1.0.4(5), 버전 PR #41 — 개발 세션이 사람 지시로 실행.
- tf 자체 문제는 tf 레포 issue로(tftf가 처리).
- 10-29 tf 설치본을 `main`으로 다시 설치(UP-52, 커밋 번호 `87c6f89`에 묶여 자동 업그레이드가 멈췄던 것). 같은 날 tf 재설치·엔진 재시작도
  상시 승인으로 DV에게 맡겼고, "사람에게 명령 실행을 부탁하지 않고 결정만 묻는다"를 규칙에 넣었다(규칙 2절).
