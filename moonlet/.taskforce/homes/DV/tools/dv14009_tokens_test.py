"""DV-14009 측정용(PR에 넣지 않음): `python3 bin/dvops.py pytest work/wt/directive-DV-14009 <이 파일 절대 경로> -n 0 -s`
그리핀 공통 층 토큰 전후 + 스킬 없는 프로필이 옛 규격을 모두 받는지."""
import re
import subprocess
from pathlib import Path


def test_measure():
    import os
    import sys
    sys.path.insert(0, os.getcwd())  # dvops pytest가 그 트리 server/에서 돈다
    from moonlet_server.ccengine import profile
    wt = Path(profile.__file__).resolve().parents[3]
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
    out = [f"단위: {unit}", f"옛 공통 층(모든 프로필): {tok(old)}",
           f"옛 '답 꾸미기' 절: {tok(old.split('## 답 꾸미기', 1)[1])}",
           f"새 그리핀 공통 층: {tok(g)}  (줄어든 양 {tok(old) - tok(g)})",
           f"새 노바·tf 모듈 공통 층: {tok(n)}",
           f"스킬 SKILL.md(읽을 때만): {tok((profile.UI_SKILL / 'SKILL.md').read_text().strip())}"]
    for r in profile.UI_REFERENCES:
        out.append(f"  references/{r}: {tok((profile.UI_SKILL / 'references' / r).read_text().strip())}")
    norm = lambda s: re.sub(r"^\s*-\s*", "", s).strip()  # noqa: E731
    missing = [ln for ln in old.splitlines() if ln.strip() and norm(ln) not in n]
    out.append(f"옛 줄 중 새 노바 공통 층에 글자 그대로 없는 줄 {len(missing)}개:")
    out += ["   " + ln[:200] for ln in missing]
    print("\n=== DV-14009 ===\n" + "\n".join(out))
