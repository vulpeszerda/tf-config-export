# ST-254 원천 — 토스증권 Open API 토큰·주문 멱등 키·실측 도구

## ST-254 (from /DV, source moonlet.DV-1787, 2026-11-25, trace LEADER-1081)
- 토스증권 Open API는 키(client)당 유효 토큰이 1개다. 새로 발급하면 앞 토큰은 즉시 401 token-revoked가 된다(2026-11-25 실측, 스펙 v1.2.28과 같음).
- 토스 clientOrderId(멱등 키)는 10분만 유효하고 그 뒤 같은 값은 새 주문이 된다. 주문 목록·상세 스펙 칸에는 clientOrderId가 없다(스펙 v1.2.28).
- 토스 API 조회 실측은 python3 bin/dvops.py toss who|route|probe(DV). probe는 토큰을 새로 받아 쓰던 토큰을 끊는다.

보낸 이유: 주식 메뉴 구현·운영에서 토큰이 서로 끊기는 원인을 다시 조사하지 않게.
DV-1787 본문은 ST 권한으로 볼 수 없어, 위는 record 티켓에 적힌 그대로다.
