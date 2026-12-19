#!/bin/sh
# 사람 지시(directive) 흐름의 Leader 깨어남·비용 한 줄 (LEADER-433). 사용: scripts/directive-cost.sh <since ISO> [until ISO]
# 흐름 = 같은 trace(/:LEADER-N)의 티켓들. 기간 밖 실행은 빠진다(기간 경계에 걸친 흐름은 일부만 셈).
set -e
if [ -n "$2" ]; then
  out=$(tf observe --usage --since "$1" --until "$2" --limit 10000)
else
  out=$(tf observe --usage --since "$1" --limit 10000)
fi
printf '%s' "$out" | jq -r -f "$(dirname "$0")/directive-cost.jq"
