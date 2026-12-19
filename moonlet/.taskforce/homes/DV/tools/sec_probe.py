"""SEC XBRL companyconcept JSON을 받아 work/sec/<CIK>-<tag>.json에 저장한다(조사용, issue #996).
쓰는 법: python3 tools/sec_probe.py <cik> <tag> [<tag> …]
머리말 User-Agent는 Moonlet 서버와 같은 연락처 없는 앱 이름만 쓴다."""
import os
import sys
import urllib.request

UA = "MoonletStock/1.0 (family stock reader)"
HOME = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def main(cik: str, tags: list[str]) -> int:
    out = os.path.join(HOME, "work", "sec")
    os.makedirs(out, exist_ok=True)
    for tag in tags:
        url = (f"https://data.sec.gov/submissions/CIK{int(cik):010d}.json" if tag == "submissions" else
               f"https://data.sec.gov/api/xbrl/companyconcept/CIK{int(cik):010d}/us-gaap/{tag}.json")
        req = urllib.request.Request(url, headers={"User-Agent": UA})
        try:
            body = urllib.request.urlopen(req, timeout=30).read()
        except Exception as e:  # noqa: BLE001
            print(f"{tag}: 실패 {type(e).__name__} {getattr(e, 'code', '')}")
            continue
        path = os.path.join(out, f"{int(cik)}-{tag}.json")
        with open(path, "wb") as f:
            f.write(body)
        print(f"{tag}: {len(body)} 바이트 → {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], sys.argv[2:]))
