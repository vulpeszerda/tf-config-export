"""뉴스 출처 실측(AR-52): 피드 URL 목록 파일(줄마다 '이름<TAB>URL')을 받아 각 피드와 첫 기사 페이지를 받아 본다.

쓰기: python3 -I tools/feed-probe.py <목록 파일> <결과 JSON 파일>
받은 내용은 메모리에서만 본다(파일로 남기지 않는다). 표준 라이브러리만.
"""

import json
import re
import sys
import time
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from email.utils import parsedate_to_datetime

UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0 Safari/537.36"
TIMEOUT = 20


def get(url: str) -> tuple[int, str, bytes, str]:
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "*/*", "Accept-Language": "ko,en;q=0.8"})
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
            return r.status, r.headers.get("Content-Type", ""), r.read(3_000_000), r.geturl()
    except urllib.error.HTTPError as e:
        return e.code, e.headers.get("Content-Type", "") if e.headers else "", b"", url
    except Exception as e:  # noqa: BLE001
        return 0, type(e).__name__ + ": " + str(e)[:120], b"", url


def local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def parse_feed(data: bytes) -> dict:
    try:
        root = ET.fromstring(data)
    except ET.ParseError as e:
        return {"format": "파싱 실패", "error": str(e)[:80]}
    kind = local(root.tag)
    items = [el for el in root.iter() if local(el.tag) in ("item", "entry")]
    out = {"format": {"rss": "RSS", "feed": "Atom", "RDF": "RSS1"}.get(kind, kind), "items": len(items)}
    newest = None
    img = 0
    content_len = []
    first_link = None
    for it in items:
        link = None
        text_len = 0
        for c in it:
            n = local(c.tag)
            if n == "link":
                link = link or (c.get("href") or (c.text or "").strip())
            if n in ("pubDate", "updated", "published", "date") and c.text:
                try:
                    t = parsedate_to_datetime(c.text.strip()).timestamp()
                except Exception:  # noqa: BLE001
                    try:
                        from datetime import datetime
                        t = datetime.fromisoformat(c.text.strip().replace("Z", "+00:00")).timestamp()
                    except Exception:  # noqa: BLE001
                        t = None
                if t and (newest is None or t > newest):
                    newest = t
            if n in ("content", "thumbnail", "enclosure") and (c.get("url") or c.get("type", "").startswith("image")):
                img += 1
            if n in ("encoded", "content", "description", "summary") and c.text:
                text_len = max(text_len, len(re.sub(r"<[^>]+>", "", c.text)))
        content_len.append(text_len)
        first_link = first_link or link
    if newest:
        out["newest_hours"] = round((time.time() - newest) / 3600, 1)
    out["items_with_image"] = img
    out["feed_text_median"] = sorted(content_len)[len(content_len) // 2] if content_len else 0
    out["first_link"] = first_link
    return out


def page(url: str) -> dict:
    st, ct, data, final = get(url)
    out = {"status": st, "final_host": re.sub(r"^https?://([^/]+).*", r"\1", final)}
    if st != 200 or not data:
        out["note"] = ct if st == 0 else ""
        return out
    html = data.decode("utf-8", "replace")
    out["og_image"] = bool(re.search(r'<meta[^>]+property=["\']og:image["\'][^>]*content=["\'][^"\']+', html, re.I)
                           or re.search(r'<meta[^>]+content=["\'][^"\']+["\'][^>]*property=["\']og:image', html, re.I))
    paras = re.findall(r"<p[^>]*>(.*?)</p>", html, re.S | re.I)
    text = " ".join(re.sub(r"<[^>]+>", "", p).strip() for p in paras)
    out["body_chars"] = len(re.sub(r"\s+", " ", text))
    out["paywall_hint"] = bool(re.search(r"paywall|subscribe to (continue|read)|isAccessibleForFree\"?\s*:\s*\"?false", html, re.I))
    return out


def probe(line: str) -> dict:
    name, url = line.split("\t", 1)
    st, ct, data, _ = get(url.strip())
    row = {"name": name, "url": url.strip(), "status": st}
    if st != 200:
        row["note"] = ct if st == 0 else ""
        return row
    row.update(parse_feed(data))
    if row.get("first_link"):
        row["article"] = page(row["first_link"])
    return row


def main() -> None:
    lines = [ln for ln in open(sys.argv[1], encoding="utf-8").read().splitlines() if ln.strip() and not ln.startswith("#")]
    with ThreadPoolExecutor(8) as ex:
        rows = list(ex.map(probe, lines))
    with open(sys.argv[2], "w", encoding="utf-8") as f:
        json.dump(rows, f, ensure_ascii=False, indent=1)
    for r in rows:
        a = r.get("article") or {}
        print(f"{r['name']}\t{r['status']}\t{r.get('format','')}\t{r.get('items','')}\tnew={r.get('newest_hours','')}h"
              f"\timg={r.get('items_with_image','')}\tftext={r.get('feed_text_median','')}"
              f"\tart={a.get('status','')}\tog={a.get('og_image','')}\tbody={a.get('body_chars','')}\tpw={a.get('paywall_hint','')}\t{r.get('note','') or a.get('note','')}")


if __name__ == "__main__":
    main()
