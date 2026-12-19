# ST-139 (출처 DV-753) — android-shot.sh --no-build 전제와 WORD JOINER 때문에 못 누르는 그리핀 목록 줄

- `scripts/android-shot.sh --no-build`는 APK가 시험 서버 주소로 빌드돼 있어야 한다. `dvops build gradle`에 `-Pmoonlet.apiBaseUrl.android=http://10.0.2.2:8791 -Pmoonlet.lanApiBaseUrl= -Pmoonlet.tailnetApiBaseUrl=`을 안 주면 개발용 이메일 로그인이 없어 4/5 단계에서 멈춘다.
- `android-shot.sh`의 `@<글자>` 누르기는 uiautomator 글과 정확히 맞춰 찾는데, 그리핀 목록 줄(ListRow) 한글 제목은 `keepWords`가 WORD JOINER(U+2060)를 넣어 맞지 않는다 — 세션은 이름 대신 링크(`admin.cc/session?s=N`)로 연다.
