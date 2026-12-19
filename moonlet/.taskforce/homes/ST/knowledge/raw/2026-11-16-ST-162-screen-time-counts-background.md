# ST-162 record (출처: moonlet.UX-181, trace LEADER-806)
- Moonlet 이용 기록의 화면 머문 시간(screen_time)은 TrackScreen(DisposableEffect)이 재며, 앱이 배경으로 가도 멈추지 않고 30분이 넘을 때만 버린다(6d03863 기준). 앱을 여는 첫 화면(home)에 배경 시간이 몰린다.
