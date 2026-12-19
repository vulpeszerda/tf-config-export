"""DV-14009: 그리핀 공통 층 토큰 전후 + 스킬 없는 프로필이 같은 규격을 받는지 확인.
쓰기: <worktree>/server/.venv/bin/python tools/dv14009_tokens.py <worktree>
"""
import re
import subprocess
import sys
from pathlib import Path

wt = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(wt / "server"))
from moonlet_server.ccengine import profile  # noqa: E402

old = subprocess.run(["git", "-C", str(wt), "show", "origin/main:server/moonlet_server/ccengine/common.md"],
                     capture_output=True, text=True, check=True).stdout.strip()
try:
    import tiktoken
    enc = tiktoken.get_encoding("o200k_base")
    tok = lambda s: len(enc.encode(s))  # noqa: E731
    unit = "o200k_base 토큰"
except Exception as e:  # noqa: BLE001
    tok = len
    unit = f"글자(tiktoken 못 씀: {e})"

g = profile.common(profile.PROFILES[profile.GRIFFIN])
n = profile.common(profile.PROFILES[profile.NOVA])
skill = (profile.UI_SKILL / "SKILL.md").read_text().strip()
refs = {r: (profile.UI_SKILL / "references" / r).read_text().strip() for r in profile.UI_REFERENCES}
print(f"단위: {unit}")
print(f"옛 공통 층(모든 프로필): {tok(old)}")
print(f"새 그리핀 공통 층: {tok(g)}  (줄어든 양 {tok(old) - tok(g)})")
print(f"새 노바·tf 모듈 공통 층: {tok(n)}")
print(f"스킬 SKILL.md(읽을 때만): {tok(skill)}")
for r, t in refs.items():
    print(f"  references/{r}: {tok(t)}")
old_ui = old.split("## 답 꾸미기", 1)[1]
print(f"옛 '답 꾸미기' 절: {tok(old_ui)}")

# 옛 규격의 줄(불릿 머리 뗀 본문)이 새 노바 공통 층에 그대로 있나
def norm(s):
    return re.sub(r"^\s*-\s*", "", s).strip()
missing = [ln for ln in old.splitlines() if ln.strip() and norm(ln) not in n]
print(f"옛 줄 중 새 노바 공통 층에 글자 그대로 없는 줄 {len(missing)}개:")
for ln in missing:
    print("  ", ln[:160])
