# ST-191·192 — Sentry DSN 위치(앱)·청구 주기·pytest 누출, tf install의 data.module 형식 (2026-11-18)

## ST-191 (from /DV, source: moonlet.DV-1163)
- Moonlet 앱 릴리스 빌드의 Sentry DSN은 ~/srv/moonlet/client.local.properties의 moonlet.sentryDsn.android·moonlet.sentryDsn.desktop 줄(금고 SENTRY_DSN_ANDROID·SENTRY_DSN_DESKTOP)과 GitHub 저장소 시크릿 MOONLET_SENTRY_DSN_DESKTOP(Windows MSI)에서 들어간다. 넣는 명령은 DV dvops.py sentry-dsn-put
- DSN이 빌드에 들어갔는지는 값 없이 Android build/generated/.../production/release/BuildConfig.java의 SENTRY_DSN, Mac Moonlet.app/Contents/app/Moonlet.cfg의 -Dmoonlet.sentryDsn= 로 본다

## ST-192 (from /DV, source: moonlet.DV-1165)
- tf install(새 모듈)은 승인 decision의 data.module이 모듈 이름과 글자 그대로 같아야 한다 — '/SentryWatcher'처럼 앞에 /가 붙으면 거절된다('SentryWatcher'로 써야 함, DV-1165)
- Sentry 조직 stellaforge의 청구 주기는 매달 18일 시작(customers API billingPeriodStart 2026-11-18, 2026-11 현재 체험 플랜)
- Moonlet 서버 pytest가 시험 예외를 Sentry moonlet-server에 environment=production으로 보낸다(Moonlet issue #717) — 고치기 전까지 production 서버 이벤트에 가짜가 섞인다

합친 곳: facts/investigations.md "Moonlet 운영 환경 — Sentry(오류 모음 서비스)" 절(새로 나눔), "tf 엔진 동작 — 새 모듈 설치(tf install)" 절(새로).
