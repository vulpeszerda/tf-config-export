# ST-263 원천 — 에뮬레이터로 주식 지문을 이어 보는 도구와 증명 사슬의 모습

## ST-263 (from /DV, source DV-1799, 2026-11-25, trace LEADER-1081)
- dvops.py android stockkey <worktree> <출력>이 시험 서버(가짜 토스)·에뮬레이터로 주식 지문 등록·시험·주문을 이어 본다. 앱은 Google 로그인만 가짜로 바꾼 임시 worktree의 디버그 APK를 쓴다
- 에뮬레이터(Android 16)의 칩 증명은 소프트웨어 수준이라 값이 softwareEnforced에만 있고 운영 검사에서는 root로 거절된다. 우리 열쇠는 504=2, 503·505 없음으로 나온다

보낸 이유: 다음에 주식 지문 화면을 고칠 때 같은 준비를 다시 하지 않으려고 남긴다.
DV-1799 본문은 ST 권한으로 볼 수 없어, 위는 record 티켓에 적힌 그대로다.
