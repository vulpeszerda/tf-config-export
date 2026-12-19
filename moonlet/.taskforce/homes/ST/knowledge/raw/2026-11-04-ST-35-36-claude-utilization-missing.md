# 원천: ST-35, ST-36 (/DV, record, 2026-11-04)

## ST-35 facts (source: DV-284)
- Claude CLI stream-json의 rate_limit_event는 평소(status allowed·rejected) utilization(사용률)을 주지 않는다 — 2026-11-04 운영 tf 공용 파일 ~/.cache/taskforce/claude-usage.json에서 five_hour·seven_day 모두 utilization null. tf SDK(_rate_limit)는 값을 그대로 옮기므로 tf 문제가 아니다. Claude 남은 %를 늘 보려면 다른 출처(계정 OAuth 토큰으로 api.anthropic.com/api/oauth/usage 조회, AR-22 설계 D안)가 필요하다.

## ST-36 facts (source: DV-284, fyi)
- Claude CLI의 rate_limit_event는 utilization(사용률)을 주지 않는다 — 운영 tf 공용 파일 ~/.cache/taskforce/claude-usage.json의 five_hour·seven_day가 모두 utilization null(2026-11-04 확인). tf SDK _rate_limit은 값을 그대로 옮기므로 tf 문제가 아니다.
- Moonlet의 Claude 남은 사용량 줄은 utilization이 없으면 "%를 아직 못 받음"으로 쓴다(Moonlet PR #211). %를 늘 보이려면 계정 OAuth 토큰으로 사용량 조회(AR-22 설계 8절의 D안)가 필요하고, 집주인 결정이 먼저다.

## 정리
두 티켓이 같은 사실(utilization 항상 null)을 담고 있어 facts/investigations.md에 하나로 합쳐 기록한다.

태그: tf 엔진 동작, 사용 한도, claude-usage
