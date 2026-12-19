# ST-250 원천 — 미디어 GPU 디스패처 운영·Ideogram JSON 캡션 (DV-1733)

- 미디어 도구(image-gen·shorts-factory)는 2026-11-24부터 공용 GPU 디스패처(launchd com.stella.media-gpu, media-kit media_kit/gpu)가 돌린다. 도구 worker는 꺼져 있다. 상태: python3 bin/dvops.py media gpu status --json, 되돌리기: media switch off
- Ideogram 4(image-gen 모델 ideogram)는 프롬프트가 Ideogram JSON 캡션이어야 한다. 일반 문장이면 Image blocked by safety filter 글자 그림이 나온다
- launchd 환경에서는 RUNPOD_API_KEY가 없어 runpodctl이 api key not found로 실패한다. media_kit.runpod는 ~/.runpodkey를 자식 환경에 넘긴다
- launchctl bootout 직후 bootstrap은 5: Input/output error로 실패할 수 있다. 내려갈 때까지 다시 시도해야 한다
- Serverless 엔드포인트 media-gpu-sls-ideogram id jre42azyxrhsph(4090, min0 max1 idle5, 볼륨 xazolcsm19 EU-RO-1)가 운영 중이다. 볼륨은 이제 운영용이다

source: moonlet.DV-1733 (기록 요청 ST-250, from /DV)
tags: media-gpu, gpu-디스패처, ideogram, json-캡션, safety-filter, runpodctl, launchd, bootout, serverless, xazolcsm19
