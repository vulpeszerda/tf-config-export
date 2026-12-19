# ST-293 record — 출처 moonlet.DV-2236 (보낸 곳 /DV, 2026-11-26)

제목: GPU LoRA 학습 실측값과 고아 Pod 원인 기록
본문: GPU 학습 실측값과 고아 Pod 원인은 다음 학습·Pod 문제 때 다시 쓴다

facts(들어온 그대로):
- RunPod Secure 4090에서 kohya sd-scripts 새 설치는 174초(2026-11-26 실측, 설계 추정 5분)
- SDXL LoRA 학습(1024, batch 2)은 4090에서 스텝당 약 1.15초 — 24장x10회x10에폭(1200스텝)은 약 23분 추정(문서 값 17분)
- Pod 안 학습을 setsid로 띄우면 묶음 TERM(kill -TERM -pid)으로 accelerate 자식까지 10초 안에 모두 꺼진다(실측)
- 두 pod.sh는 SSH 정보를 10분 못 받으면 Pod를 지우지 않고 끝나 고아가 생겼다 — 2026-11-26 고침(shorts-factory 6a7be97, image-gen 5cab335). 바로 지우기: dvops.py media orphan-delete POD_ID
- Community 4090 호스트가 CUDA unknown error로 셋업에 실패한 일이 2026-11-26에 있었다(shorts pod.sh는 다른 호스트로 다시 시도하지 않음)
