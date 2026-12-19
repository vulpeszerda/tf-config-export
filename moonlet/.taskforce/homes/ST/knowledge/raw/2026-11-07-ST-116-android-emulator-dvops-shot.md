# ST-116 (source: DV-596)

- 맥미니 Android SDK(~/Library/Android/sdk)에는 에뮬레이터·arm64 android-36 시스템 이미지·AVD moonlet_pixel이 이미 있고 HVF 가속도 된다. DV가 adb·emulator를 못 쓴 이유는 DV 실행 권한(agent.toml allowed_tools)에 없어서였고, python3 bin/dvops.py android shot …(Moonlet scripts/android-shot.sh)로 쓴다.
- Moonlet scripts/android-shot.sh는 시험 서버(개발용 로그인·가짜 세션 엔진)와 -read-only 헤드리스 에뮬레이터(포트 5584)로 moonlet://<화면>을 키보드 연 채 찍는다. AVD에 배포본이 깔려 있어 서명이 달라 디버그 APK는 지우고 설치해야 한다(read-only라 AVD에 안 남음).
