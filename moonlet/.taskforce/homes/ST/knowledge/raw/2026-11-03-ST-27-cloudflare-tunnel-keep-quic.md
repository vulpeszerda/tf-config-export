# 원천: ST-27 (from /Leader, record, fyi)

## facts
- Cloudflare Tunnel 전송 방식: QUIC 그대로 둔다. 앱 다운로드 느림(0.6~2.1Mbps) 대책으로 HTTP/2 시험을 추천했으나 집주인이 그대로 두기를 골랐다(UP-172). 불편은 배포를 묶어 횟수를 줄이는 것으로만 줄인다. 같은 안을 느림만으로 다시 묻지 않는다.

## source
UP-172 (refs: LEADER-400)
