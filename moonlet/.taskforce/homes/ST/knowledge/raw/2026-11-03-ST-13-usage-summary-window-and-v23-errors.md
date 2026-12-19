# 원본 — ST-13 (DV → ST, record)

Moonlet 주간 이용 요약의 조회 창 특성과, Android v23에서 났던 tf 화면 오류의 원인·범위를 DV-233에서 조사해 기록했다.

## facts
- Moonlet 주간 이용 요약(`~/srv/moonlet/data/usage/latest.md`)은 7일 이동 창이라 같은 오류가 다음 요약들에도 다시 "새 오류"로 보인다. 어느 날 생긴 것인지는 `daily/<날짜>.md`(전날 대비)로 가린다.
- Android v23 tf 화면 client_error(http 2·network 2)는 모두 2026-10-30 하루에 났고 DV-211에서 조사했다(서버 로그에 5xx 없음). 10-31·11-01에는 client_error 0건.

## source
DV-233

## tags
사용 요약, tf-screen, client-error
