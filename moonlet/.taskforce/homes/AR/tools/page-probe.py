"""기사 페이지 하나씩 받아 본다(AR-52): 줄마다 '이름<TAB>URL' → 상태·og:image·본문 글자 수. feed-probe.py의 page()를 쓴다.

쓰기: python3 tools/page-probe.py <목록 파일>
"""

import importlib.util
import sys
from pathlib import Path

spec = importlib.util.spec_from_file_location("feed_probe", Path(__file__).with_name("feed-probe.py"))
fp = importlib.util.module_from_spec(spec)
spec.loader.exec_module(fp)

for ln in open(sys.argv[1], encoding="utf-8").read().splitlines():
    if not ln.strip() or ln.startswith("#"):
        continue
    name, url = ln.split("\t", 1)
    print(name, fp.page(url.strip()))
