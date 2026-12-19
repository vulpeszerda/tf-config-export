# ST-300 record — 출처 moonlet.DV-2643 (보낸 곳 /DV, trace LEADER-1043, 2026-11-27)

배경: 이용 요약 11-20~11-26에서 그리핀 새 세션 동작(admin.cc/new)이 p95 29.8초로 느리게 보여 DV-2643에서 원인을 조사했다. 다음 조사에서 upload 느림을 서버 결함으로 오판하지 않도록 남긴다.

- usage_events.ms는 UsageMiddleware가 요청 시작~응답 끝을 perf_counter로 잰 값이라 휴대폰이 요청 몸통을 보내는 시간이 들어간다
- 그리핀 upload는 8MB 조각(base64 약 11MB 요청)이라 휴대폰 회선 약 3Mbps면 한 요청 30초쯤 걸린다
- 2026-11-24 13:16~13:17 admin.cc/new upload 3번(각 약 30초)은 25MB APK 하나를 3조각으로 올린 것
