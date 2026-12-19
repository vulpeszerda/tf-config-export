# 원천: ST-37 (/DV, record, 2026-11-04, UP-177, DV-288)

## facts
- Moonlet 서버는 Claude 남은 사용량 %를 맥 Claude 로그인 토큰(키체인 "Claude Code-credentials" 또는 ~/.claude/.credentials.json 중 만료 전·가장 늦게 만료되는 것)으로 api.anthropic.com/api/oauth/usage를 불러 받는다(claude_quota.py, 60초 기억, 실패하면 %를 아직 못 받음 표시). 2026-11-04 운영 첫 조회 성공: five_hour 6%, seven_day 25% 사용.
- 운영에서 보일 Claude 사용량 줄은 DV의 `python3 bin/dvops.py claude-quota`로 배포 클론 코드로 직접 계산해 확인한다(토큰은 출력 안 함).
- DV `dvops.py release-due`는 클라이언트 시험 소스(`**/src/*Test/**`)만 바뀐 경우를 배포 대상에서 뺀다(DV-288).

## 정리
ST-35/36(DV-284)에서 "rate_limit_event는 utilization을 안 주니 계정 OAuth 토큰 조회(AR-22 D안)가 필요하고 집주인 결정이 먼저다"라고 남긴 것의 후속이다.
UP-177에서 집주인 승인을 받아 D안(계정 토큰 조회)을 실제로 넣었고 운영에서 성공했다 — facts/investigations.md의 해당 항목에 이어 붙인다.

태그: tf 엔진 동작, 사용 한도, claude-usage
