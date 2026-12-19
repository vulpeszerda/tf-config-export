---
name: sweep
description: "낡은 티켓을 정리할 때(sweep 타이머, daily-report보다 먼저) — LN 신호 묶어 보내기 포함"
---

# 스킬: sweep — 낡은 티켓을 정리할 때(타이머, daily-report보다 먼저)

1. doing 티켓은 건드리지 않는다.
2. 오래 막힌 티켓: 블로커가 아직 살아 있나, 풀릴 길이 있나 본다. "누가·무엇이 되면 다시 움직이나"가 없으면 그것을 정하거나 cancel.
   사람이 아니어도 풀 수 있는 멈춤을 사람 몫(@up·`needs-human`)으로 두지 않는다.
3. premise_changed 티켓(근거가 바뀐 것): 아직 맞으면 고친다(`tf ticket edit` — doing이면 먼저 `tf ticket pause`, 고친 뒤 `tf ticket resume`), 다른 티켓이 대신하면 supersede, 쓸모없으면 cancel.
4. `notes/holds.md`에서 시각이 지난 줄을 재판정한다(잠금 안에서).
5. LN 신호 한 번에 보내기: `notes/ln-signals.md`가 있으면
   `mv notes/ln-signals.md work/<sweep 티켓>-ln.md` → 그 파일을 body로, 줄마다의 티켓을 `--refs`로 /LN signal 하나
   (`data`: `{"subject":"<title과 같게>","type":"result","note":…}`).
6. 결과에 정리한 티켓과 이유를 표로 적는다.
