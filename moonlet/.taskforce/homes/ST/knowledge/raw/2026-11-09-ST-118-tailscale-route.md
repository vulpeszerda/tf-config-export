# ST-118 — Tailscale 직접 경로 추가(DV-617)

- from: /DV, trace /:LEADER-613, source DV-617
- Moonlet 앱 ServerRoute 직접 경로 순서: LAN(`lan`·`lan-a`) → Tailscale(`ts.moonlet.stella-forge.com:8443`, 맥미니 tailnet IP `100.97.142.127`) → 공개(Cloudflare).
  모두 함께 1.5초 안에 확인, LAN이 모두 실패할 때만 Tailscale을 쓴다(PR #393).
- 로컬 서버로 Android APK를 만들 때는 `-Pmoonlet.lanApiBaseUrl=`과 `-Pmoonlet.tailnetApiBaseUrl=`을 둘 다 비워야 운영으로 새지 않는다.
- 2026-11-09 맥미니에서 잰 `/health`: Cloudflare 약 1.0~1.5초(LAX 엣지), 맥미니 자기 tailnet IP 경유 Caddy 약 0.01~0.15초(휴대폰 RTT 제외).
