"""dvops_image.py 가 image-gen .venv 의 python 으로 부르는 안쪽(직접 부르지 않는다). 표준 입력 JSON 하나 → 표준 출력 JSON 하나.
한도(티켓당 8장)의 장부는 image-gen 대기열(.jobs.db)의 plan.extra.dv_ticket 이다 — 실행이 나뉘어도, 다시 불러도 같은 값을 센다."""
import fcntl
import hashlib
import json
import os
import shutil
import sys
from pathlib import Path

LIMIT = 8
# sfw 만: 화보·속옷 레시피(glamour·lingerie·lingerie-pose·pilates)와 nsfw 도구(shorts 의 lustify)는 넣지 않는다
RECIPES = ("icon", "poster", "portrait")
MODELS = ("photo", "illust", "moss", "moss-fast")
IG = os.path.expanduser("~/workspace/image-gen")
# 디스패처가 run-job 을 부를 명령을 sys.argv[0] 으로 적는다(media_kit.gpu.run_cmd) — 진짜 CLI 를 가리키게
sys.argv = [f"{IG}/.venv/bin/image-gen"]

import media_kit  # noqa: E402
from media_kit import gpu, jobs, moderation, store  # noqa: E402
from image_gen.tool import TOOL  # noqa: E402

media_kit.use(TOOL)


def stop(msg):
    print(json.dumps({"error": msg}, ensure_ascii=False))
    sys.exit(1)


def rows(ticket):
    with store.db() as c:
        return [dict(r) for r in c.execute(
            "SELECT * FROM jobs WHERE json_extract(plan,'$.extra.dv_ticket')=? ORDER BY rowid", (ticket,))]


def view(r):
    p = json.loads(r["plan"])
    return {"job": r["id"], "set": r["set_name"], "status": r["status"], "done": r["done"], "total": r["total"],
            "backend": p["backend"], "model": p["model"], "recipe": p["recipe"],
            "job_error": json.loads(r["error"])["error"] if r["error"] else None}


def gen(q):
    ticket, dummy = q["ticket"], bool(q["dummy"])
    if bool(q.get("recipe")) == bool(q.get("model")):
        stop("--recipe 와 --model 중 하나만 준다")
    if q.get("recipe") and q["recipe"] not in RECIPES:
        stop(f"DV 가 쓰지 않는 레시피: {q['recipe']} (가능: {', '.join(RECIPES)})")
    if q.get("model") and q["model"] not in MODELS:
        stop(f"DV 가 쓰지 않는 모델: {q['model']} (가능: {', '.join(MODELS)}, Ideogram 은 --recipe icon)")
    if not q["scenes"] or any(not s.strip() for s in q["scenes"]):
        stop("장면(설명)을 하나 이상 준다")
    n = int(q["n"])
    if n < 1:
        stop("-n 은 1 이상")
    want = n * len(q["scenes"])
    ident = {k: q.get(k) for k in ("recipe", "model", "variant", "size", "seed", "scenes")} | {"n": n, "dummy": dummy}
    key = hashlib.sha256(json.dumps(ident, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:16]
    root = store.root()
    root.mkdir(parents=True, exist_ok=True)
    with open(os.path.join(q["lockdir"], "gen.lock"), "a") as lk:
        fcntl.flock(lk, fcntl.LOCK_EX)
        mine = rows(ticket)
        for r in mine:   # 같은 요청은 다시 넣지 않는다(끊긴 실행이 다시 불러도)
            if json.loads(r["plan"])["extra"].get("dv_key") == key:
                return {"again": True, **view(r)}
        # 취소·실패한 것도 센다. 더미는 실제와 따로 센다
        used = sum(r["total"] for r in mine if (json.loads(r["plan"])["backend"] == "dummy") == dummy)
        if used + want > LIMIT:
            stop(f"티켓당 {LIMIT}장까지 — 이 티켓은 이미 {used}장, 이번 요청 {want}장({len(q['scenes'])}장면 × {n}). "
                 "더 필요하면 /Leader decision 으로 묻는다")
        if not q["test_root"] and not (gpu.enabled(TOOL.name) and store.worker_alive()):
            stop("GPU 디스패처가 멈춰 있어 넣지 않았다 — 직접 켜지 말고 /Leader 에 알린다")
        req = {"kind": "image", "mode": "new", "title": f"DV {ticket.split('.')[-1]} {q['name']}", "recipe": q.get("recipe"),
               "variant": q.get("variant"), "model": q.get("model"), "size": q.get("size"), "n": n, "scenes": q["scenes"],
               "seed": q.get("seed"), "backend": "dummy" if dummy else None}
        try:
            for s in q["scenes"]:   # 캡션으로 바뀌기 전 원래 설명도 금칙어를 본다
                TOOL.check_prompt(None, s)
            plan, _ = jobs.build_plan(req, cli=True)
        except jobs.ContractError as e:
            stop(f"{e.code}: {e.message}")
        except media_kit.GuardError as e:
            stop(f"guard_blocked: {e}")
        total = sum(sc["n"] for sc in plan["scenes"])
        if used + total > LIMIT:
            stop(f"티켓당 {LIMIT}장까지 — 계획이 {total}장")
        plan["extra"] = {**plan["extra"], "dv_ticket": ticket, "dv_key": key}
        r = jobs.enqueue(plan, None, track=None, requested_by=None)
    if q["test_root"]:
        jobs.run_inline(r["job"])
    return {"again": False, **next(view(x) for x in rows(ticket) if x["id"] == r["job"]), "used": used + total}


def fetch(q):
    from PIL import Image

    out = []
    for r in rows(q["ticket"]):
        v = view(r)
        src, dst = store.root() / r["set_name"], Path(q["dest"]) / r["set_name"]
        if not src.is_dir():
            out.append({**v, "note": "세트 폴더 없음"})
            continue
        meta = store.read_meta(src) or {}
        imgs, hidden = [], []
        for im in meta.get("images", []):
            f = src / im["file"]
            try:
                with Image.open(f) as p:
                    p.load()
                    size = list(p.size)
            except OSError as e:
                imgs.append({"file": im["file"], "opens": False, "why": str(e)})
                continue
            hit = moderation.check(f) if moderation.available() else {"class": "판별기 없음", "score": None}
            if hit:
                hidden.append({"file": im["file"], "class": hit["class"], "score": hit["score"]})
            chk = src / "icons" / f.stem / "check.json"
            imgs.append({"file": im["file"], "opens": True, "size": size, "bytes": f.stat().st_size, "hidden": bool(hit),
                         "check": json.loads(chk.read_text()) if chk.is_file() else None})
        if not hidden:   # 하나라도 노출로 걸리면 시트·비교 페이지에도 들어 있으니 아무것도 옮기지 않는다
            shutil.copytree(src, dst, dirs_exist_ok=True, ignore=shutil.ignore_patterns(".*"))
        out.append({**v, "hidden": hidden, "copied": None if hidden else str(dst), "images": imgs})
    return {"jobs": out}


q = json.load(sys.stdin)
print(json.dumps({"gen": gen, "fetch": fetch, "jobs": lambda q: {"jobs": [view(r) for r in rows(q["ticket"])]}}[q["cmd"]](q),
                 ensure_ascii=False))
