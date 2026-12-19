"""DV-14009 실측 결과 요약: work/dv14009-live/*.json → 백엔드×경우 표."""
import json
import sys
from pathlib import Path

d = Path(sys.argv[1])
for f in sorted(d.glob("*.json")):
    r = json.loads(f.read_text())
    names = []
    for t in r.get("tools", []):
        try:
            j = json.loads(t)
            s = j.get("summary", "")
            names.append(j.get("name", "?") + ("(" + s[-45:] + ")" if s else ""))
        except Exception:  # noqa: BLE001
            names.append(t[:60])
    te = r.get("turn_end", [{}])[-1] if r.get("turn_end") else {}
    blocks = r.get("blocks", [])
    errs = [e for b in blocks for e in b["errors"]]
    st = te.get("status")
    print(f"{f.stem}: status={st} blocks={len(blocks)} errs={len(errs)} ctx={te.get('context_tokens')} prompt={(te.get('usage') or {}).get('prompt_tokens')}")
    print("   TOOLS:", " | ".join(names))
    if st != "ok":
        print("   WHY:", (te.get("error") or te.get("result") or "")[:120])
