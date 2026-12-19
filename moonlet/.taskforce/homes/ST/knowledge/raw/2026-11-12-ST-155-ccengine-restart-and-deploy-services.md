# ST-155 record (출처: moonlet.DV-878, trace LEADER-772)
- 그리핀 세션 엔진(com.stellaforge.moonlet.ccengine)은 재시작해도 쉬는 대화는 이어지고, 도는 턴(running·queued)만 interrupted로 끊기며 열린 질문은 만료된다(store.recover). 빈 때 판단은 /v1/health running+queued=0.
- 배포 클론 ~/srv/moonlet/app에서 도는 launchd 서비스는 server·ccengine·lanproxy(Caddy, ops/caddy/) 셋이다. 확인: dvops.py svc-age
