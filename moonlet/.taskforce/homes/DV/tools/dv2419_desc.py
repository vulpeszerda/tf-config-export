"""DV-2419: openapi.json의 tag 설명(이름 부분 문자열) 또는 경로 하나의 전체 description을 찍는다. 인자: json tag|op 이름-or-METHOD 경로"""
import json
import sys

spec = json.load(open(sys.argv[1], encoding="utf-8"))
if sys.argv[2] == "tag":
    for t in spec.get("tags", []):
        if sys.argv[3].lower() in json.dumps(t, ensure_ascii=False).lower():
            print("##", t.get("name"))
            print(t.get("description"))
else:
    op = spec["paths"][sys.argv[4]][sys.argv[3].lower()]
    print(op.get("description"))
