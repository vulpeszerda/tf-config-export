"""DV-2235(AR-59 9절 3단계 ④): 실제 2장면 한 편(sfw)을 GPU 대기열로 — 도중 디스패처 재시작 1번·interactive 이미지 1번
끼우기·취소 1번. 설계 12절 3단계 "못 함"(/history 모양·/interrupt·모델 다시 올리는 초)도 이 로그로 잰다.

  media video-live <ID>        — 승인 티켓(dvops_media.TOOL_WRITE)·도는 작업 0·Pod 0 일 때만. 떨어진 프로세스로 시작하고 끝난다.
                                 결과 work/media/<ID>-video.json, 자세한 로그 work/media/<ID>-video.log. 무엇이 실패해도 끝에 down.
                                 0 시작함 · 2 승인 아님 · 3 도는 작업·Pod 있음
  media video-live-wait <ID> [초=540] — 끝날 때까지. 0 모두 됨 · 1 실패 있음 · 20 아직(같은 명령 다시)

순서(sfw 프로젝트 dv2235-live, 장면 2개, 2초 클립):
  1. shorts keyframe(comfy, realvis) — Pod 없음 → 대기열이 pod.sh up sfw --images-only
  2. shorts gen(comfy, Wan) 을 띄움 — 대기열이 pod.sh up sfw(영상 셋업 추가)
     장면 1 생성 중: interactive 등급 sfw 이미지 표 1장(requested_by moonlet:dv2235-test, 결과 sfw/_images)
                    · shorts pod --json down(pod_busy 기대) · pod.sh down(종료 5 기대) · 디스패처 재시작(media-gpu install)
     장면 1 끝 → 양보(앱 요청) → 이미지 → 영상 이어짐 → 장면 2 생성 중 8초 뒤 취소(media-gpu cancel)
  3. 같은 gen 을 다시 → 장면 2만 → done
  4. pod.sh down(--force 없이) · 계정 Pod 0
"""
import json
import os
import re
import subprocess
import sys
import time

HOME = os.path.expanduser("~")
DV = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SF = f"{HOME}/workspace/shorts-factory"
SHORTS = f"{SF}/.venv/bin/shorts"
SF_PY = f"{SF}/.venv/bin/python"
MK_PY = f"{HOME}/workspace/media-kit/.venv/bin/python"
POD_SH = f"{SF}/scripts/pod.sh"
POD_ENV = f"{HOME}/.config/shorts-factory/pod.env"
GLOG = f"{HOME}/.local/share/media-gpu/logs"
NAME = "dv2235-live"
PROJ = f"{HOME}/Movies/shorts-factory/sfw/{NAME}"
KF = ["keyframe", NAME, "--backend", "comfy", "--workflow", f"{SF}/workflows/sdxl_realvis_keyframe.json",
      "--width", "512", "--height", "896"]
GEN = ["gen", NAME, "--backend", "comfy", "--workflow", f"{SF}/workflows/wan22_i2v.json",
       "--width", "480", "--height", "832", "--fps", "16"]
SCENES = {"title": "dv2235 live test", "style": "soft natural morning light, cinematic, photorealistic", "scenes": [
    {"id": 1, "kind": "ai", "duration": 2.0625, "seed": 11,
     "prompt": "a small paper boat drifting slowly across a calm pond, gentle ripples"},
    {"id": 2, "kind": "ai", "duration": 2.0625, "seed": 12,
     "prompt": "a red kite rising slowly over a green grassy hill under a blue sky"},
]}
APP_IMG = ("import sys,json;from media_kit import gpu;import media_kit;from shorts_factory.tool import TOOL;"
           "from shorts_factory import images;media_kit.use(TOOL);"
           "o=str(images.new_out_dir('sfw','dv2235-yield'));"
           "a={'track':'sfw','prompts':['a white ceramic teacup on a wooden table, soft window light'],'count':1,"
           "'negative':'','size':'portrait','seed':123,'character':None,'workflow':None,'backend':'comfy',"
           "'name':'dv2235-yield','fixed_seed':False,'char_desc':True,'out_dir':o};TOOL.exec_check('image',a)\n"
           "with gpu.db() as c: print(gpu.add_exec(c,tool='shorts-factory',step='image',args=a,model='realvis',"
           "track='sfw',kind='image',images=1,spi=8,requested_by='moonlet:dv2235-test'))")


def _file(tid, ext):
    return f"{DV}/work/media/{tid}-video.{ext}"


def _db(sql, args=()):
    import sqlite3

    c = sqlite3.connect(f"file:{HOME}/.local/share/media-gpu/gpu.db?mode=ro", uri=True, timeout=10)
    c.row_factory = sqlite3.Row
    try:
        return [dict(r) for r in c.execute(sql, args).fetchall()]
    finally:
        c.close()


def _latest_job(step, since):
    rows = _db("SELECT * FROM tickets WHERE tool='shorts-factory' AND spec IS NOT NULL AND created_at >= ? "
               "ORDER BY id DESC", (since,))
    return next((r for r in rows if json.loads(r["spec"])["step"] == step), None)


def _ticket(job):
    rows = _db("SELECT * FROM tickets WHERE job=?", (job,))
    return rows[0] if rows else None


def _log(job):
    try:
        with open(f"{GLOG}/{job}.log", encoding="utf-8", errors="replace") as f:
            return f.read()
    except OSError:
        return ""


def _until(pred, secs, step=2.0):
    end = time.time() + secs
    while time.time() < end:
        v = pred()
        if v:
            return v
        time.sleep(step)
    return None


def start(args, active, env_fn, may_write):
    tid = args[0]
    if not may_write():
        print("거절: Pod 를 켜는 시험은 승인 티켓(dvops_media.TOOL_WRITE)에서만")
        return 2
    if active() != 0 or os.path.exists(POD_ENV):
        return 3
    with open(_file(tid, "json"), "w") as f:
        json.dump({"ticket": tid, "finished": False, "steps": {}}, f)
    p = subprocess.Popen(["python3", os.path.abspath(__file__), "_child", tid], cwd=DV, env=env_fn(),
                         stdout=open(_file(tid, "log"), "a"), stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
                         start_new_session=True)
    print(f"실제 2장면 시험을 떨어진 프로세스로 시작(pid {p.pid}). 기다리기: media video-live-wait {tid}")
    return 0


def child(tid):
    path = _file(tid, "json")
    res = json.load(open(path))
    s = res["steps"]
    env = dict(os.environ)

    def save():
        with open(path, "w") as f:
            json.dump(res, f, ensure_ascii=False, indent=1)

    def say(msg):
        print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)

    def run(cmd, timeout):
        p = subprocess.run(cmd, env=env, capture_output=True, text=True, timeout=timeout, stdin=subprocess.DEVNULL)
        return p.returncode, (p.stdout + p.stderr)

    t0 = time.time()
    try:
        # 0. 프로젝트(sfw, 장면 2개)
        if not os.path.isdir(PROJ):
            rc, out = run([SHORTS, "new", NAME, "--track", "sfw", "--text", "dv2235 live test"], 60)
            say(f"new rc {rc} {out.strip()[-200:]}")
        with open(f"{PROJ}/scenes.json", "w") as f:
            json.dump(SCENES, f, ensure_ascii=False, indent=2)
        # 1. 키프레임
        k0 = time.time()
        rc, out = run([SHORTS, *KF], 2400)
        kj = _latest_job("keyframe", k0)
        s["keyframe"] = {"rc": rc, "seconds": round(time.time() - k0), "tail": out[-800:],
                         "ticket": {k: kj[k] for k in ("job", "status", "attempts", "cls", "model")} if kj else None}
        say(f"keyframe rc {rc} {round(time.time() - k0)}초")
        save()
        if rc != 0:
            raise RuntimeError("keyframe 실패")
        # 2. 영상
        g0 = time.time()
        gen = subprocess.Popen([SHORTS, *GEN], env=env, stdout=open(_file(tid, "gen1.out"), "w"),
                               stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL)
        gj = _until(lambda: _latest_job("gen", g0), 60)
        job = gj["job"]
        s["gen"] = {"job": job}
        say(f"gen 표 {job}")
        _until(lambda: "[gen] 씬 1 생성 중" in _log(job), 2400, 3)
        say("장면 1 생성 중")
        # 2a. interactive 이미지 표 끼우기 — 장면 1이 끝나기 전에 넣어야 장면 경계에서 양보한다(먼저 한다)
        rc, out = run([SF_PY, "-c", APP_IMG], 60)
        app = out.strip().splitlines()[-1] if rc == 0 else None
        s["app_image"] = {"rc": rc, "job": app, "out": out.strip()[-300:]}
        say(f"interactive 이미지 표 {app} rc {rc}")
        save()
        # 2b. 끄기 거절(2단계에서 넘겨받은 확인)
        rc, out = run([SHORTS, "pod", "--json", "down"], 120)
        s["down_json"] = {"rc": rc, "out": out.strip()[-400:], "pod_busy": "pod_busy" in out}
        rc, out = run(["bash", POD_SH, "down"], 120)
        s["down_sh"] = {"rc": rc, "out": out.strip()[-300:]}
        say(f"끄기 거절: json {s['down_json']['pod_busy']} · sh rc {rc}")
        # 2c. 디스패처 재시작 — run-exec 은 그대로
        lease = _db("SELECT l.pid FROM leases l JOIN tickets t ON t.id=l.ticket WHERE t.job=?", (job,))
        old_hb = json.load(open(f"{HOME}/.local/share/media-gpu/dispatcher.json")).get("pid")
        rc, out = run([MK_PY, "-m", "media_kit.gpu", "install"], 120)
        new_hb = _until(lambda: (lambda h: h if h.get("pid") != old_hb and time.time() - h.get("alive_at", 0) < 10
                                 else None)(json.load(open(f"{HOME}/.local/share/media-gpu/dispatcher.json"))), 90, 1)
        pid = lease[0]["pid"] if lease else None
        alive = False
        if pid:
            try:
                os.kill(pid, 0)
                alive = True
            except OSError:
                pass
        s["restart"] = {"rc": rc, "old": old_hb, "new": (new_hb or {}).get("pid"), "run_exec_pid": pid,
                        "run_exec_alive_after": alive}
        say(f"디스패처 재시작 {old_hb} → {(new_hb or {}).get('pid')} · run-exec {pid} 살아 있음 {alive}")
        save()
        # 2d. 양보 → 이미지 → 이어짐
        _until(lambda: "양보" in _log(job), 1800, 2)
        y_at = time.time()
        _until(lambda: (_ticket(app) or {}).get("status") in ("done", "failed", "canceled"), 1200, 2)
        a = _ticket(app) or {}
        s["app_image"].update(status=a.get("status"), error=a.get("error"),
                              run_s=round((a.get("finished_at") or 0) - (a.get("started_at") or 0), 1),
                              log_tail=_log(app)[-1200:])
        say(f"이미지 {a.get('status')}")
        _until(lambda: _log(job).count("[gen] 씬 2 생성 중") >= 1, 900, 2)
        s["yield"] = {"seen": "양보" in _log(job), "at": y_at}
        time.sleep(8)
        c0 = time.time()
        rc, out = run([MK_PY, "-m", "media_kit.gpu", "cancel", job], 60)
        _until(lambda: (_ticket(job) or {}).get("status") in ("canceled", "failed", "done"), 300, 1)
        t = _ticket(job) or {}
        s["cancel"] = {"rc": rc, "out": out.strip()[-200:], "status": t.get("status"),
                       "seconds_to_close": round(time.time() - c0, 1),
                       "clip2_exists": os.path.exists(f"{PROJ}/clips/scene_02.mp4")}
        gen.wait(timeout=120)
        s["gen"].update(cli_rc=gen.returncode, log=_log(job)[-6000:], attempts=t.get("attempts"))
        say(f"취소 → {t.get('status')}")
        save()
        # 3. 다시 부르면 장면 2만
        r0 = time.time()
        rc, out = run([SHORTS, *GEN], 1800)
        rj = _latest_job("gen", r0)
        s["rerun"] = {"rc": rc, "seconds": round(time.time() - r0), "tail": out[-1500:],
                      "job": rj["job"] if rj else None, "status": rj and _ticket(rj["job"])["status"],
                      "images": rj and rj["images"], "log": _log(rj["job"])[-3000:] if rj else ""}
        say(f"다시 gen rc {rc}")
    except Exception as exc:  # noqa: BLE001
        s["error"] = repr(exc)
        say(f"오류 {exc!r}")
    finally:
        save()
        rc, out = run(["bash", POD_SH, "down"], 300)
        s["down_end"] = {"rc": rc, "tail": out[-400:]}
        if os.path.exists(POD_ENV):
            rc, out = run(["bash", POD_SH, "down", "--force"], 300)
            s["down_end_force"] = {"rc": rc, "tail": out[-400:]}
        p = subprocess.run([MK_PY, "-m", "media_kit.runpod", "pod-list"], env=env, capture_output=True, text=True,
                           timeout=120)   # stdout 만 JSON(REST 실패 → GraphQL 알림은 stderr)
        try:
            s["account_pods_end"] = len(json.loads(p.stdout))
        except ValueError:
            s["account_pods_end"] = (p.stdout + p.stderr)[-200:]
        rows = _db("SELECT part, ROUND(SUM(usd),4) usd, ROUND(SUM(seconds)) s FROM usage WHERE at >= ? GROUP BY part",
                   (t0,))
        s["ledger"] = rows
        s["seconds"] = round(time.time() - t0)
        res["finished"] = True
        save()
        say("끝")


def _scene_secs(log):
    return [int(x) for x in re.findall(r"\[comfy\] 씬 \d+ 끝 (\d+)초", log)]


def checks(s):
    gen_log = s.get("gen", {}).get("log", "")
    rerun = s.get("rerun", {})
    return {
        "키프레임 2장 → done(대기열)": s.get("keyframe", {}).get("rc") == 0
        and (s["keyframe"].get("ticket") or {}).get("status") == "done",
        "장면 1 도중 pod --json down → pod_busy · pod.sh down → 5": s.get("down_json", {}).get("pod_busy")
        and s.get("down_sh", {}).get("rc") == 5,
        "디스패처 재시작 뒤 run-exec 살아 있음": s.get("restart", {}).get("run_exec_alive_after")
        and s["restart"].get("new") not in (None, s["restart"].get("old")),
        "interactive 이미지가 장면 경계 양보 뒤 done": s.get("yield", {}).get("seen")
        and s.get("app_image", {}).get("status") == "done",
        "장면 2 도중 취소 → canceled, 장면 2 파일 없음": s.get("cancel", {}).get("status") == "canceled"
        and not s["cancel"].get("clip2_exists"),
        "다시 gen → 장면 2만 만들고 done": rerun.get("rc") == 0 and rerun.get("status") == "done"
        and rerun.get("images") == 1 and "씬 1: 이미 있음" in rerun.get("log", "") and "[gen] 씬 1 생성 중" not in rerun.get("log", ""),
        "끝에 down(--force 없이) · 계정 Pod 0": s.get("down_end", {}).get("rc") == 0 and s.get("account_pods_end") == 0,
        "_장면 끝 초(첫 실행)": _scene_secs(gen_log),
        "_장면 끝 초(다시)": _scene_secs(rerun.get("log", "")),
    }


def wait(args):
    tid, secs = args[0], float(args[1]) if len(args) > 1 else 540
    end = time.time() + secs
    while True:
        res = json.load(open(_file(tid, "json")))
        if res.get("finished") or time.time() > end:
            break
        time.sleep(5)
    if not res.get("finished"):
        print(f"아직 — {list(res['steps'])}")
        return 20
    c = checks(res["steps"])
    for k, v in c.items():
        print(f"{'' if k.startswith('_') else ('됨' if v else '실패') + ' · '}{k.lstrip('_')}{': ' + str(v) if k.startswith('_') else ''}")
    return 0 if all(v for k, v in c.items() if not k.startswith("_")) else 1


if __name__ == "__main__" and sys.argv[1:2] == ["_child"]:
    child(sys.argv[2])
