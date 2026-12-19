# ST-115 (source: DV-593)

- Moonlet Android에서 WindowInsets.safeDrawing(=appSafeInsets)의 아래 값에는 키보드 높이가 들어 있다. 앱 뿌리(MoonletApp)가 이미 키보드만큼 본문을 줄이므로, 화면이 아래 여백을 셀 때 asPaddingValues()로 이 값을 그대로 쓰면 키보드 높이가 두 번 든다. 키보드를 뺀 safeBottom을 써야 한다(asPaddingValues는 이미 쓴 inset을 빼 주지 않음).
- Moonlet 키보드 화면 시험은 KeyboardInsetTest처럼 LocalExtraInsets 아래 값 = max(내비게이션 바, 키보드), LocalKeyboardInsets = 키보드로 Android 값을 흉내 낸다. 아래 값 0으로 흉내 내면 이중 적용을 못 잡는다.
