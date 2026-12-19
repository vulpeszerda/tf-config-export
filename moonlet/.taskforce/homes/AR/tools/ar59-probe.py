"""AR-59: 설계가 기대는 조건을 운영 코드(media-kit, 읽기만) + 임시 폴더의 gpu.db 로 확인한다. 운영 DB·돈은 건드리지 않는다."""
import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

sys.dont_write_bytecode = True
T = Path(tempfile.mkdtemp(prefix="ar59-"))
SRC = "/Users/stella/workspace/media-kit"
os.environ.update(MEDIA_GPU_HOME=str(T / "conf"), MEDIA_GPU_DATA=str(T / "gpu"))
(T / "conf").mkdir()
pod_dir = T / "pod"
pod_dir.mkdir()
text = Path(f"{SRC}/media_kit/gpu/backends.toml").read_text()
text = text.replace("~/.config/shorts-factory", str(pod_dir)).replace("~/Movies/shorts-factory/nsfw/_images", str(T / "data"))
(T / "b.toml").write_text(text)
os.environ["MEDIA_GPU_BACKENDS"] = str(T / "b.toml")
sys.path.insert(0, SRC)
from media_kit import gpu  # noqa: E402
from media_kit.gpu import sched  # noqa: E402

(T / "conf" / "enabled").write_text("image-gen\nshorts-factory\nshorts-factory:exec\n")
print("a. 스위치 파일에 새 이름을 더해도 읽힘:", gpu.enabled("shorts-factory"), gpu.enabled("shorts-factory:exec"),
      "| 등록표에 없는 이름은 tool_entry =", gpu.tool_entry("shorts-factory:exec"))

cm1 = gpu.db()
c = cm1.__enter__()
for col in ("spec TEXT", "queued_at REAL", "cancel INTEGER NOT NULL DEFAULT 0", "attempts INTEGER NOT NULL DEFAULT 0",
            "state TEXT", "error TEXT"):
    c.execute(f"ALTER TABLE tickets ADD COLUMN {col}")
cm1.__exit__(None, None, None)
cm2 = gpu.db()  # 옛 코드가 다시 연다
c = cm2.__enter__()
tid = gpu.add_ticket(c, tool="shorts-factory", job="x_probe001", data_root=str(T / "data"), env_prefix="SHORTS_MEDIA",
                     cmd=["true"], model="wan22-i2v", track="sfw", kind="video", requested_by=None, images=6, spi=70, dummy=False)
t = c.execute("SELECT * FROM tickets WHERE id=?", (tid,)).fetchone()
print("b. 열을 더한 gpu.db 에 옛 add_ticket 이 그대로 씀:", t["cls"], t["backend"], "cancel", t["cancel"], "attempts", t["attempts"])
print("   sfw 영상 표의 백엔드(Pod tracks=nsfw 라도):", gpu.route("shorts-factory", "wan22-i2v", "sfw", 6))

from media_kit.gpu.dispatcher import Dispatcher  # noqa: E402

d = Dispatcher()
(T / "data").mkdir()
d.sync(c)
print("c. 도구 대기열(.jobs.db)에 없는 표를 지금 sync 가 닫는 상태:", c.execute("SELECT status FROM tickets WHERE id=?", (tid,)).fetchone()[0])

now = 100000.0
wait = gpu.registry()["wait"]
mk = lambda i, cls, age: {"id": i, "cls": cls, "model": "m", "created_at": now - age}
print("d. 1시간 넘은 batch(1) vs 10초 된 앱 요청(2) 순서:", [x["id"] for x in sched.order([mk(1, "batch", 3700), mk(2, "interactive", 10)], None, now, wait)],
      "| 양보 때 batch 시각을 지금으로 되돌리면:", [x["id"] for x in sched.order([mk(1, "batch", 0), mk(2, "interactive", 10)], None, now, wait)])

be = gpu.backend("pod-shorts")
row = {"dummy": 0, "images": 1, "spi": 1020}
print("e. LoRA 17분, Pod 꺼짐 예상 $", round(sched.job_cost(c, row, be, time.time()), 3), end="")
(pod_dir / "pod.env").write_text("POD_ID=p\n")
print(" | Pod 켜짐(지금 코드) $", sched.job_cost(c, row, be, time.time()))
(pod_dir / "pod.env").unlink()

# f. 매번 죽는 작업이 몇 번이고 다시 대기하나(지금 reap)
import sqlite3  # noqa: E402

j = sqlite3.connect(T / "data" / ".jobs.db")
j.execute("CREATE TABLE jobs (id TEXT, status TEXT)")
j.execute("INSERT INTO jobs VALUES ('j_dead0001', 'running')")
j.commit()
tid2 = gpu.add_ticket(c, tool="shorts-factory", job="j_dead0001", data_root=str(T / "data"), env_prefix="SHORTS_MEDIA", cmd=["true"],
                      model="lustify", track="nsfw", kind="image", requested_by=None, images=1, spi=8, dummy=False)
n = 0
for _ in range(10):
    c.execute("UPDATE tickets SET status='running' WHERE id=?", (tid2,))
    j.execute("UPDATE jobs SET status='running'")
    j.commit()
    c.execute("INSERT OR REPLACE INTO leases VALUES (?, 'pod-shorts', 999999, ?)", (tid2, time.time()))
    d.reap(c)
    n += c.execute("SELECT status FROM tickets WHERE id=?", (tid2,)).fetchone()[0] == "queued"
print("f. run-job 이 10번 죽으면 다시 대기한 횟수:", n, "(상한 없음)" if n == 10 else "")
c.close()

# g. pod.sh 가 ideogram 을 거절하나(코드 줄)
src = Path("/Users/stella/workspace/image-gen/scripts/pod.sh").read_text()
print("g. image-gen pod.sh up 이 받는 모델에 ideogram:", "ideogram" in src, "| pod_setup:", "ideogram" in Path(
    "/Users/stella/workspace/image-gen/scripts/pod_setup.sh").read_text())

# h. 새 세션으로 띄운 프로세스가 SIGTERM 을 잡아 뒷정리하고 75 로 끝나나(취소·양보 종료 코드)
code = "import signal,sys,time\nsignal.signal(signal.SIGTERM, lambda *_: sys.exit(75))\nprint('up', flush=True)\ntime.sleep(30)"
p = subprocess.Popen([sys.executable, "-c", code], start_new_session=True, stdout=subprocess.PIPE)
p.stdout.readline()
os.kill(p.pid, 15)
print("h. 새 세션 프로세스 SIGTERM 처리 종료 코드:", p.wait(timeout=5))
b = subprocess.run(["sysctl", "-n", "kern.boottime"], capture_output=True, text=True).stdout.strip()
print("i. 부팅 시각을 읽을 수 있나:", b[:40])

# j. 돈 표: Secure 4090 $0.89/h
r = 0.89 / 3600
short = 300 + 6 * 7 + 6 * 75
print("j. 쇼츠 1편(6장면) 일하는 초", short, "$", round(short * r, 2), "| 유휴 30분 더하면 $", round((short + 1800) * r, 2))
lora = 234 + 300 + 1020
print("   LoRA 1번 초", lora, "$", round(lora * r, 2), "| 유휴 30분 더하면 $", round((lora + 1800) * r, 2))
print("   하루 $10 =", round(10 / 0.89, 1), "시간 · 시간당 $3 안에 Pod", int(3 / 0.89), "개 · Pod 2개+Serverless 1시간 내내 $", round(0.89 * 2 + 1.344, 3))
print("   쇼츠를 이어 하루에", int((10 - 1800 * r) / ((short - 300) * r)), "편, LoRA 이어서", int((10 - 1800 * r) / (1020 * r)), "번")
for rate, name in ((0.34, "Community"), (0.89, "Secure")):
    rr = rate / 3600
    for n_img in (26, 32, 100, 144, 200):
        print(f"   ideogram {n_img}장 {name}: Serverless ${(n_img*21+59+20)*1.344/3600:.2f} · Pod ${(140+59+n_img*19+1800)*rr:.2f}")
import shutil  # noqa: E402

shutil.rmtree(T)
