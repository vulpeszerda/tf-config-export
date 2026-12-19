"""DV-1533: 브리핑 출처 후보 RSS가 실제로 받아지나 잰다(읽기 전용, 운영 파일 안 건드림).

  feed-probe <url...>   — 주소마다 HTTP 상태·받은 바이트·항목 수·최근 24시간 항목 수·가장 새 항목 시각(KST)·첫 제목 3개.
                          0 모두 항목 있음 · 1 하나라도 실패/빈 피드
"""

import sys
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime

UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36"
KST = timezone(timedelta(hours=9))


def _local(tag):
    return tag.rsplit("}", 1)[-1]


def _date(text):
    text = (text or "").strip()
    if not text:
        return None
    try:
        d = parsedate_to_datetime(text)
    except (TypeError, ValueError):
        d = None
    if d is None:
        for fmt in ("%Y-%m-%dT%H:%M:%S%z", "%Y-%m-%dT%H:%M:%S.%f%z", "%Y-%m-%d %H:%M:%S"):
            try:
                d = datetime.strptime(text.replace("Z", "+00:00"), fmt)
                break
            except ValueError:
                continue
    if d is not None and d.tzinfo is None:
        d = d.replace(tzinfo=KST)
    return d


def probe(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            status, body = r.status, r.read()
    except Exception as e:  # noqa: BLE001 — 조사용
        print(f"FAIL\t{url}\t{type(e).__name__}: {e}")
        return False
    try:
        root = ET.fromstring(body)
    except ET.ParseError as e:
        print(f"FAIL\t{url}\tHTTP {status}\t{len(body)}B\tXML 아님: {e}\t앞부분 {body[:80]!r}")
        return False
    items = [el for el in root.iter() if _local(el.tag) in ("item", "entry")]
    now = datetime.now(timezone.utc)
    dates, titles = [], []
    for it in items:
        d = None
        for ch in it:
            n = _local(ch.tag)
            if n in ("pubDate", "published", "updated", "date") and d is None:
                d = _date(ch.text)
            if n == "title" and len(titles) < 3:
                titles.append((ch.text or "").strip()[:60])
        if d:
            dates.append(d)
    newest = max(dates).astimezone(KST).strftime("%m-%d %H:%M") if dates else "-"
    day = sum(1 for d in dates if now - d <= timedelta(hours=24))
    ok = bool(items)
    print(f"{'OK' if ok else 'EMPTY'}\t{url}\tHTTP {status}\t{len(body)}B\t항목 {len(items)}\t24h {day}\t최신 {newest} KST")
    for t in titles:
        print(f"\t- {t}")
    return ok


def main(argv):
    urls = argv[1:]
    if not urls:
        print(__doc__)
        return 2
    return 0 if all([probe(u) for u in urls]) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
