"""sips로 그림 → PDF가 되는지 몇 가지 꼴로 본다: python tools/sips_probe.py <png> <출력 폴더>"""
import subprocess
import sys
from pathlib import Path

src, outdir = Path(sys.argv[1]), Path(sys.argv[2])
outdir.mkdir(parents=True, exist_ok=True)
tries = {
    "Z+pdf": ["-Z", "2000", "-s", "format", "pdf"],
    "pdf": ["-s", "format", "pdf"],
    "Z+jpeg": ["-Z", "2000", "-s", "format", "jpeg"],
}
for name, opts in tries.items():
    out = outdir / f"{name}.{'jpg' if 'jpeg' in opts else 'pdf'}"
    r = subprocess.run(["/usr/bin/sips", *opts, str(src), "--out", str(out)], capture_output=True, timeout=60)
    print(name, r.returncode, out.exists(), out.stat().st_size if out.exists() else 0)
    print("  out:", r.stdout.decode()[-300:].strip())
    print("  err:", r.stderr.decode()[-300:].strip())
