"""DV-13950 확인용: 구글 뉴스 RSS 건수(한글·영문 검색)와 SEC 종목 목록의 이름을 본다. 비밀 값 없음."""
import json
import re
import sys
import urllib.request
from urllib.parse import quote

UA = {"User-Agent": "MoonletStock/1.0 (family stock reader)", "Accept": "*/*", "Accept-Encoding": "identity"}


def get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=20) as r:
        return r.read()


def news(q, lang):
    hl = "hl=ko&gl=KR&ceid=KR:ko" if lang == "ko" else "hl=en-US&gl=US&ceid=US:en"
    body = get(f"https://news.google.com/rss/search?q={quote(q)}&{hl}").decode("utf-8", "replace")
    titles = re.findall(r"<item><title>(.*?)</title>", body)
    print(f"news [{lang}] {q!r}: {len(titles)}")
    for t in titles[:3]:
        print("   ", t[:100])


for q, lang in (('"앤트로픽" when:7d', "ko"),) if "sec" not in sys.argv else ():
    try:
        news(q, lang)
    except Exception as e:
        print("news fail", q, type(e).__name__)

try:
    rows = json.loads(get("https://www.sec.gov/files/company_tickers.json")).values()
    print("sec rows", len(rows))
    for r in rows:
        if r["ticker"] in ("ANT", "AAPL", "NVDA", "QQQM", "BRK-B") or "anthropic" in r["title"].lower():
            print("  ", r)
except Exception as e:
    print("sec fail", type(e).__name__, e)
