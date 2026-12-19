"""DV-2419: SEC companyconcept 응답에서 frame이 분기(CYyyyyQn)인 마지막 줄들을 찍는다. 인자: CIK10자리 개념이름"""
import json
import re
import sys
import urllib.request

url = f"https://data.sec.gov/api/xbrl/companyconcept/CIK{sys.argv[1]}/us-gaap/{sys.argv[2]}.json"
req = urllib.request.Request(url, headers={"User-Agent": "MoonletStock/1.0 (family stock reader)"})
with urllib.request.urlopen(req, timeout=20) as r:
    data = json.load(r)
rows = [x for x in data["units"].get("USD", []) if re.fullmatch(r"CY\d{4}Q[1-4]", x.get("frame", ""))]
for x in rows[-6:]:
    print({k: x.get(k) for k in ("start", "end", "val", "fy", "fp", "form", "filed", "frame")})
print("quarter rows", len(rows), "all", len(data["units"].get("USD", [])))
