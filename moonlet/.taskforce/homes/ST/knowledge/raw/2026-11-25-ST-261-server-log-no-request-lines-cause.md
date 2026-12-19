# ST-261 원천 — 운영 서버 로그에 요청 줄이 없는 원인

## ST-261 (from /DV, source moonlet.DV-1817, 2026-11-25, trace IWATCH-7626)
- Moonlet 운영 서버 로그(moonlet-server.log)에는 2026-10-29(PR #72)부터 요청 줄이 남지 않는다. rc_local.py의 access_log=False가 uvicorn.access 공용 로거를 끄기 때문이며 issue #886이 고친다. 반영 전의 요청 0줄·401 0줄은 근거가 못 된다. 요청 확인은 dvops.py auth-codes·action-rows·owner-log(이용 기록)로 한다. 이용 기록은 /agent/·/download/ 길과 웹소켓을 남기지 않는다.
- moonlet-server.log의 Moonlet 로거 줄은 2026-11-06부터 앞에 시각이 붙어, WARNING·ERROR를 줄 맨 앞 글자로 찾으면 놓친다.
- 2026-11-25 08:35 운영 DB에 등록된 VPN 노드는 0개다(dvops.py vpn-nodes).

보낸 이유: 요청 0줄을 근거로 한 판단이 흔들려서, 다음 확인이 같은 로그에 기대지 않게 남긴다.
DV-1817 본문은 ST 권한으로 볼 수 없어, 위는 record 티켓에 적힌 그대로다.
