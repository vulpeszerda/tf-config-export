---
name: tool-missing
description: "모듈이 uv·Java·명령을 못 찾는다고 알려 올 때(report·incident·drop 어느 모양이든)"
---

# 스킬: tool-missing — 모듈이 `uv`·Java·명령을 못 찾는다고 알려 올 때(report·incident·drop 어느 모양이든)

사람에게 엔진 환경(launchd plist·셸 설정)을 고쳐 달라고 하기 전에 아래 순서를 지킨다(LEADER-69 — UP-23·29 두 번 다 사람 답 뒤에도 실제로는 안 됐다).

1. 그 모듈이 자기 실행 설정(`module.toml` [run]의 절대 경로·환경 변수 등)으로 고치게 한다. Leader는 improve로 알리고, /DV는 자기 것을 직접 고친다.
2. 그 모듈 실행 **안에서** `uv --version`처럼 실제로 잡히는지 확인하게 한다.
3. 모듈별 실행 환경을 엔진이 지원하지 않아 못 고치면 /DV engine-issue.
4. 엔진 plist를 바꿔야만 될 때만 @up에 올린다(`human-task` 스킬). 답이 와도 /DV 조회 ops로 엔진 실행 환경에서 도구가 잡히는지 확인한 뒤 닫는다.
