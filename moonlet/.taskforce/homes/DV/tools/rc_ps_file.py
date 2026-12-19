"""PowerShell 파일을 집주인 PC에서 moonlet-rc ps --stdin으로 돌린다(셸 리다이렉트가 막혀 있어서, DV-14912).
쓰기: python3 tools/rc_ps_file.py <ps1 파일> [제한 초=120]"""
import subprocess
import sys

script = open(sys.argv[1], encoding="utf-8").read()
timeout = sys.argv[2] if len(sys.argv) > 2 else "120"
p = subprocess.run(["/Users/stella/.local/bin/moonlet-rc", "--actor", "DV", "ps", "--stdin", "--timeout", timeout],
                   input=script, capture_output=True, text=True)
print((p.stdout + p.stderr).strip())
sys.exit(p.returncode)
