# ST-312 record — chat·chat/new 짧은 머묾 (출처: moonlet.DV-5705, 보낸 곳 /DV, trace LEADER-1221)

- chat = 노바 이전 대화 목록(서버 기록 admin.cc), chat/new = 노바 새 대화(서버 기록 admin.cc/new), 주식·브리핑·계산기 앱 바 [노바]가 연다
- 11-26~12-02 chat 5건·chat/new 5초 미만 6건 중 실제 이탈은 계산기→chat/new→계산기 1건뿐, 나머지는 새 대화→이전 대화 목록→지난 대화 경유 또는 뒤로 나오기
- 판정 도구: python3 bin/dvops.py stay-buckets <시작> <끝> chat/new
