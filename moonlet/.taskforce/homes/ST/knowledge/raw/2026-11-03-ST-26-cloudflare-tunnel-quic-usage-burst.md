# 원천: ST-26 (from /DV, record)

## facts
- cloudflared 프로세스·config.yaml은 2026-10-15 20:53 이후 안 바뀌었다(재시작 없음)
- 그 시각이 Android 기본 API 주소를 Cloudflare 공개 주소로 바꾼 커밋(0a2fa23)과 같다 — 다운로드가 이 터널(QUIC) 경로를 타기 시작한 시점
- 실사용은 2026-10-27부터, 2026-11-02~11-03 17시간 새 Android 6개 버전이 몰려 느린 경로를 자주 타게 됐다
- 같은 공개 다운로드 경로를 다시 재면 잴 때마다 0.6~2.1Mbps로 들쑥날쑥하다

## source
DV-260
