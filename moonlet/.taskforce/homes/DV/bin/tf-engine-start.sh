#!/bin/sh
# moonlet tf 엔진 시작 스크립트 — launchd com.stella.taskforce-moonlet이 부른다(UP-379 가, DV-7630).
# 자동 실행용 Claude 1년 토큰 파일이 있으면 그 값을 CLAUDE_CODE_OAUTH_TOKEN으로 넣고 엔진을 띄운다.
# 파일이 없거나 비면 아무것도 넣지 않는다 — 지금처럼 키체인 사본으로 돈다.
# 토큰 값은 어디에도 찍지 않는다. 시작 때 본 것(파일을 쓴 시각·넣었나·시작 시각)만 state/claude-token.txt에 남긴다.
# 타이머 claude-token(bin/dvops_ctoken.py)이 이 줄과 지금 파일을 견줘, 파일이 바뀌면 엔진을 다시 켠다.
# 이 스크립트 안 무엇이 실패해도 엔진은 뜬다(마지막 exec).
F="$HOME/.secrets/claude-code-oauth-token"
S="/Users/stella/workspace/moonlet/.taskforce/homes/DV/state/claude-token.txt"
seen=none
loaded=0
if [ -e "$F" ]; then
  seen=$(/usr/bin/stat -f %m "$F" 2>/dev/null) || seen=none
  [ -n "$seen" ] || seen=none
  t=$(/usr/bin/tr -d ' \t\r\n' < "$F" 2>/dev/null)
  if [ -n "$t" ]; then
    CLAUDE_CODE_OAUTH_TOKEN="$t"
    export CLAUDE_CODE_OAUTH_TOKEN
    loaded=1
  fi
  t=
fi
/bin/mkdir -p "${S%/*}" 2>/dev/null
echo "$seen $loaded $(/bin/date +%s)" > "$S" 2>/dev/null
exec /Users/stella/workspace/moonlet/.venv/bin/taskforce "$@"
