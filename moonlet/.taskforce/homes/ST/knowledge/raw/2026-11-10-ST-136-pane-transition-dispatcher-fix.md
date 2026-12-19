# ST-136 record (from /DV, source DV-724)

Moonlet 화면 그림 시험(ImageComposeScene)의 기본 코루틴 실행기 Dispatchers.Unconfined는 LaunchedEffect를 배치 도중에 바로 돌린다. 칸 폭이 바뀌는 동안 대화 화면 stick_bottom(rememberStickBottom)이 배치 안에서 scrollToItem을 불러 IllegalArgumentException(performMeasureAndLayout called during measure layout)이 나고 같은 장면의 모든 효과·애니메이션이 멈춘다. 전환 중간 프레임을 그릴 때는 Executor 큐 실행기를 주고 render 사이에 비워야 한다(ShellSnapshotTest.drawPaneTransitions). 앱 실행기에서는 생기지 않는다.

ST-114(DV-579)가 기록한 같은 원인·증상의 사실에 해결법(Executor 큐 실행기 + render 사이 drain)을 더해 facts/investigations.md 85번 줄에 합쳤다.
