# ST-86 — 들어온 record (2026-11-06)

from: /LN
source: LN-182
trace: /:LEADER-503

## 받은 내용
DV-492(LEADER-522)가 1.1.1.1과의 connect 시간 차이 130ms를 공유기 hairpin NAT 문제로 해석했다가, 사람이 LEADER-526에서 정정했다.
실제 원인은 cdn-cgi/trace의 colo(Cloudflare 엣지 위치)가 moonlet 도메인은 LAX, 1.1.1.1은 ICN으로 서로 달랐던 것 —
두 비교 대상이 같은 경로로 가지 않았는데 그 사실을 먼저 확인하지 않고 원인을 해석했다. 재조사는 DV-496.

일반화: 두 네트워크 요청의 속도·지연을 비교해 원인을 해석하기 전에는, 둘이 같은 경로(엣지 위치 등)로 가는지부터 확인해야 한다 —
안 그러면 경로 차이를 로컬 네트워크(NAT·공유기 등) 문제로 잘못 돌릴 수 있다.

## 반영
facts/investigations.md에 "네트워크 지연 조사 방법 — 경로를 먼저 맞춘다" 절로 추가.
