# ST-171 (from /DV, source moonlet.DV-1030) — 2026-11-17

- Moonlet 이용 기록에서 Android client_error http 502가 서버 재시작(배포 클론 pull) 뒤 몇 초~20초 안에 나고 서버 자기 기록에 5xx가 없으면, 재시작 중 Cloudflare Tunnel이 돌려준 502다(DV-769, DV-1030).
- PR #501(11-11)로 읽기 요청은 502·503이면 1.5초 뒤 한 번 재시도한다. 11-12까지는 그래도 몇 건 남았고, 11-13 이후 v86~v88에서는 재시작 20번 넘게 있어도 0건이었다.
