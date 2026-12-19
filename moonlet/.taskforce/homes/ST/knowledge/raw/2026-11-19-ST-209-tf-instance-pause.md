# ST-209 record — tf 인스턴스 멈춤의 엔진 동작 (출처 moonlet.DV-1253)

배경: Moonlet 앱에 tf 노드 멈춤·다시 켜기 버튼을 만들며(DV-1253, 흐름 LEADER-918) 엔진 코드와 실제 biz-tf로 확인한 사실.

- tf 인스턴스 멈춤(taskforce instance pause, taskforce-engine#448)은 엔진 프로세스를 끄지 않는다 — 새 실행·타이머·자동 업그레이드만 쉬고 하트비트는 계속 쓴다. 다시 켜기(instance resume)는 그 노드의 taskforce CLI로 바로 되므로 moonlet 노드 자신도 Moonlet 서버가 다시 켤 수 있다.
- 멈춘 노드는 ~/.config/taskforce/nodes.toml state = paused이고 엔진 nodes --all --tree에 (일시 멈춤)으로 나온다(꺼짐은 (멈춤)) — 엔진 감시는 응답 없음으로 보지 않는다(biz-tf 100초 멈춤으로 확인).
- 멈춘 시각·이유는 taskforce ticket summary의 paused {by, reason, at(ISO +0900)}. 다시 켠 뒤 업그레이드 중(instance:resuming)은 노드 목록·summary에 없고 watch 사건 instance.resumed → instance.resume_upgraded로만 보인다.
- Moonlet 서버 tf.Node: alive = running만, paused·up·resuming 속성(PR #741). 운영에서 노드 멈춤·다시 켜기 시험은 python3 bin/dvops.py tf-pause-try <트리> <노드> <이유> [초](끝에 늘 다시 켬).

tags: tf 엔진 동작, instance-pause, 노드-멈춤, nodes.toml, dvops
