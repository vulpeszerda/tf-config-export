"""DV-14321: 작업본 server/의 files_storage.scan을 이 맥 홈에 실제로 돌려 걸린 시간·partial·줄 수만 찍는다(경로·이름은 찍지 않는다).

python3 tools/scan_probe.py <worktree> <large|dup>
"""

import sys
import time
from pathlib import Path

tree, kind = Path(sys.argv[1]), sys.argv[2]
sys.path.insert(0, str(tree / "server"))
from moonlet_server import files_storage  # noqa: E402

home = Path.home()
t0 = time.monotonic()
r = files_storage.scan(home, kind, skip=(home / "srv" / "moonlet").resolve())
dt = time.monotonic() - t0
rows = r.get("entries") or r.get("groups") or []
print(f"kind={kind} 걸림={dt:.1f}초 partial={r['partial']} 본 파일={r['files']} 줄={len(rows)}")
if kind == "large" and rows:
    print("큰 것 크기(GB):", [round(e["size"] / 1024**3, 1) for e in rows[:5]])
if kind == "dup" and rows:
    print("아낄 크기(MB) 앞 5:", [round(g["save"] / 1024**2) for g in rows[:5]], "묶음 파일 수:", [len(g["files"]) for g in rows[:5]])
