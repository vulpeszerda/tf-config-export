"""DV-566 release-run 시험: 가짜 배포 스크립트로 띄우기·이어 보기·문구 막기·gate를 본다(운영 파일 안 건드림)."""
import importlib.util, json, os, subprocess, sys, tempfile, time

spec = importlib.util.spec_from_file_location("dvops", "/Users/stella/workspace/moonlet/.taskforce/homes/DV/bin/dvops.py")
d = importlib.util.module_from_spec(spec)
spec.loader.exec_module(d)

t = tempfile.mkdtemp()
os.makedirs(f"{t}/C/scripts")
os.makedirs(f"{t}/rel/desktop"); os.makedirs(f"{t}/rel/windows")
for p in ("desktop", "windows"):
    json.dump({"version_name": "1.0.0", "notes": "앞 문구"}, open(f"{t}/rel/{p}/latest.json", "w"))
open(f"{t}/C/scripts/release-desktop.sh", "w").write('#!/bin/sh\necho start "$1"; sleep "$SLEEP"; echo done; exit 4\n')
os.chmod(f"{t}/C/scripts/release-desktop.sh", 0o755)
d.C, d.RELEASES, d.RUNS, d.RUN_WAIT = f"{t}/C", f"{t}/rel", f"{t}/runs", 3
os.environ["SLEEP"] = "8"

print("1 앞 문구 막기 →", d.release_run("T-1", "desktop", ["앞 문구"]))
print("2 띄움(3초만 기다림) →", d.release_run("T-1", "desktop", ["새 문구"]))
pid = json.load(open(f"{t}/runs/T-1-desktop.json"))["pid"]
os.environ["TF_TICKET_ID"] = "T-2"
print("3 gate(다른 티켓 진행 중) →", d.main(["release-gate"]))
d.RUN_WAIT = 20
print("4 이어 보기(다시 안 띄움) →", d.release_run("T-1", "desktop", ["새 문구"]))
print("5 끝난 뒤 다시 →", d.release_run("T-1", "desktop", ["새 문구"]))
print("starts in log:", open(f"{t}/runs/T-1-desktop.log").read().count("start"))
os.environ["TF_TICKET_ID"] = "T-1"
print("6 gate(내 티켓) →", d.main(["release-gate"]))
os.environ["TF_TICKET_ID"] = "T-2"
d.release_due = lambda tid: 11  # 진짜 레포를 보지 않게
print("6b gate(도는 배포 없음, 배포할 것 없음) →", d.main(["release-gate"]))
# 7 부모가 죽어도 자식이 사는지: 새 세션 자식을 띄운 부모 프로세스를 죽인다
os.environ["SLEEP"] = "4"
d.RUN_WAIT = 0
code = f"""
import importlib.util,sys
spec=importlib.util.spec_from_file_location('dvops','{spec.origin}');d=importlib.util.module_from_spec(spec);spec.loader.exec_module(d)
d.C,d.RELEASES,d.RUNS,d.RUN_WAIT='{t}/C','{t}/rel','{t}/runs',60
d.release_run('T-3','desktop',['또 새 문구'])
"""
par = subprocess.Popen([sys.executable, "-c", code], stdout=subprocess.DEVNULL)
time.sleep(2); par.kill(); par.wait()
time.sleep(5)
print("7 부모 죽인 뒤 rc 파일 →", open(f"{t}/runs/T-3-desktop.rc").read().strip())
