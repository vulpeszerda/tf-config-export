# moonlet tf — Moonlet 앱을 개선하기 위한 tf 인스턴스

**Moonlet**(GitHub `vulpeszerda/moonlet`)은 집주인과 가족만 쓰는 개인 앱이다. **moonlet tf**는 tf(`vulpeszerda/taskforce-engine`)로 띄운
인스턴스이고, 목적은 Moonlet을 더 좋은 앱으로 만드는 것이다 — Moonlet의 기능·버그·운영 문제를 처리하고, 이 층의 모듈 자신도 개선한다.

**새 세션은 먼저 `docs/STATUS.md`(진행 상황·이어받기)를 읽는다.** Moonlet 설계는 Moonlet 레포 `CLAUDE.md`, tf 설계는 tf 레포 `docs/`에 있다.

## 지도
```
~/workspace/moonlet/
├── CLAUDE.md · docs/STATUS.md   # 이 인스턴스의 운영 문서 (git)
├── bin/taskforce                # 사람 창구·운영 래퍼 → .venv/bin/taskforce
├── .venv/                       # tf 설치본(pip, GitHub main) — 클론 없음
└── .taskforce/                  # 인스턴스 상태 (instance = "moonlet", 노드 ID moonlet:/)
    ├── config.toml · rules.md   # 설정 · 층 규칙(사람만 고침) — git
    └── homes/ tickets.db events.jsonl runs/ attachments/ backups/   # 실행 상태 — git 밖
```
- Moonlet 소스: 사람의 체크아웃은 `~/workspace/personal/moonlet`(이 층은 건드리지 않음). DV는 자기 홈의 `work/moonlet` 클론에서 PR을 만든다.

## 사람이 이 세션에서 일을 맡길 때
사람은 이 층의 "바깥"이라 **Leader에게만** 일을 줄 수 있다(Leader가 나눠 준다). 평소 창구는 Moonlet 앱의 tf 메뉴(`tf` → `moonlet:/`).
| 사람이 원하는 것 | 이 세션이 할 일 |
|---|---|
| 일 맡기기 | `bin/taskforce human . send "<지시>" [--priority P1] [--refs …]` — 지시문은 층 규칙 1절대로(배경·할 일·끝나면 보고할 것) |
| 맡긴 일·보고 확인 | `bin/taskforce human . inbox` · `bin/taskforce human . show <id>` · `bin/taskforce human . summary` |
| 보고 확인·결정 답하기 | `bin/taskforce human . answer <id> "<결과>"` 또는 여러 건은 `apply` 형식(`- LEADER-… | 채택/확인/코멘트 | …`) |
| tf 코드 문제 | tf 레포에 GitHub issue(층 규칙 1절대로) — tftf가 처리한다 |
사람의 말을 옮길 때는 출처를 남긴다(예: "사람 지시(대화, 날짜)").

## 일하는 법 (개발 세션)
- **moonlet tf의 일은 moonlet tf가 한다.** 개발 세션은 사람 창구를 돕고, 이 층이 못 하는 일만 한다.
- 엔진은 launchd(`com.stella.taskforce-moonlet`)로 상시 실행 중이다. `bin/taskforce run`을 따로 띄우지 않는다(같은 인스턴스에 엔진 둘 금지).
- 모듈 홈(`.taskforce/homes/`)은 블랙박스다 — 직접 고치지 않고, 필요하면 Leader에게 지시한다.
- 층 규칙(`.taskforce/rules.md`)은 사람만 고친다. 운영 서버 재시작·앱 배포는 사람 승인 사항이다(규칙 2절).
- 비밀 값은 어디에도 쓰지 않는다.

## 실행 방법
```bash
cd ~/workspace/moonlet
launchctl kickstart -k gui/$(id -u)/com.stella.taskforce-moonlet   # 엔진 재시작
launchctl bootout gui/$(id -u)/com.stella.taskforce-moonlet        # 멈춤
launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/com.stella.taskforce-moonlet.plist   # 다시 켜기
bin/taskforce pause . <모듈> --reason "…" / resume . <모듈>       # 모듈 하나 멈춤·재개
bin/taskforce nodes                                                # moonlet:/ 가 running인지
```
로그: `~/Library/Logs/taskforce-moonlet.log`
