# tf 인스턴스 구성 export (tftf · moonlet tf)

2026-12-19 기준 `~/workspace/tftf`, `~/workspace/moonlet` 두 tf 인스턴스의 **모듈 구성과 프롬프트**를 그대로 옮긴 것입니다.
다른 곳에서 같은 구성을 세울 때 씁니다.

엔진: `taskforce @ git+ssh://git@github.com/vulpeszerda/taskforce-engine.git@03029a0c908d3ff6c87f80d6a3f747693d37142e` (각 폴더 `TF_VERSION.txt`)

## 들어 있는 것
```
<인스턴스>/
├── CLAUDE.md · docs/ · bin/taskforce   # 운영 문서·래퍼
├── hooks/ (tftf)                        # 바깥 훅 스크립트
└── .taskforce/
    ├── config.toml · rules.md           # 층 설정 · 층 규칙
    ├── hooks/ (moonlet)
    └── homes/<모듈>/
        ├── CHARTER.md GOALS.md MODULE.md RULES.md   # 모듈 프롬프트
        ├── agent.toml · module.toml                 # 에이전트·모듈 설정
        └── schemas/ skills/ tools/ bin/ scripts/ knowledge/ *.py
```
모듈: tftf = Leader AR AU DV EW LN ST / moonlet = Leader AR AU DV IssueWatcher LN MW ST SentryWatcher UX

## 뺀 것
실행 상태·산출물: `tickets.db` `events.jsonl` `runs/` `attachments/` `backups/` `api.sock`, 모듈 홈의 `work/ notes/ tmp/ designs/ builds/ state/ snapshots/`,
`state.json`, 티켓별 결과·PR·보고 메모, 이미지, `__pycache__`, `secrets.toml`(원래 git 밖).

## 다른 곳에 세울 때 고칠 것
- 경로: `/Users/stella/workspace/...` 가 config.toml 훅, agent.toml, 도구 곳곳에 박혀 있습니다 → 새 위치로 바꾸기.
- `instance` 이름, `peers`, launchd 라벨(`com.stella.taskforce-*`).
- 비밀 값(`secrets.toml`, GitHub·Sentry 토큰)은 새로 넣어야 합니다.
