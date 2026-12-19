"""DV-2419: 공개 자료원이 연락처 없는 일반 User-Agent에 답하는지 본다(개인 정보 없음). 인자: url [user-agent]. 상태·길이·앞 300자."""
import sys
import urllib.error
import urllib.request

ua = sys.argv[2] if len(sys.argv) > 2 else "MoonletStock/1.0 (family stock reader)"
req = urllib.request.Request(sys.argv[1], headers={"User-Agent": ua})
try:
    with urllib.request.urlopen(req, timeout=20) as r:
        body = r.read()
        print(r.status, len(body), r.headers.get("content-type"))
except urllib.error.HTTPError as e:
    body = e.read()
    print(e.code, len(body), e.headers.get("content-type"))
print(body[:400].decode("utf-8", "replace").replace("\n", " "))
