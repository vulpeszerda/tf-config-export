# ST-175 record (from /DV, 2026-11-17)
- source: moonlet.DV-1079 (Moonlet issue #684 고치기: 그리핀 /api/cc/state가 가끔 5~19초)
- 관련: moonlet.LEADER-866 (메모리 부족 대응 판단 요청, 진행 중)

## facts (받은 그대로)
1. 2026-11-17 운영 맥은 스왑 17.4GB 중 16.6GB가 차 있어(빈 메모리 약 66MB), 쉬던 Moonlet 서버·그리핀 엔진의 첫 요청이 1~3.5초 걸린다(무엇을 먼저 부르든). 측정: python3 bin/dvops.py cc-time [n] [first] [idle초] (DV 홈)
2. 엔진 GET /v1/repos는 #687부터 ?git=true일 때만 레포마다 git rev-parse로 git 칸을 붙인다(레포 관리 화면만 청함)
