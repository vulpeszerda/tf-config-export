"""티켓 여러 개를 한 줄씩 요약한다(daily-report용, LEADER-947).

쓰는 법: python3 tools/ticket-brief.py <티켓ID> [<티켓ID> ...]
각 티켓의 상태·종류·title·결과 요약 줄(앞 'XX 결과:' 줄은 건너뜀)·안 끝난 블로커를 출력한다.
`tf show` 전문(티켓당 ~10KB)을 Claude가 읽지 않게 하려는 것이다.
"""
import json
import subprocess
import sys


def brief(tid: str) -> str:
    p = subprocess.run(["tf", "show", tid], capture_output=True, text=True)
    if p.returncode != 0:
        return f"{tid} · 읽기 실패: {p.stderr.strip()[:200]}"
    t = json.loads(p.stdout)
    lines = [ln.strip() for ln in (t.get("result") or "").splitlines() if ln.strip()]
    lines = [ln for ln in lines if not ln.endswith("결과:")]
    summary = lines[0][:220] if lines else "-"
    open_blk = [b["blocker_id"] for b in t.get("blockers") or [] if not b.get("resolved_at")]
    out = f"{tid} · {t.get('status')} · {t.get('kind')} · {t.get('title','')[:90]}\n  결과: {summary}"
    if open_blk:
        out += f"\n  안 끝난 블로커: {', '.join(open_blk)}"
    if t.get("progress"):
        out += f"\n  progress: {t['progress'][:200]}"
    return out


def main() -> int:
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    for tid in sys.argv[1:]:
        print(brief(tid))
    return 0


if __name__ == "__main__":
    sys.exit(main())
