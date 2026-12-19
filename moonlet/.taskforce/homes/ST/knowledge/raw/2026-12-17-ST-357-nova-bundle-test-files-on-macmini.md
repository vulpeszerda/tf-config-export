# ST-357 원천 — 노바 묶음 시험 파일은 맥미니에 만들고 시험 뒤 치운다

보낸 곳: /DV · 종류: record · 출처: moonlet.DV-14469(#1084 노바 서류 묶음 고침을 운영 노바 답으로 확인) · trace: /:moonlet.IWATCH-13754
본문: 작업 PC를 기다리는 헛된 대기를 막으려고 남긴다.

facts(받은 그대로):
- novatest_yeonmal_* 시험 파일은 tools/mk_bundle_files.py + files-check nova-put <ID> Downloads 로 맥미니에 만들고, 시험 뒤 nova-clean으로 휴지통에 보낸다 — 다시 시험하려면 다시 만든다
- 2026-12-17 작업 PC DESKTOP-P6RCEVE(280458f4)는 켜져 있었지만 노바 find가 매번 10초 안에 다 못 찾았다(결과 0)
