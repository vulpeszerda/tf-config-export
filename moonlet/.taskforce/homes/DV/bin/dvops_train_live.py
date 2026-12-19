"""DV-2236(AR-59 9절 4단계 ②): 실제 LoRA 학습 한 번을 GPU 대기열로 — 옷 입은 가상 성인 그림 4장·1에폭, 도중 run-exec
죽이기 1번 → lora.safetensors 받음. 이어서 같은 캐릭터로 짧은 학습 하나를 띄워 취소(설계 12절: accelerate 자식까지 묶음으로
꺼지는지) → 시험 캐릭터 삭제. kohya 설치 초·학습 초도 이 로그로 잰다.

  media train-live <ID>        — 승인 티켓(dvops_media.TOOL_WRITE)·도는 작업 0·Pod 0 일 때만. 떨어진 프로세스로 시작하고 끝난다.
                                 결과 work/media/<ID>-train.json, 자세한 로그 work/media/<ID>-train.log. 무엇이 실패해도 끝에
                                 시험 캐릭터 삭제·down. 0 시작함 · 2 승인 아님 · 3 도는 작업·Pod 있음
  media train-live-wait <ID> [초=540] — 끝날 때까지. 0 모두 됨 · 1 실패 있음 · 20 아직(같은 명령 다시)

순서:
  1. shorts image --track sfw(4장, 같은 seed, 옷·배경만 다름) — 대기열이 pod.sh up sfw --images-only
  2. 데이터셋(work/media/<ID>-ds: 4장 + 캡션) · shorts char add <CHAR> --track nsfw(가상 30세 성인)
  3. shorts train <CHAR> <ds> "<CHAR> woman" 1 — 대기열이 pod.sh up nsfw --images-only(Lustify 추가). train-start 가 보이면
     run-exec 을 SIGKILL → 디스패처가 다시 띄움 → 같은 학습에 붙음 → done, lora.safetensors
  4. shorts train … 3에폭을 띄우고 train-start 20초 뒤 media-gpu cancel → Pod 끄기 줄(세션·묶음·남은 수)
  5. 시험 캐릭터 폴더 삭제 · pod.sh down(--force 없이) · 계정 Pod 0 · 장부
"""
import glob
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import time

HOME = os.path.expanduser("~")
DV = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SF = f"{HOME}/workspace/shorts-factory"
SHORTS = f"{SF}/.venv/bin/shorts"
MK_PY = f"{HOME}/workspace/media-kit/.venv/bin/python"
POD_SH = f"{SF}/scripts/pod.sh"
POD_ENV = f"{HOME}/.config/shorts-factory/pod.env"
GLOG = f"{HOME}/.local/share/media-gpu/logs"
CHAR = "dv2236test"
CHAR_DIR = f"{HOME}/Movies/shorts-factory/nsfw/_characters/{CHAR}"
LOOK = "photo of a 30-year-old adult woman, short black bob hair, brown eyes, natural makeup"
OUTFITS = [("navy blazer and white shirt", "city street"), ("grey wool sweater", "cozy cafe"),
           ("green raincoat", "park path"), ("denim jacket and black t-shirt", "bookstore")]


def _file(tid, ext):
    return f"{DV}/work/media/{tid}-train.{ext}"


def _db(sql, args=()):
    import sqlite3

    c = sqlite3.connect(f"file:{HOME}/.local/share/media-gpu/gpu.db?mode=ro", uri=True, timeout=10)
    c.row_factory = sqlite3.Row
    try:
        return [dict(r) for r in c.execute(sql, args).fetchall()]
    finally:
        c.close()


def _latest(step, since):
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


def _brief(t):
    return {k: t.get(k) for k in ("job", "status", "attempts", "cls", "model", "error")} if t else None


def start(args, active, env_fn, may_write):
    tid = args[0]
    if not may_write():
        print("거절: Pod 를 켜는 시험은 승인 티켓(dvops_media.TOOL_WRITE)에서만")
        return 2
    if active() != 0 or os.path.exists(POD_ENV):
        return 3
    if os.path.exists(CHAR_DIR):
        print(f"거절: 시험 캐릭터 폴더가 이미 있음 {CHAR_DIR}")
        return 3
    with open(_file(tid, "json"), "w") as f:
        json.dump({"ticket": tid, "finished": False, "steps": {}}, f)
    p = subprocess.Popen(["python3", os.path.abspath(__file__), "_child", tid], cwd=DV, env=env_fn(),
                         stdout=open(_file(tid, "log"), "a"), stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
                         start_new_session=True)
    print(f"실제 LoRA 학습 시험을 떨어진 프로세스로 시작(pid {p.pid}). 기다리기: media train-live-wait {tid}")
    return 0


def child(tid):
    path = _file(tid, "json")
    res = json.load(open(path))
    s = res["steps"]
    env = dict(os.environ)
    ds = f"{DV}/work/media/{tid}-ds"

    def save():
        with open(path, "w") as f:
            json.dump(res, f, ensure_ascii=False, indent=1)

    def say(msg):
        print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)

    def run(cmd, timeout):
        p = subprocess.run(cmd, env=env, capture_output=True, text=True, timeout=timeout, stdin=subprocess.DEVNULL)
        return p.returncode, (p.stdout + p.stderr)

    t0 = time.time()
    res["t0"] = t0
    try:
        # 1. 그림 4장(sfw, 같은 seed)
        i0 = time.time()
        prompts = [f"{LOOK}, wearing {o}, {b}, upper body, looking at camera" for o, b in OUTFITS]
        rc, out = run([SHORTS, "image", *prompts, "--track", "sfw", "-n", "1", "--fixed-seed", "--seed", "4242",
                       "--size", "square", "--name", f"{tid}-lora"], 2400)
        m = re.search(r"\[image\] 완료 → (\S+)", out)
        s["images"] = {"rc": rc, "seconds": round(time.time() - i0), "out_dir": m and m.group(1),
                       "ticket": _brief(_latest("image", i0)), "tail": out[-600:]}
        say(f"그림 rc {rc} {s['images']['seconds']}초 → {s['images']['out_dir']}")
        save()
        if rc != 0 or not m:
            raise RuntimeError("그림 실패")
        pngs = sorted(p for p in glob.glob(f"{m.group(1)}/*.png") if not p.endswith("sheet.png"))[:4]
        # 2. 데이터셋 · 시험 캐릭터
        os.makedirs(ds, exist_ok=True)
        for i, (p, (o, b)) in enumerate(zip(pngs, OUTFITS), start=1):
            shutil.copy2(p, f"{ds}/{i}.png")
            with open(f"{ds}/{i}.txt", "w") as f:
                f.write(f"{CHAR} woman, wearing {o}, {b}, upper body")
        rc, out = run([SHORTS, "char", "add", CHAR, f"{ds}/1.png", "--track", "nsfw", "--desc",
                       "a 30-year-old adult woman, short black bob hair, brown eyes"], 60)
        s["char"] = {"rc": rc, "pngs": len(pngs), "out": out.strip()[-200:]}
        say(f"캐릭터 rc {rc} · 그림 {len(pngs)}장")
        save()
        if rc != 0 or len(pngs) != 4:
            raise RuntimeError("데이터셋·캐릭터 실패")
        # 3. 학습 1에폭 — train-start 뒤 run-exec 죽이기
        r0 = time.time()
        tr = subprocess.Popen([SHORTS, "train", CHAR, ds, f"{CHAR} woman", "1"], env=env,
                              stdout=open(_file(tid, "train1.out"), "w"), stderr=subprocess.STDOUT,
                              stdin=subprocess.DEVNULL)
        tj = _until(lambda: _latest("train", r0), 60)
        job = tj["job"]
        s["train"] = {"job": job}
        say(f"학습 표 {job}")
        _until(lambda: "[lora] train-start" in _log(job) or (_ticket(job) or {}).get("status") in ("failed", "canceled"),
               3000, 3)
        s["train"]["train_start_seen_at"] = round(time.time() - r0)
        time.sleep(5)
        lease = _db("SELECT l.pid FROM leases l JOIN tickets t ON t.id=l.ticket WHERE t.job=?", (job,))
        pid = lease[0]["pid"] if lease else None
        if pid:
            os.killpg(pid, signal.SIGKILL)   # run-exec 묶음(맥 쪽 ssh 포함) — Pod 의 학습은 따로 돈다
        s["train"]["killed_pid"] = pid
        say(f"run-exec {pid} 죽임")
        save()
        _until(lambda: (_ticket(job) or {}).get("status") in ("done", "failed", "canceled"), 3000, 3)
        tr.wait(timeout=120)
        t = _ticket(job) or {}
        lg = _log(job)
        st = json.loads(t.get("state") or "{}")
        lora = f"{CHAR_DIR}/lora.safetensors"
        s["train"].update(status=t.get("status"), attempts=t.get("attempts"), error=t.get("error"), cli_rc=tr.returncode,
                          seconds=round(time.time() - r0), result=st.get("result"), log=lg[-6000:],
                          launches=lg.count("Pod 에서 학습 시작"), reattached="다시 붙음" in lg,
                          lora_bytes=os.path.getsize(lora) if os.path.exists(lora) else 0)
        say(f"학습 {t.get('status')} 시도 {t.get('attempts')} · lora {s['train']['lora_bytes']}바이트")
        save()
        # 4. 취소 — 프로세스 묶음 끄기
        c0 = time.time()
        tr = subprocess.Popen([SHORTS, "train", CHAR, ds, f"{CHAR} woman", "3"], env=env,
                              stdout=open(_file(tid, "train2.out"), "w"), stderr=subprocess.STDOUT,
                              stdin=subprocess.DEVNULL)
        cj = _until(lambda: _latest("train", c0), 60)["job"]
        _until(lambda: "[lora] train-start" in _log(cj) or (_ticket(cj) or {}).get("status") in ("failed", "done"),
               1200, 2)
        time.sleep(20)
        k0 = time.time()
        rc, out = run([MK_PY, "-m", "media_kit.gpu", "cancel", cj], 60)
        _until(lambda: (_ticket(cj) or {}).get("status") in ("canceled", "failed", "done"), 300, 1)
        tr.wait(timeout=120)
        t = _ticket(cj) or {}
        lg = _log(cj)
        kl = re.search(r"\[lora\] 취소 — Pod 학습 (?:끄기|을 끄지 못함): (.*)", lg)
        s["cancel"] = {"job": cj, "rc": rc, "status": t.get("status"), "seconds_to_close": round(time.time() - k0, 1),
                       "kill_line": kl and kl.group(1), "log": lg[-3000:]}
        say(f"취소 → {t.get('status')} · {s['cancel']['kill_line']}")
    except Exception as exc:  # noqa: BLE001
        s["error"] = repr(exc)
        say(f"오류 {exc!r}")
    finally:
        save()
        if os.path.basename(CHAR_DIR) == CHAR and os.path.isdir(CHAR_DIR):
            shutil.rmtree(CHAR_DIR)
        s["char_deleted"] = not os.path.exists(CHAR_DIR)
        rc, out = run(["bash", POD_SH, "down"], 300)
        s["down_end"] = {"rc": rc, "tail": out[-400:]}
        if os.path.exists(POD_ENV):
            rc, out = run(["bash", POD_SH, "down", "--force"], 300)
            s["down_end_force"] = {"rc": rc, "tail": out[-400:]}
        p = subprocess.run([MK_PY, "-m", "media_kit.runpod", "pod-list"], env=env, capture_output=True, text=True,
                           timeout=120)   # stdout 만 JSON
        try:
            s["account_pods_end"] = len(json.loads(p.stdout))
        except ValueError:
            s["account_pods_end"] = (p.stdout + p.stderr)[-200:]
        time.sleep(15)   # 디스패처가 Pod 꺼짐을 보고 boot·idle 을 장부에 적을 때까지
        s["ledger"] = _db("SELECT part, ROUND(SUM(usd),4) usd, ROUND(SUM(seconds)) s FROM usage WHERE at >= ? "
                          "GROUP BY part", (t0,))
        s["seconds"] = round(time.time() - t0)
        res["finished"] = True
        save()
        say("끝")


def checks(s):
    tr, ca = s.get("train", {}), s.get("cancel", {})
    return {
        "그림 4장(sfw, 대기열) done": s.get("images", {}).get("rc") == 0 and s.get("char", {}).get("pngs") == 4,
        "학습 도중 run-exec 죽임 → 같은 학습에 다시 붙어 done(시도 2, 학습 시작 1번)": tr.get("status") == "done"
        and tr.get("attempts") == 2 and tr.get("reattached") and tr.get("launches") == 1,
        "lora.safetensors 받음": (tr.get("lora_bytes") or 0) > 1_000_000,
        "취소 → canceled, Pod 프로세스 0개 남음": ca.get("status") == "canceled"
        and "KILL 뒤 남음 0개" in (ca.get("kill_line") or ""),
        "시험 캐릭터 삭제": s.get("char_deleted"),
        "끝에 down(--force 없이) · 계정 Pod 0": s.get("down_end", {}).get("rc") == 0 and s.get("account_pods_end") == 0,
        "_설치·학습 초": (tr.get("result") or {}),
        "_취소 끄기 줄": ca.get("kill_line"),
        "_장부": s.get("ledger"),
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
        print(f"{'' if k.startswith('_') else ('됨' if v else '실패') + ' · '}{k.lstrip('_')}"
              f"{': ' + str(v) if k.startswith('_') else ''}")
    return 0 if all(v for k, v in c.items() if not k.startswith("_")) else 1


if __name__ == "__main__" and sys.argv[1:2] == ["_child"]:
    child(sys.argv[2])
