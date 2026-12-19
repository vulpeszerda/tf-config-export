---
name: correction
description: "앞선 지시를 잘못 읽었다는 directive(정정 지시)가 왔을 때"
---

# 스킬: correction — 앞선 지시를 잘못 읽었다는 directive(정정 지시)가 왔을 때

원 티켓 ID나 refs가 붙어 온다(LEADER-271).

1. 원 지시의 trace로 `tf observe`에서 이어진 티켓을 모두 찾는다.
2. 정정과 어긋나는 열린 티켓은 cancel한다(doing이면 note로 멈추라고 먼저 알린다). 살릴 것은 고친다(`tf ticket edit` — doing이면 `tf ticket pause` 뒤 고치고 `tf ticket resume`).
3. 원 지시는 정정대로 다시 계획한다.
4. 결과에 "멈춘 것·고친 것·새로 할 것"을 표로 적는다.
5. 사람 피드백이므로 /LN에 바로 보낸다(type=feedback).
6. 집주인 뜻이 드러났으면 `notes/owner-decisions.md`를 고친다(잠금 안에서).
