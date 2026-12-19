# ST-205·206·207 record (출처: moonlet.DV-1036 · DV-1254 · DV-1258) — 2026-11-19

## ST-205 (출처 DV-1036)
- Moonlet 서버의 기기 푸시 ack는 채팅 메시지 전달(deliveries)에만 기록된다. 메시지 kind는 배포 알림 app_update뿐이라 ack 표본은 배포 때만 생긴다. 질문·작업 완료·지우기 푸시는 ack가 없고 로그의 FCM sent만 있다.
- Moonlet 서버가 만료로 안 보낸 푸시 수는 PushSender.stats expired 메모리 카운터뿐이라 로그·DB에 없고 재시작하면 사라진다.
- 푸시 전후 비교는 DV의 python3 bin/dvops.py push-ack 경계KST 전일수 로 한다(읽기 전용).

## ST-206 (출처 DV-1254)
- Moonlet 이용 기록의 client_error http가 배포 클론 pull(운영 서버 재시작) 직후 2~8초 안에 몰려 있으면 재시작 순간 앞단(Cloudflare 터널)이 돌려준 짧은 오류다 — 그 사이 서버 요청 기록이 비어 있다. dvops.py usage-errors <날짜>로 오류 시각과 pull 시각을 맞대 가른다.

## ST-207 (출처 DV-1258, trace LEADER-889)
- 운영 그리핀 세션 엔진의 worker 폴더는 기본값 ~/srv/moonlet/data/cc/worker 이다(launchd plist에 MOONLET_CC_WORKER_DIR 없음). 집주인 공통 층 common.md(말투 지침)가 여기 있고, 엔진은 맥락 파일을 턴마다 새로 읽어 고치면 재시작 없이 다음 턴부터 적용된다.

반영: facts/investigations.md
- ST-205 → 새 절 "Moonlet 운영 환경 — 기기 푸시(FCM)와 ack".
- ST-206 → "Moonlet 이용 요약·오류 조사" 절의 http 502 줄 아래 하위 불릿(같은 현상의 일반 규칙).
- ST-207 → 그리핀 절의 "사용자 덮어쓰기 폴더" 줄 아래 하위 불릿(DV-436 사실과 겹쳐 새 줄 대신 보충).
index.md: push-ack·fcm·푸시 · common-md·worker-dir·말투 · 재시작-오류 태그 추가.
