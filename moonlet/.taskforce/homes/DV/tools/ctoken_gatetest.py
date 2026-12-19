"""DV-7630: dvops_ctoken.gate를 임시 경로·가짜 tf로 시험한다(진짜 파일·엔진·티켓은 안 건드림)."""
import os
import sys
import time

DV = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, f"{DV}/bin")
import dvops_ctoken as c  # noqa: E402

T = f"{DV}/work/ctoken-test/gate"
os.makedirs(T, exist_ok=True)
for n in ("tok", "st", "al.json"):
    if os.path.exists(f"{T}/{n}"):
        os.remove(f"{T}/{n}")
c.TOKEN, c.STATE, c.ALERTS, c.STATE_DIR = f"{T}/tok", f"{T}/st", f"{T}/al.json", T
calls = []
c._tf = lambda *a: (calls.append(a[:2]) or (0, "ok"))
c.reload = lambda tid: (calls.append(("reload", tid)) or 0)  # DV-7999: 진짜 launchd 일을 띄우지 않게
c._pid = lambda label=c.LABEL: None


def run(label):
    calls.clear()
    rc = c.gate()
    print(f"→ {label}: rc {rc} tf {calls}\n")


run("state 없음(1 기대)")
open(c.STATE, "w").write(f"none 0 {int(time.time())}\n")
run("파일 없음·그대로(0, 호출 없음)")
open(c.TOKEN, "w").write("x")
run("파일 생김(restart 한 번)")
run("다시 — 이미 요청(호출 없음)")
m = str(int(os.stat(c.TOKEN).st_mtime))
open(c.STATE, "w").write(f"{m} 1 {int(time.time())}\n")
run("재시작 뒤 맞음(0)")
old = time.time() - 340 * 86400
os.utime(c.TOKEN, (old, old))
m = str(int(old))
open(c.STATE, "w").write(f"{m} 1 {int(time.time())}\n")
run("340일 지남(Leader report 한 번)")
run("다시(호출 없음)")
print("11개월 뒤:", c._day(c._plus_months(1796544000, 11)), "· 1년:", c._day(1796544000 + c.LIFE))
