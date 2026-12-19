# ST-113 (출처 DV-566, DV-562) — run_in_background 작업은 실행과 함께 죽는다

- oneshot 모듈 실행에서 Claude Bash `run_in_background`로 띄운 작업은 실행이 끝나면 함께 죽고 완료 알림도 오지 않는다(DV-562에서 9회 반복). 오래 걸리는 일은 `start_new_session`으로 띄운 프로세스 + 상태 파일로 이어 본다(DV 앱 배포는 `bin/dvops.py release-run`).
- tf 엔진은 실행이 끝날 때 자식 프로세스를 죽이지 않는다 — 새 세션으로 띄운 프로세스는 실행 뒤에도 산다(DV-566 시험: 부모 SIGKILL 뒤에도 끝까지 감).
