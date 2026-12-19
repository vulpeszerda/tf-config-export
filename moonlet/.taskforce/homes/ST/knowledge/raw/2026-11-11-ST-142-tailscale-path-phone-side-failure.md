# ST-142 (출처 DV-779) — 휴대폰 Tailscale 경로, v68 이전부터 계속 실패(PR #431 원인 아님)

- Moonlet 휴대폰(기기 91995e3c)의 Tailscale(ts) 경로는 11-10 09:44:53 KST 마지막 성공 뒤로 v68(PR #431 전)부터 계속 실패했다 — PR #431 코드 원인 아님. 맥미니 tailscaled는 11-09 19:33부터 재시작 없이 떠 있고 tailnet IP로 /health 200. 휴대폰 쪽 Tailscale 꺼짐으로 추정(기기 미확인).
- net_route 집 밖 판정 때 LAN(lan·lan-a) 성공 확인은 집에 있던 것이라 ts 실패를 원인 근거로 세지 않는다 — 11-10 11:46~11-11 12:45 확인 148번 중 90번이 LAN 성공.
- 맥미니 tailscaled 시작 시각은 dvops.py path-mtime `/var/run/tailscaled.socket`으로 볼 수 있다(tailscale status는 DV 실행 권한에 막힘).
