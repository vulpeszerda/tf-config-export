# ST-114 record (from /DV, source DV-579)

Moonlet 클라이언트 JVM 시험(ImageComposeScene, 기본 Dispatchers.Unconfined)에서 stick_bottom 대화 화면의 입력창 위치가 여러 프레임에 걸쳐 바뀌면, rememberStickBottom의 scrollToItem이 배치 도중 불려 performMeasureAndLayout called during measure layout 예외가 조용히 삼켜지고 그 뒤 애니메이션이 멈춘다. 대화 화면에서 입력창 아래 여백을 애니메이션하는 변경은 이 점을 고려해야 한다(DV-579에서는 대화 화면만 바로 숨김으로 둠).
