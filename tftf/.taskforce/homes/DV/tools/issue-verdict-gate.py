#!/usr/bin/env python3
"""ops 사전 확인(DV-245) — action=issue_verdict는 claude 없이 라벨·판정 코멘트를 반영한다.

표준 입력 = 티켓 보기 JSON. data.action == "issue_verdict"이고 data.target = "#N"(tf 레포) 또는 "agentport#N",
data.verdict ∈ {accepted, on-hold}일 때만 처리하고 0으로 끝낸다.
그 밖(다른 action·값 모자람·gh 실패)은 1로 끝내 claude에게 넘긴다.
"""
import json
import re
import shutil
import subprocess
import sys
import tempfile

REPOS = {"": "vulpeszerda/taskforce-engine", "agentport": "vulpeszerda/agentport"}  # target 앞 이름 → 레포(EW 감시 레포)
GH = shutil.which("gh") or "/opt/homebrew/bin/gh"  # 데몬(launchd) PATH가 좁아도 찾게
OTHER = {"accepted": "on-hold", "on-hold": "accepted"}
WORD = {"accepted": "진행", "on-hold": "보류"}


def gh(repo, *args):
    return subprocess.run([GH, *args, "-R", repo], capture_output=True, text=True, check=True).stdout


def main():
    t = json.load(sys.stdin)
    d = t.get("data") or {}
    m = re.fullmatch(r"(?:(?:vulpeszerda/)?([\w-]+))?#?(\d+)", str(d.get("target", "")).strip())
    verdict = d.get("verdict")
    repo = REPOS.get(m.group(1) or "") if m else None
    if d.get("action") != "issue_verdict" or not repo or verdict not in OTHER:
        print("issue_verdict가 아니거나 target·verdict가 모자람 — claude가 처리")
        return 1
    n = m.group(2)
    try:
        gh(repo, "issue", "edit", n, "--add-label", verdict, "--remove-label", OTHER[verdict])
        with tempfile.NamedTemporaryFile("w", suffix=".md") as f:
            f.write(f"tftf Leader 판정: {WORD[verdict]} (요청 {t.get('id')})\n\n{t.get('body', '')}")
            f.flush()
            url = gh(repo, "issue", "comment", n, "--body-file", f.name).strip()
        labels = [l["name"] for l in json.loads(gh(repo, "issue", "view", n, "--json", "labels"))["labels"]]
    except subprocess.CalledProcessError as e:
        print(f"gh 실패: {' '.join(e.cmd)}\n{e.stderr}")
        return 1
    if verdict not in labels or OTHER[verdict] in labels:
        print(f"반영 뒤 라벨이 맞지 않음: {labels}")
        return 1
    print(f"{repo} issue #{n}에 Leader 판정 '{WORD[verdict]}'을 반영했다 — `{verdict}` 라벨과 판정 코멘트(claude 없이 [gates] 스크립트로).\n"
          f"## 확인\n- 다시 조회한 라벨: {', '.join(labels)}\n- 코멘트: {url}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
