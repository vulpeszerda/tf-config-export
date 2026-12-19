# 원천: ST-24 (from /DV, record)

## facts
- Moonlet 앱 업데이트 다운로드가 느린 원인(DV-259, 2026-11-03 측정): 서버 코드·파일 크기·집 회선 대역폭이 아니라 Cloudflare Tunnel(cloudflared)이 쓰는 QUIC 프로토콜로 추정된다.
- 측정값: 로컬(127.0.0.1:8790)에서 데스크톱 설치 파일(82.7MB) 받기 0.17초(약 493MB/s) — 서버 코드는 문제없음. 공개 주소(moonlet.stella-forge.com, 터널 경유)로 같은 파일을 20초 받았을 때 1.5MB만 받음(약 76.6KB/s = 0.6Mbps) — 전체 받으면 약 18분 걸릴 속도. macOS networkQuality로 잰 집 회선 자체는 업로드 475Mbps·다운로드 461Mbps로 빠름 — 회선 문제가 아님.
- cloudflared 로컬 metrics(127.0.0.1:20241/metrics)에 quic_client_* 지표가 있어 터널이 QUIC(UDP 기반)을 쓰고 있음을 확인. reordering·timeout으로 패킷을 잃는 기록이 있어, 일부 ISP가 QUIC/UDP를 억제하는 흔한 사례와 들어맞는다. cloudflared 설정(~/.cloudflared/config.yaml)에 `protocol: http2`를 넣어 QUIC 대신 HTTP/2(TCP)를 쓰게 하면 나아질 가능성이 높다(흔히 알려진 해결책) — 운영 설정 변경이라 사람 승인 뒤 시험해 봐야 한다.

## source
DV-259
