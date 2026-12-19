# tftf — tf를 개선하기 위한 tf 인스턴스

**tf**(GitHub `vulpeszerda/taskforce-engine`)는 범용 멀티에이전트 라이브러리다. **tftf**는 그 tf로 띄운 인스턴스이고,
목적은 tf를 더 좋은 라이브러리로 만드는 것이다 — tf issue를 감시해 고치고(EW → DV), tf 위에서 도는 자기 모듈도 개선한다.

**새 세션은 먼저 `docs/STATUS.md`(진행 상황·이어받기·사람의 선호)를 읽는다.** tf 설계 문서는 tf 레포 `docs/`에 있다.

## 지도
```
tftf/
├── CLAUDE.md · docs/STATUS.md   # 이 인스턴스의 운영 문서 (git)
├── bin/taskforce                # 사람 창구·운영 래퍼 → .venv/bin/taskforce
├── .venv/                       # tf 설치본(pip, GitHub main) — 클론 없음. 머지 뒤 DV가 다시 설치하고 tf restart
└── .taskforce/                  # 인스턴스 상태
    ├── config.toml · rules.md   # 설정 · 층 규칙(사람만 고침) — git
    └── homes/ tickets.db events.jsonl runs/ attachments/ backups/   # 실행 상태 — git 밖
```

## 사람이 이 세션에서 일을 맡길 때
사람은 tftf의 "바깥"이라 **Leader에게만** 일을 줄 수 있다(다른 모듈에 직접 보내지 못한다 — Leader가 나눠 준다).
Moonlet 앱 세션(그리핀)에서는 아래 셸 명령 대신 `mcp__moonlet_tf__send/inbox/show/answer`를 쓴다. 옛 `human` 명령은 없어졌고 `ticket`이 대신한다.
| 사람이 원하는 것 | 이 세션이 할 일 |
|---|---|
| tftf에 일 맡기기 | `bin/taskforce ticket send . "<지시>" [--title …] [--priority P1] [--refs T-…]` — 지시문은 층 규칙 1절대로(배경·할 일·끝나면 보고할 것) |
| 맡긴 일·보고 확인 | `bin/taskforce ticket inbox .` · `bin/taskforce ticket show . <id>` |
| 보고 확인·결정 답하기 | `bin/taskforce ticket answer . <id> "<결과>"` 또는 여러 건은 `ticket apply . <파일>` 형식(`- T-… | 채택/확인/코멘트 | …`) |
| tf 코드 문제·개선 | tf 레포에 GitHub issue(층 규칙 1절대로) — EW가 5분 안에 집어 DV가 PR·머지 |
사람의 말을 옮길 때는 출처를 남긴다(예: "사람 지시(대화, 날짜)").

## 일하는 법 (개발 세션)
- **tftf의 일은 tftf가 한다.** 개발 세션은 사람 창구를 돕고(위 표의 send·inbox·answer), tftf가 못 하는 일만 한다.
- **tf 코드는 직접 고치지 않는다** — 문제를 발견하면 tf 레포에 issue를 올린다. EW가 5분마다 집어 DV가 PR·자동 머지한다(T-0101).
- 엔진은 launchd(`com.stella.taskforce-p0`)로 상시 실행 중이다. `bin/taskforce run`을 따로 띄우지 않는다(같은 인스턴스에 엔진 둘 금지).
- 모듈 홈(`.taskforce/homes/`)은 블랙박스다 — 직접 고치지 않고, 필요하면 Leader에게 지시해 improve 티켓으로 간다.
- 층 규칙(`.taskforce/rules.md`)은 사람만 고친다. 개발 세션도 issue·PR·문서를 쓸 때 같은 규칙(1절 글쓰기)을 따른다.
- 비밀 값은 어디에도 쓰지 않는다.
