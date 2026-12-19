---
name: timer-check
description: "사전 확인 게이트([gates])가 붙은 정기 일정(sweep·daily-report·usage-report)이 claude까지 왔을 때 쓴다 — gate.output 읽기, sweep 절차."
---

# 게이트를 지나 온 정기 일정

## 게이트가 하는 일 (tf issue #310)
`agent.toml [gates]`의 스크립트가 먼저 돈다. 종료 코드 0이면 claude 없이 끝난다.
- sweep·daily-report·usage-report(`timer-gate.py`): 지난 같은 일정 뒤 남이 만든 티켓·module.* 사건(backoff 빼고)·실패한 실행(종료 코드 75 빼고)이 없으면 끝
  (usage-report는 전날 자신 말고 사용량이 없으면 끝).
내게 왔다면 `gate.output`의 근거부터 본다.
성장 점검(growth-check)은 AR이 자기 타이머·게이트로 한다(사람 지시 LEADER-1165, tf #397) — Leader 몫이 아니다.

## sweep (08:30)
- 오래 막힌 티켓, 전제가 바뀐(log의 premise_changed) 티켓을 고치거나(`tf ticket edit` — doing이면 `tf ticket pause` 뒤) cancel·supersede한다.
- notes/pending.md에 끝난 줄이 남았으면 지운다.
- `tf observe` 출력은 파일로 받고 jq로 필요한 칸만 본다 — 통째로 받으면 1.5~1.9만 자가 sweep 비용의 큰 몫이 된다(LEADER-1114, 다시 LEADER-1238).
  열린 티켓은 `tf observe --stats --since <지난 sweep> > work/<티켓>/stats.json` 뒤
  `jq -c '.groups[]|select(.open>0)|{to,kind,open}' work/<티켓>/stats.json`만 본다.
  게이트를 깨운 사건을 볼 때도 칸만 고르지 말고 개수부터: `jq 'group_by(.type)|map({type:.[0].type,n:length})'`, 펼칠 땐 한 type만 `.[0:20]`
  (LEADER-1307: 칸은 골랐지만 사건 전부를 펼쳐 2.5만 자).
