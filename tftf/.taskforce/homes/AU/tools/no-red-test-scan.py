"""정기 audit의 no-red-test 점검 — 세는 부분(사람 지시 tftf.LEADER-1329, AU-195).

DV 머지 관문(DV 홈 tools/engine-fix.py, LEADER-1327)은 코드만 되돌려도 새 테스트가 다 통과하면(green)
PR 본문 줄 맨 앞 `no-red-test: <이유>`가 있을 때만 머지한다. 그 줄은 DV가 직접 쓴다 — 그래서 감사가 센다.

  python3 tools/no-red-test-scan.py <since ISO 시각>

since 뒤에 머지된 PR(tf 레포·agentport — engine-fix가 머지하는 두 곳)을 모두 받아 센다.
- 분모1: 머지 PR 수 · 분모2: 코드 PR 수(테스트가 아닌 .py를 바꿈 — 관문이 되돌림 확인을 하는 PR, engine-fix.py split_changes와 같은 기준)
- 분자: 본문에 `no-red-test:` 줄이 있는 PR — 모두 나열(번호·제목·머지 시각·이유 원문)
마지막 줄은 요약 JSON. 실패하면 0이 아닌 코드.
"""
import json, os, re, shutil, subprocess, sys
from datetime import datetime

REPOS = ["vulpeszerda/taskforce-engine", "vulpeszerda/agentport"]
GH = shutil.which("gh") or "/opt/homebrew/bin/gh"
LIMIT = 300
NO_RED = re.compile(r"^no-red-test:[ \t]*(\S.*)$", re.M)  # engine-fix.py NO_RED와 같은 꼴


def is_code(path):
    test = path.startswith("tests/") or os.path.basename(path).startswith("test_")
    return path.endswith(".py") and not test


def merged_since(repo, since):
    s = datetime.fromisoformat(since).astimezone()
    out = subprocess.run([GH, "pr", "list", "-R", repo, "--state", "merged", "--limit", str(LIMIT),
                          "--search", f"merged:>={s.date().isoformat()}",
                          "--json", "number,title,mergedAt,author,body,files"],
                         capture_output=True, text=True, timeout=120, check=True).stdout
    prs = json.loads(out)
    if len(prs) >= LIMIT:
        raise RuntimeError(f"{repo} {len(prs)}건 — 상한에 닿음")
    return [p for p in prs if datetime.fromisoformat(p["mergedAt"].replace("Z", "+00:00")) > s]


def scan(since):
    rows, merged, code = [], 0, 0
    for repo in REPOS:
        for p in merged_since(repo, since):
            merged += 1
            is_code_pr = any(is_code(f["path"]) for f in p.get("files") or [])
            code += is_code_pr
            reasons = NO_RED.findall(p.get("body") or "")
            if reasons:
                rows.append({"pr": f"{repo.split('/')[1]}#{p['number']}", "title": p["title"][:100],
                             "merged_at": p["mergedAt"], "author": (p.get("author") or {}).get("login"),
                             "code_pr": is_code_pr, "reason": " / ".join(r.strip() for r in reasons)[:400]})
    return {"since": since, "merged": merged, "code_prs": code, "no_red_test": len(rows),
            "ratio": round(len(rows) / code, 2) if code else None, "prs": rows}


def line(r):
    ratio = f"{r['ratio']:.0%}" if r["ratio"] is not None else "—"
    return (f"no-red-test 점검(since {r['since']}): 머지 PR {r['merged']}건 · 코드 PR {r['code_prs']}건 · "
            f"no-red-test {r['no_red_test']}건(코드 PR 대비 {ratio})")


def main():
    r = scan(sys.argv[1])
    print(line(r))
    for p in r["prs"]:
        print(f"- {p['pr']} {p['merged_at'][:16]} {p['title']}\n  이유: {p['reason']}")
    print(json.dumps(r, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
