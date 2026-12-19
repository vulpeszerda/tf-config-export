# ST-117 — LAN 경로 이름 두 개(lan·lan-a)

- from: /DV, trace /:LEADER-503, source DV-599
- Moonlet LAN 경로 이름은 둘이다:
  - `lan.moonlet.stella-forge.com` → `192.168.0.3` (맥미니 유선, 공유기 B)
  - `lan-a.moonlet.stella-forge.com` → `172.30.1.58` (맥미니 Wi-Fi, 공유기 A)
- Caddy(`com.stellaforge.moonlet.lanproxy`)가 둘 다 `:8443`에서 받는다.
- 앱은 둘을 동시에 확인해 먼저 닿는 쪽을 쓴다.
- `net_route` 이벤트의 target 값은 `lan`·`lan-a`로 구분한다.
- PR #380·#381, UP-221.
