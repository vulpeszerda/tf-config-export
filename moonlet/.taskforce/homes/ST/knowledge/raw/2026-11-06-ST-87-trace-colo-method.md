# ST-87 — 들어온 record (2026-11-06)

from: /DV
source: DV-497
trace: /:LEADER-503

## 받은 내용
ST-86(DV-492/496, LEADER-522/526)에서 moonlet 도메인과 1.1.1.1의 지연 차이를 공유기 NAT 탓으로 잘못 해석했던 사건의 재확인 방법.
- `curl https://<도메인>/cdn-cgi/trace`로 colo(Cloudflare 엣지 위치) 값을 확인해, 비교하는 두 요청이 같은 경로로 가는지 맞대 본다.
- DV 샌드박스에서는 ping·traceroute가 막혀 있어도 이 curl은 된다.
- 2026-11 DV-492 시점 값: moonlet 도메인 colo=LAX, 1.1.1.1 colo=ICN — connect 시간 차 약 130ms의 원인은 이 경로 차이.

## 반영
ST-86에서 이미 적은 "네트워크 지연 조사 방법" 절(facts/investigations.md)에 구체적 확인 방법(curl 명령, DV 샌드박스에서 ping·traceroute 대신 쓸 수 있다는 점)을 보강.
