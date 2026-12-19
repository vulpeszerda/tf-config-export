# ST-291 record (from /UX, source moonlet.UX-335, 2026-11-26)

- 토스증권 Open API v1.2.28 시장 지표(market-indicators)는 KOSPI·KOSDAQ·한국 국채 2/3/5/10/20/30년 8종만 — 미국 지수 없음
- 토스 candles 봉 단위는 1m·1d 두 가지, 한 번에 최대 200개(최신순)
- 토스 stocks/{symbol}/investor-trading(투자자별 매매동향)은 국내 종목만, 거래량(주) 기준, 당일 개인 값은 장중 null
- Moonlet SDUI chart 노드 선 색은 chart_1~6·success·warning·danger만 — info(파랑)는 서버 figure.py·앱 Figures.kt 둘 다 없음(2026-11-26, 44a721a)
