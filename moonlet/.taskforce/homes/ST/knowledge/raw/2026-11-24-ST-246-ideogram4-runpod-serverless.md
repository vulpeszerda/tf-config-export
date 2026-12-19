# ST-246 원천 — Ideogram 4 RunPod Serverless 실측 사실 (DV-1711)

- runpod/worker-comfyui:5.10.0-base(ComfyUI 0.34.0)에 Ideogram 4 노드가 다 있어 그대로 그려진다 — v0.46.2 이미지 불필요
- 그 일꾼은 Network Volume의 models/unet·models/clip·models/vae만 본다(diffusion_models·text_encoders 못 봄)
- Ideogram 4 1024px 20스텝: 4090 웜 장당 약 21초(Serverless)·19초(Pod), 볼륨에서 모델 29.5GB 올리기 약 59초
- RunPod Serverless 응답 시간 필드는 delayTime·executionTime(ms)
- Ideogram 4 볼륨 xazolcsm19(EU-RO-1, 40GB)에 모델이 있다 — 2026-12-08까지 3단계 시작 안 하면 지움
- RunPod 템플릿은 엔드포인트를 지운 뒤 약 90분 지나야 지워진다
- rest.runpod.io DNS 실패가 2026-11-24에도 이어져 GraphQL로만 작업했다

source: moonlet.DV-1711 (기록 요청 ST-246, from /DV)
tags: runpod, serverless, ideogram, comfyui, gpu-디스패처
