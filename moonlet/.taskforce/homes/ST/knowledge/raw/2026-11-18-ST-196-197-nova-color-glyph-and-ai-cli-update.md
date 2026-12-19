# ST-196 · ST-197 들어온 그대로 (2026-11-18)

## ST-197 (from /DV, source moonlet.DV-1173)
- 이 맥의 AI CLI 업데이트 방식(DV-1173 확인): Claude Code는 brew cask가 새 버전 폴더를 깔고 옛 버전 폴더를 지운다(Caskroom에 버전 하나만 남음). Codex·Kimi·OpenCode는 npm install -g가 /opt/homebrew/lib/node_modules 아래 패키지 폴더를 통째로 바꾼다. grok은 ~/.grok/downloads에 새 파일을 받고 링크만 바꾸며 옛 파일이 남는다. 그래서 AI 사용량 자동 업데이트 대기는 grok만 빼고 기다린다.
- AI 사용량 업데이트 대기 요청은 ~/srv/moonlet/data/agent-updates.json에 저장된다(PR #722, agent_updates.py).

## ST-196 (from /Leader, source moonlet.UP-263, moonlet.UP-264, moonlet.LEADER-899)
- 노바 버튼 색은 핑크 유지(#BF3989/#DB61A2), 성운 보라 추천과 다름 (UP-264)
- 노바 문양 네 갈래 별은 너무 제미나이같아 거절, 광원 효과 표시가 있는 아이콘으로 재검토 (UP-263)
- 노바 문양 시안 거절 4회째: UP-253 꽃무늬, UP-258 말풍선, UP-259 장미, UP-263 네 갈래 별
- 해석(확인 안 됨): 다른 회사 AI 표시를 닮은 모양은 피한다. 빛을 내는 효과(광원·발광)가 눈에 보이는 쪽을 원한다.
