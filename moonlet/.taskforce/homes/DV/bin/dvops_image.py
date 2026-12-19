"""DV-1845(LEADER-1100): DV 가 이미지(sfw)를 만드는 하나뿐인 길 — `python3 bin/dvops.py image <하위 명령>`. 절차는 image-gen 스킬.

  gen <내 ID> --recipe icon|poster|portrait "<설명>"… | --model photo|illust|moss|moss-fast "<장면>"…
      [-n 장수(icon 8, 그 밖 2)] [--size 이름|WxH] [--variant V] [--seed N] [--name 이름] [--dummy] [--test-root <work 아래 폴더>]
      [--test-no-claude] (--test-root 에서만: 캡션 claude 가 답을 못 할 때 흉내)
      — 디스패처 큐에 넣고 바로 끝난다. 티켓당 8장(장면 수 × -n, 실행이 나뉘어도 합쳐서). 같은 요청이면 넣은 작업을 알려 주기만 한다.
        지금 이 실행이 하고 있는 /DV 티켓이 아니면 거절. --test-root 는 시험(더미만, 운영 대기열·디스패처를 안 건드림)
  wait <내 ID> [초=0]   — 이 티켓의 작업이 모두 끝났나. 0 모두 done · 1 아직·시간 끝 · 3 실패·취소 있음(tf await 용, 다시 돌려도 같다)
  fetch <내 ID>         — 열리는 그림인지·노출 판별(NudeNet) 뒤 work/image/<ID>/<세트>/ 로 복사하고 검사·장부(gpu.db) 줄을 찍는다
"""
import argparse
import json
import os
import sqlite3
import subprocess
import sys
import time

DV = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HOME = os.path.expanduser("~")
IG, MK = f"{HOME}/workspace/image-gen", f"{HOME}/workspace/media-kit"


def full(tid):
    return tid if tid.startswith("moonlet.") else f"moonlet.{tid}"


def current_ticket(tid):
    """지금 이 실행(TF_RUN)이 doing 으로 잡은 /DV 티켓인가 — 남의 티켓 이름으로 8장을 더 쓰지 못하게."""
    p = subprocess.run(["tf", "show", full(tid)], cwd=DV, capture_output=True, text=True, timeout=60)
    try:
        t = json.loads(p.stdout)
    except ValueError:
        return False
    return (t.get("to_addr") == "/DV" and t.get("status") == "doing" and bool(os.environ.get("TF_RUN"))
            and t.get("run_id") == os.environ["TF_RUN"])


def call(q, root=None):
    # 캡션용 claude 가 이 실행의 세션 설정을 물려받지 않게(sdk/claude.py _env 와 같게) CLAUDE*·ANTHROPIC* 를 뺀다
    env = {k: v for k, v in os.environ.items()
           if not k.startswith(("CLAUDE", "ANTHROPIC", "TF_", "IMAGE_GEN", "MEDIA_GPU"))}
    env["PYTHONPATH"] = f"{IG}:{MK}"
    if root:
        env["IMAGE_GEN_DATA"] = root
        if q.pop("test_claude", None) is not None:   # 캡션 claude 가 답을 못 할 때(사용량 한도 등) 흉내
            env["MEDIA_KIT_CLAUDE"] = "/usr/bin/false"
    q["test_root"] = bool(root)
    os.makedirs(f"{DV}/work/image", exist_ok=True)
    q["lockdir"] = f"{DV}/work/image"
    p = subprocess.run([f"{IG}/.venv/bin/python", f"{DV}/bin/image_in.py"], input=json.dumps(q, ensure_ascii=False),
                       env=env, capture_output=True, text=True, timeout=1200)
    try:
        return json.loads(p.stdout.strip().splitlines()[-1])
    except (ValueError, IndexError):
        return {"error": f"안쪽 실패 rc={p.returncode} {p.stderr[-800:]}"}


def test_root(v):
    if not v:
        return None
    r = os.path.realpath(os.path.join(DV, v))
    if not r.startswith(os.path.realpath(f"{DV}/work") + os.sep):
        print("--test-root 는 DV 홈 work/ 아래만")
        sys.exit(2)
    return r


def gen(a):
    ap = argparse.ArgumentParser(prog="dvops image gen")
    ap.add_argument("ticket")
    ap.add_argument("scenes", nargs="+")
    ap.add_argument("--recipe")
    ap.add_argument("--model")
    ap.add_argument("-n", type=int)
    ap.add_argument("--size")
    ap.add_argument("--variant")
    ap.add_argument("--seed", type=int)
    ap.add_argument("--name", default="")
    ap.add_argument("--dummy", action="store_true")
    ap.add_argument("--test-root")
    ap.add_argument("--test-no-claude", action="store_true")
    o =ap.parse_intermixed_args(a)
    root = test_root(o.test_root)
    if root and not o.dummy:
        print("--test-root 는 --dummy 와만 쓴다")
        return 2
    if not current_ticket(o.ticket):
        print(f"거절: {full(o.ticket)} 는 지금 이 실행이 하고 있는 /DV 티켓이 아니다")
        return 2
    d = call({"cmd": "gen", "ticket": full(o.ticket), "recipe": o.recipe, "model": o.model, "size": o.size,
              "n": (8 if o.recipe == "icon" else 2) if o.n is None else o.n, "variant": o.variant, "seed": o.seed,
              "name": o.name or o.recipe or o.model or "", "scenes": o.scenes, "dummy": o.dummy,
              "test_claude": True if o.test_no_claude else None}, root)
    if "error" in d:
        print(f"안 넣음: {d['error']}")
        return 1
    print(("이미 넣은 같은 요청: " if d["again"] else "넣음: ") + json.dumps(d, ensure_ascii=False))
    return 0


def wait(tid, secs, root):
    end = time.time() + float(secs)
    while True:
        d = call({"cmd": "jobs", "ticket": full(tid)}, root)
        js = d.get("jobs", [])
        st = {j["status"] for j in js}
        if "error" in d or not js:
            print(d.get("error") or "이 티켓이 넣은 작업이 없다")
            return 3
        if not st & {"queued", "running"} or time.time() >= end:
            print(json.dumps(js, ensure_ascii=False, indent=1))
            return 1 if st & {"queued", "running"} else 0 if st == {"done"} else 3
        time.sleep(min(10, max(0.1, end - time.time())))


def ledger(job):
    c = sqlite3.connect(f"file:{HOME}/.local/share/media-gpu/gpu.db?mode=ro", uri=True)
    try:
        t = c.execute("SELECT cls, backend, status, dummy FROM tickets WHERE tool='image-gen' AND job=?", (job,)).fetchone()
        u = c.execute("SELECT part, backend, ROUND(SUM(seconds),1), ROUND(SUM(usd),4), source, MAX(pod_id) FROM usage "
                      "WHERE tool='image-gen' AND job=? GROUP BY part, backend, source", (job,)).fetchall()
    finally:
        c.close()
    print(f"  장부 표: {t} · usage: {u} · 합 ${sum(x[3] for x in u):.4f}")


def fetch(tid, root):
    d = call({"cmd": "fetch", "ticket": full(tid), "dest": f"{DV}/work/image/{full(tid).split('.')[-1]}"}, root)
    if "error" in d or not d["jobs"]:
        print(d.get("error") or "이 티켓이 넣은 작업이 없다")
        return 1
    rc = 0
    for j in d["jobs"]:
        ims = j.pop("images", [])
        print(json.dumps(j, ensure_ascii=False))
        for im in ims:
            print("  " + json.dumps(im, ensure_ascii=False))
        if not root:
            ledger(j["job"])
        bad = j.get("hidden") or j.get("note") or [i for i in ims if not i["opens"]] or j["status"] != "done"
        rc |= bool(bad)
        if j.get("hidden"):
            print("  노출로 걸린 장이 있어 옮기지 않았다 — 열거나 공유하지 말고 /Leader 에 알린다")
    return int(rc)


def main(a):
    if a[:1] == ["gen"] and len(a) > 2:
        return gen(a[1:])
    root = None
    if "--test-root" in a:
        i = a.index("--test-root")
        root, a = test_root(a[i + 1]), a[:i] + a[i + 2:]
    if a[:1] == ["wait"] and len(a) in (2, 3):
        return wait(a[1], a[2] if len(a) == 3 else 0, root)
    if a[:1] == ["fetch"] and len(a) == 2:
        return fetch(a[1], root)
    print(__doc__)
    return 2
