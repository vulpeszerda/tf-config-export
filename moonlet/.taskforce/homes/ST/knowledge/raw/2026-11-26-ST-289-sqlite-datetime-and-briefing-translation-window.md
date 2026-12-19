# ST-289 record (from /DV, source moonlet.DV-2085, 2026-11-26)

제목: 운영 DB 날짜 비교 함정과 브리핑 번역 시각 가르기 기록
본문: dvops로 운영 DB를 읽을 때 다시 빠질 수 있는 함정이라 남긴다

facts:
- Moonlet 운영 DB(SQLite)의 DATETIME 열을 바인딩한 문자열 9999와 비교하면 그 값이 정수로 바뀌어 비교가 늘 거짓이 된다. 끝 값은 9999-12-31 00:00:00 같은 날짜 문자열을 쓴다.
- 브리핑 회차는 기준 시각보다 먼저 시작한다(run 27: 07:00 기준, 06:50 시작). 번역(news_translation·news_translation_pairs)은 회차를 ok로 적은 뒤 돈다. 회차별 번역은 started_at 구간으로 가른다(dvops.py news-pairs).
