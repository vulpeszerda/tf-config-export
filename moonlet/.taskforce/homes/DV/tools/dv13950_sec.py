"""DV-13950 확인용: 서버와 같은 httpx·User-Agent로 SEC 회사 목록을 받아 몇 이름을 본다. 비밀 값 없음."""
import httpx

r = httpx.get("https://www.sec.gov/files/company_tickers.json", headers={"User-Agent": "MoonletStock/1.0 (family stock reader)"},
              timeout=20, follow_redirects=True, trust_env=False)
print("status", r.status_code)
if r.is_success:
    rows = r.json().values()
    print("rows", len(rows))
    for x in rows:
        if x["ticker"] in ("ANT", "AAPL", "NVDA", "QQQM", "BRK-B", "TSLA", "GOOGL") or "anthropic" in x["title"].lower():
            print("  ", x)
