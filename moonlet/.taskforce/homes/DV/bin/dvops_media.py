"""DV-1710(LEADER-1050, 설계 AR-55 1단계): 미디어 도구 RunPod GraphQL 대체 경로 작업용 고정 명령.

`python3 bin/dvops.py media <하위 명령>`으로 부른다. RunPod 키는 값을 찍지 않고 자식 환경 변수로만 넘긴다
(비밀 저장소 ~/.secrets 의 RUNPOD_API_KEY, 없으면 도구들이 쓰는 ~/.runpodkey).
  probe <out_dir>        — 읽기만(돈 안 씀): REST GET /v1/pods 응답 모양·REST OpenAPI·GraphQL 입력 타입(introspection)·
                           없는 호스트(DNS 오류) 예외 모양을 out_dir 에 저장하고 요약을 찍는다
  active                 — 합치기 전 확인: image-gen·shorts `jobs --status active` 수, 두 pod.env, 계정 Pod 수. 0 모두 비어 있음 · 1 아님
  wait-idle [초=601200]  — active 가 0 이 될 때까지 5분마다 봄(tf await 용). 0 됨 · 1 시간 끝
  pytest <wt|main> [인자...] — media-kit .venv 의 pytest 로 media-kit tests(wt = 내 worktree work/media/wt/media-kit)
  pytest <ig|ig-main> [인자...] — 같은 pytest 로 image-gen tests(ig = worktree, DV-1734)
  pytest <sf|sf-main> [인자...] — 같은 pytest 로 shorts-factory tests(DV-1876)
  wt-venv                — worktree 의 image-gen·shorts-factory 에 .venv → 실제 .venv symlink(pod.sh 시험용)
  pod-status <image-gen|shorts> [--graphql] — 그 도구의 scripts/pod.sh status(키는 환경으로). --graphql 이면 MEDIA_GPU_FORCE_GRAPHQL=1
  live <ID>              — 실제 한 번(돈 씀, $0.2 상한): MEDIA_GPU_FORCE_GRAPHQL=1 로 image-gen Pod 만들기(Secure 4090)
                           → SSH 정보 → pod.sh status(고아 `!`) → pod.env 쓰고 status(`*`) → pod.sh down → 계정 Pod 0개.
                           무엇이 실패해도 마지막에 그 Pod 를 지운다. 결과는 work/media/<ID>-live.json
DV-1733(AR-55 3단계, 공용 GPU 디스패처):
  gpu <인자...>          — python -m media_kit.gpu <인자>(main 레포, media-kit .venv). status --json · drain · resume 등
  tool <image-gen|shorts> <인자...> [--stdin 파일]  — 도구 CLI(키는 환경으로). submit 은 --stdin 으로 요청 JSON
  sls-endpoint <create|show|delete> — Serverless 템플릿·엔드포인트(worker-comfyui 5.10.0, 볼륨 xazolcsm19, 4090·max1·min0·
                           idle5·FlashBoot·실행 900초). 만들기는 돈이 안 든다(min 0). 값은 work/media/sls-endpoint.json
  switch <on|off>        — 전환·되돌리기(설계 10절). on: 두 도구 active 0 확인 → 스위치 파일 → 도구 worker 해제 → 디스패처 등록.
                           off: drain → 스위치 지움 → 디스패처 해제 → resume → 도구 worker 다시 등록
  services               — launchd 세 라벨(디스패처·두 도구 worker)이 떠 있나
  ledger [시각]          — gpu.db usage 줄(그 시각 epoch 뒤)과 tickets 요약
  deploy <ID> <태그> <브랜치> <레포...> [--line 줄] · undo-line <줄> — DV-2233 GPU 큐 편입 단계 합치기(bin/dvops_gpu_deploy.py)
  gate-live <ID> · gate-live-wait <ID> [초] — DV-2234 Pod 문턱 확인(같은 파일 머리말)
  orphan-delete <pod_id> — 우리 이름인데 두 pod.env 에 없는 Pod 하나를 바로 지움(승인 티켓에서만, 디스패처 고아 규칙과 같음)
  video-live · train-live <ID> (·-wait) — DV-2235 영상 · DV-2236 LoRA 학습 실제 확인(bin/dvops_video_live.py·dvops_train_live.py)
  verify-wait [초] [out] — DV-1750: 첫 잔액 대조(balance_check)가 생기고, REST 가 DNS 로 풀려 pod-list·user 가 REST 로
                           되거나(GraphQL 로 안 넘어감) 2026-12-08 이 지날 때까지 10분마다(tf await 용). 값은 out
                           (기본 work/media/dv1750-verify.json)에 쌓음. 0 둘 다 끝 · 1 시간 끝
"""
import json
import os
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request

HOME = os.path.expanduser("~")
DV = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MK = f"{HOME}/workspace/media-kit"
IG = f"{HOME}/workspace/image-gen"
SF = f"{HOME}/workspace/shorts-factory"
APP = f"{HOME}/srv/moonlet/app"
REST = "https://rest.runpod.io/v1"
GQL = "https://api.runpod.io/graphql"
STATES = {"image-gen": f"{HOME}/.config/image-gen/pod.env", "shorts": f"{HOME}/.config/shorts-factory/pod.env"}


def _key():
    """(값, 출처 이름). 값은 찍지 않는다."""
    try:
        sys.path.insert(0, f"{APP}/server")
        from moonlet_server import secret_store
        v = secret_store.get("RUNPOD_API_KEY")
        if v:
            return v.strip(), "vault:RUNPOD_API_KEY"
    except Exception:
        pass
    with open(f"{HOME}/.runpodkey") as f:
        return f.read().strip(), "~/.runpodkey"


def _env(**extra):
    k, _ = _key()
    e = dict(os.environ, RUNPOD_API_KEY=k)
    e.update(extra)
    return e


def _http(method, url, body=None, key=None, timeout=20):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, method=method,
                                 headers={"Content-Type": "application/json", "User-Agent": "media-kit/0.1"})
    if key:
        req.add_header("Authorization", f"Bearer {key}")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", "replace")
    except (urllib.error.URLError, OSError) as e:
        return None, f"{type(e).__name__}: {getattr(e, 'reason', e)!r}"


def _shape(v, depth=0):
    if depth > 4:
        return "…"
    if isinstance(v, dict):
        return {k: _shape(x, depth + 1) for k, x in v.items()}
    if isinstance(v, list):
        return [_shape(v[0], depth + 1)] if v else []
    return type(v).__name__


def probe(out_dir):
    os.makedirs(out_dir, exist_ok=True)
    key, src = _key()
    print(f"키 출처: {src}")
    st, body = _http("GET", f"{REST}/pods", key=key)
    print(f"REST GET /pods → {st}")
    try:
        d = json.loads(body)
        json.dump(_shape(d), open(f"{out_dir}/rest-pods-shape.json", "w"), ensure_ascii=False, indent=1)
        print(f"  Pod {len(d) if isinstance(d, list) else '?'}개, 모양 → rest-pods-shape.json")
    except json.JSONDecodeError:
        print(f"  본문 앞부분: {body[:200]!r}")
    st, body = _http("GET", f"{REST}/openapi.json")
    print(f"REST GET /openapi.json → {st} ({len(body)} B)")
    if st == 200:
        open(f"{out_dir}/rest-openapi.json", "w").write(body)
    q = """query { %s }""" % " ".join(
        f'{a}: __type(name: "{n}") {{ name inputFields {{ name type {{ name kind ofType {{ name kind ofType {{ name }} }} }} }} '
        f'fields {{ name args {{ name type {{ name kind ofType {{ name }} }} }} type {{ name kind ofType {{ name }} }} }} }}'
        for a, n in [("a", "PodFindAndDeployOnDemandInput"), ("b", "PodTerminateInput"), ("c", "PodFilter"),
                     ("d", "Mutation"), ("e", "Query"), ("f", "Pod"), ("g", "PodRuntime"), ("h", "Port"), ("i", "User")])
    st, body = _http("POST", GQL, {"query": q}, key=key)
    print(f"GraphQL introspection → {st} ({len(body)} B)")
    open(f"{out_dir}/gql-types.json", "w").write(body)
    st, body = _http("POST", GQL, {"query": "query { myself { clientBalance currentSpendPerHr pods { id name desiredStatus costPerHr } } }"}, key=key)
    print(f"GraphQL myself → {st}")
    try:
        d = json.loads(body)
        print(f"  모양: {json.dumps(_shape(d), ensure_ascii=False)}")
        pods = (((d.get('data') or {}).get('myself') or {}).get('pods')) or []
        print(f"  Pod {len(pods)}개")
    except json.JSONDecodeError:
        print(f"  본문 앞부분: {body[:200]!r}")
    for args in (["pod", "list"], ["user"], ["ssh", "info", "zzzzzzzz"], ["pod", "delete", "zzzzzzzz"], ["version"]):
        p = subprocess.run(["runpodctl", *args], env=_env(), capture_output=True, text=True, timeout=60)
        print(f"runpodctl {' '.join(args)} → rc={p.returncode} out={p.stdout[:300]!r} err={p.stderr[:300]!r}")
    st, body = _http("GET", "https://no-such-host.invalid/v1/pods", key=None, timeout=5)
    print(f"DNS 오류 모양 → {st} {body}")
    st, body = _http("GET", "http://127.0.0.1:9/v1/pods", key=None, timeout=5)
    print(f"연결 거절 모양 → {st} {body}")
    return 0


GQL_CHECKS = {
    # 문서에 일부러 없는 칸(zzzBogus)을 하나 넣는다 — GraphQL 은 문서 전체를 검사한 뒤에만 실행하므로 아무것도 돌지 않고,
    # 오류가 zzzBogus 하나뿐이면 나머지 인자·필드 이름이 맞다는 뜻이다(introspection 이 꺼져 있어서).
    "create": 'mutation { podFindAndDeployOnDemand(input: {cloudType: SECURE, gpuCount: 1, volumeInGb: 40, containerDiskInGb: 30, '
              'gpuTypeId: "x", name: "x", templateId: "x", ports: "22/tcp", supportPublicIp: true, minCudaVersion: "12.8", '
              'volumeMountPath: "/workspace", zzzBogus: 1}) { id name costPerHr desiredStatus imageName machine { gpuDisplayName } } }',
    "create-allowed": 'mutation { podFindAndDeployOnDemand(input: {gpuTypeId: "x", allowedCudaVersions: ["12.8"], zzzBogus: 1}) { id } }',
    "terminate": 'mutation { podTerminate(input: {podId: "x", zzzBogus: 1}) }',
    "pod": 'query { pod(input: {podId: "x"}) { id name desiredStatus costPerHr runtime { uptimeInSeconds ports { ip isIpPublic privatePort publicPort type } } '
           'machine { gpuDisplayName } zzzBogus } }',
    "list": 'query { myself { clientBalance currentSpendPerHr pods { id name desiredStatus costPerHr machine { gpuDisplayName } '
            'runtime { ports { ip isIpPublic privatePort publicPort type } } zzzBogus } } }',
    "pod-missing": 'query { pod(input: {podId: "zzzzzzzz"}) { id desiredStatus } }',
    "terminate-missing": 'mutation { podTerminate(input: {podId: "zzzzzzzz"}) }',
}


GQL_VAR_CHECKS = {
    # runpod.py 가 실제로 보내는 꼴(변수 사용) — 변수 값에 없는 칸을 넣으면 변수 검사에서 멈춰 실행되지 않는다.
    "v-create": ("mutation($input: PodFindAndDeployOnDemandInput!) { podFindAndDeployOnDemand(input: $input) "
                 "{ id name desiredStatus costPerHr machine { gpuDisplayName } } }",
                 {"input": {"name": "x", "templateId": "x", "gpuTypeId": "x", "cloudType": "SECURE", "gpuCount": 1,
                            "minCudaVersion": "12.8", "ports": "22/tcp", "containerDiskInGb": 30, "volumeInGb": 40,
                            "volumeMountPath": "/workspace", "supportPublicIp": False, "zzzBogus": 1}}),
    "v-terminate": ("mutation($input: PodTerminateInput!) { podTerminate(input: $input) }", {"input": {"podId": "x", "zzzBogus": 1}}),
    "v-pod": ("query($input: PodFilter!) { pod(input: $input) { id runtime { ports { ip isIpPublic privatePort publicPort type } } } }",
              {"input": {"podId": "x", "zzzBogus": 1}}),
}


def probe_gql(names):
    key, _ = _key()
    for name in names or GQL_CHECKS:
        if name in GQL_VAR_CHECKS:
            q, v = GQL_VAR_CHECKS[name]
            st, body = _http("POST", GQL, {"query": q, "variables": v}, key=key)
        else:
            st, body = _http("POST", GQL, {"query": GQL_CHECKS[name]}, key=key)
        try:
            d = json.loads(body)
            errs = [e.get("message") for e in d.get("errors") or []]
            print(f"{name} → {st} data={json.dumps(d.get('data'))[:200]} errors={json.dumps(errs, ensure_ascii=False)}")
        except json.JSONDecodeError:
            print(f"{name} → {st} {body[:300]!r}")
    return 0


def active():
    bad = 0
    for name, exe in [("image-gen", f"{IG}/.venv/bin/image-gen"), ("shorts", f"{SF}/.venv/bin/shorts")]:
        p = subprocess.run([exe, "jobs", "--json", "--status", "active"], capture_output=True, text=True, timeout=60)
        try:
            jobs = json.loads(p.stdout).get("jobs", [])
        except json.JSONDecodeError:
            print(f"{name}: jobs 출력을 못 읽음 rc={p.returncode} {p.stderr[-300:]}")
            bad = 1
            continue
        print(f"{name}: active {len(jobs)}건 " + " ".join(f"{j.get('id')}:{j.get('status')}" for j in jobs))
        bad |= bool(jobs)
    for name, path in STATES.items():
        has = os.path.exists(path)
        print(f"{name} pod.env: {'있음' if has else '없음'}")
        bad |= has
    key, _ = _key()
    st, body = _http("POST", GQL, {"query": "query { myself { pods { id name desiredStatus } } }"}, key=key)
    try:
        pods = json.loads(body)["data"]["myself"]["pods"]
        print(f"계정 Pod {len(pods)}개 " + " ".join(f"{p['id']}:{p['name']}:{p['desiredStatus']}" for p in pods))
        bad |= bool(pods)
    except Exception:
        print(f"계정 Pod 목록 실패 {st} {body[:200]!r}")
        bad = 1
    print("합쳐도 됨" if not bad else "아직 — 기다린다")
    return 1 if bad else 0


WT = f"{DV}/work/media/wt"


def wait_idle(secs):
    """active 가 0(합쳐도 됨)이 될 때까지 5분마다 본다(tf await 용). 0 됨 · 1 시간 끝."""
    end = time.time() + int(secs)
    while True:
        import contextlib
        import io
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = active()
        if rc == 0:
            print(buf.getvalue(), end="")
            return 0
        if time.time() + 300 > end:
            print(buf.getvalue(), end="")
            return 1
        time.sleep(300)


def pytest(args):
    """pytest <wt|main> [인자...] — wt 는 내 worktree(work/media/wt/media-kit), main 은 ~/workspace/media-kit."""
    if args[:1] in (["ig"], ["ig-main"]):   # DV-1734: image-gen tests(media-kit .venv, media-kit 은 같은 쪽 것)
        wt = args[0] == "ig"
        root = f"{WT}/image-gen" if wt else IG
        env = dict(os.environ, PYTHONPATH=f"{root}:{WT + '/media-kit' if wt else MK}")
        return subprocess.run([f"{MK}/.venv/bin/pytest", "-q", *(args[1:] or ["tests"])], cwd=root, env=env).returncode
    if args[:1] in (["sf"], ["sf-main"]):   # DV-1876: shorts-factory tests(같은 방식)
        wt = args[0] == "sf"
        root = f"{WT}/shorts-factory" if wt else SF
        # DV-2235: comfy 백엔드 시험은 requests·comfy_remote 가 필요하다 — shorts .venv(같은 3.12)의 패키지를 뒤에 붙인다
        extra = f"{HOME}/workspace/comfy-remote:{SF}/.venv/lib/python3.12/site-packages"
        env = dict(os.environ, PYTHONPATH=f"{root}:{WT + '/media-kit' if wt else MK}:{extra}")
        return subprocess.run([f"{MK}/.venv/bin/pytest", "-q", *(args[1:] or ["tests"])], cwd=root, env=env).returncode
    root = f"{WT}/media-kit" if args[:1] == ["wt"] else MK
    rest = args[1:] if args[:1] in (["wt"], ["main"]) else args
    env = dict(os.environ, PYTHONPATH=root)
    return subprocess.run([f"{MK}/.venv/bin/pytest", "-q", *(rest or ["tests"])], cwd=root, env=env).returncode


def wt_venv():
    """worktree 의 두 도구 폴더에 .venv → 실제 .venv symlink(pod.sh 가 $HERE/../.venv/bin/python 을 부른다). 있으면 그대로."""
    for tool, real in (("image-gen", IG), ("shorts-factory", SF)):
        link = f"{WT}/{tool}/.venv"
        if not os.path.lexists(link):
            os.symlink(f"{real}/.venv", link)
        print(f"{link} → {os.readlink(link)}")
    return 0


def pod_status(tool, graphql=False):
    root = IG if tool == "image-gen" else SF
    extra = {"MEDIA_GPU_FORCE_GRAPHQL": "1"} if graphql else {}
    p = subprocess.run(["bash", f"{root}/scripts/pod.sh", "status"], env=_env(**extra), capture_output=True, text=True, timeout=120)
    print(p.stdout + p.stderr, end="")
    return p.returncode


def _kit(env, *args, timeout=120):
    """media-kit 의 runpod 명령(image-gen .venv — pod.sh 와 같은 python)."""
    p = subprocess.run([f"{IG}/.venv/bin/python", "-m", "media_kit.runpod", *args], env=env,
                       capture_output=True, text=True, timeout=timeout)
    return p.returncode, p.stdout.strip(), p.stderr.strip()


def orphan_delete(pod_id):
    """디스패처 고아 점검과 같은 규칙(우리 이름 · 두 pod.env 에 없음)인 Pod 하나를 15분 기다리지 않고 지운다(DV-2236:
    pod.sh up 이 SSH 를 못 받고 끝나 Pod 가 상태 파일 없이 남음)."""
    if not _may_write():
        print("거절: 승인 티켓(TOOL_WRITE)에서만")
        return 2
    env = _env()
    rc, so, se = _kit(env, "pod-list")
    try:
        pods = {p.get("id"): p.get("name") or "" for p in json.loads(so)}
    except ValueError:
        print(f"Pod 목록을 못 읽음: {(so + se)[-300:]}")
        return 1
    name = pods.get(pod_id)
    known = set()
    for st in STATES.values():
        if os.path.exists(st):
            known |= {ln.split("=", 1)[1].strip() for ln in open(st) if ln.startswith("POD_ID=")}
    if name is None or pod_id in known or not (name == "image-gen" or name.startswith("shorts-factory")):
        print(f"거절: 고아가 아님(이름 {name!r}, 상태 파일에 있음 {pod_id in known})")
        return 1
    rc, so, se = _kit(env, "pod-delete", pod_id)
    print(f"pod-delete {pod_id}({name}) rc {rc} {so[-200:]}")
    return 0 if rc == 0 else 1


def live(tid, gpu="NVIDIA GeForce RTX 4090"):
    if not _may_write():   # Pod 를 직접 켠다(DV-1845: DV 는 디스패처 큐로만)
        print(f"거절: Pod 를 직접 켜는 일은 승인 티켓({', '.join(TOOL_WRITE)})에서만")
        return 2
    os.makedirs(f"{DV}/work/media", exist_ok=True)
    out = {"ticket": tid, "steps": []}
    env = _env(MEDIA_GPU_FORCE_GRAPHQL="1")
    state = STATES["image-gen"]
    if os.path.exists(state):
        print("image-gen pod.env 가 이미 있다 — 운영 Pod 가 떠 있을 수 있어 멈춤")
        return 1

    def step(name, rc, so, se=""):
        out["steps"].append({"step": name, "rc": rc, "out": so[-1500:], "err": se[-800:]})
        print(f"== {name} rc={rc}\n{so}\n{se}".rstrip())

    rc, so, se = _kit(env, "user")
    step("user(전)", rc, so, se)
    try:
        out["balance_before"] = json.loads(so).get("clientBalance")
    except json.JSONDecodeError:
        pass
    t0 = time.time()
    rc, so, se = _kit(env, "pod-create", "--name", "image-gen", "--template-id", "cw3nka7d08",
                      "--gpu-id", gpu, "--cloud-type", "SECURE", "--min-cuda-version", "12.8",
                      "--ports", "22/tcp", "--container-disk-in-gb", "30", "--volume-in-gb", "40")
    step("pod-create", rc, so, se)
    pod_id = None
    try:
        made = json.loads(so)
        pod_id = made.get("id")
        out["cost_per_hr"] = made.get("costPerHr")
        out["via_create"] = made.get("via")
    except json.JSONDecodeError:
        pass
    ok = False
    try:
        if not pod_id:
            return 1
        ssh = None
        for _ in range(24):  # 최대 6분
            rc, so, se = _kit(env, "pod-ssh", pod_id)
            if rc == 0:
                ssh = json.loads(so)
                break
            time.sleep(15)
        step("pod-ssh", 0 if ssh else 1, json.dumps(ssh) if ssh else so, se)
        p = subprocess.run(["bash", f"{IG}/scripts/pod.sh", "status"], env=env, capture_output=True, text=True, timeout=120)
        step("status(상태 파일 없음 → 고아 !)", p.returncode, p.stdout, p.stderr)
        out["orphan_marked"] = any(l.startswith("! ") and pod_id in l for l in p.stdout.splitlines())
        os.makedirs(os.path.dirname(state), exist_ok=True)
        with open(state, "w") as f:
            f.write(f"POD_ID={pod_id}\nPOD_IP={(ssh or {}).get('ip', '')}\nPOD_PORT={(ssh or {}).get('port', '')}\n")
        p = subprocess.run(["bash", f"{IG}/scripts/pod.sh", "status"], env=env, capture_output=True, text=True, timeout=120)
        step("status(상태 파일 있음 → *)", p.returncode, p.stdout, p.stderr)
        out["mine_marked"] = any(l.startswith("* ") and pod_id in l for l in p.stdout.splitlines())
        p = subprocess.run(["bash", f"{IG}/scripts/pod.sh", "down"], env=env, capture_output=True, text=True, timeout=300)
        step("pod.sh down", p.returncode, p.stdout, p.stderr)
        out["down_rc"] = p.returncode
        out["state_removed"] = not os.path.exists(state)
        ok = p.returncode == 0
    finally:
        if pod_id:
            rc, so, se = _kit(env, "pod-list")
            still = rc != 0 or pod_id in so
            if still:  # 안전망: 무엇이 실패했든 지운다
                rc2, so2, se2 = _kit(env, "pod-delete", pod_id)
                step("안전망 pod-delete", rc2, so2, se2)
                ok = False
            out["seconds"] = round(time.time() - t0)
            rc, so, se = _kit(env, "pod-list")
            step("pod-list(끝)", rc, so, se)
            try:
                out["pods_after"] = len(json.loads(so))
            except json.JSONDecodeError:
                out["pods_after"] = None
        rc, so, se = _kit(env, "user")
        step("user(뒤)", rc, so, se)
        try:
            out["balance_after"] = json.loads(so).get("clientBalance")
        except json.JSONDecodeError:
            pass
        if out.get("cost_per_hr") and out.get("seconds"):
            out["est_usd"] = round(out["cost_per_hr"] * out["seconds"] / 3600, 4)
        json.dump(out, open(f"{DV}/work/media/{tid}-live.json", "w"), ensure_ascii=False, indent=1)
        print(json.dumps({k: v for k, v in out.items() if k != "steps"}, ensure_ascii=False))
    return 0 if ok and out.get("pods_after") == 0 else 1


TOOLS = {"image-gen": (f"{IG}/.venv/bin/image-gen", "com.stella.image-gen-worker"),
         "shorts": (f"{SF}/.venv/bin/shorts", "com.stella.shorts-factory-worker")}
GPU_LABEL = "com.stella.media-gpu"
SLS_FILE = f"{DV}/work/media/sls-endpoint.json"


def gpu(args):
    env = _env(PYTHONPATH=MK)
    return subprocess.run([f"{MK}/.venv/bin/python", "-m", "media_kit.gpu", *args], cwd=MK, env=env).returncode


TOOL_READ = ("capabilities", "jobs", "show", "sets", "set", "file", "recipes", "models", "ls")
# 만들기·지우기·Pod(그 밖의 명령)는 승인 근거가 있는 이 티켓을 하는 실행만. DV 의 생성은 `dvops.py image`(8장·sfw, DV-1845)
TOOL_WRITE = {}   # {"<티켓 ID>": "<승인 근거>"} — DV-2236(4단계 실제 LoRA 학습, 장부 $0.262)이 끝나 비움


def _may_write():
    import dvops_image

    return any(dvops_image.current_ticket(t) for t in TOOL_WRITE)


def tool(name, args):
    if (not args or args[0] not in TOOL_READ) and not _may_write():
        print(f"거절: `{' '.join(args[:1])}`는 승인 티켓({', '.join(TOOL_WRITE)})에서만 — 읽기는 {', '.join(TOOL_READ)}, "
              "그림 만들기는 `python3 bin/dvops.py image`(image-gen 스킬)")
        return 2
    stdin = None
    if "--stdin" in args:
        i = args.index("--stdin")
        stdin = open(args[i + 1]).read()
        args = args[:i] + args[i + 2:]
    p = subprocess.run([TOOLS[name][0], *args], input=stdin, env=_env(), capture_output=True, text=True, timeout=3600)
    print(p.stdout, end="")
    print(p.stderr[-3000:], end="", file=sys.stderr)
    return p.returncode


def _gql(q):
    key, _ = _key()
    st, body = _http("POST", GQL, {"query": q}, key=key, timeout=60)
    try:
        d = json.loads(body)
    except json.JSONDecodeError:
        return st, None, [body[:300]]
    return st, d.get("data"), [e.get("message") for e in d.get("errors") or []]


def sls_endpoint(op):
    os.makedirs(os.path.dirname(SLS_FILE), exist_ok=True)
    have = json.load(open(SLS_FILE)) if os.path.exists(SLS_FILE) else {}
    if op == "show":
        st, data, errs = _gql("query { myself { endpoints { id name templateId workersMax workersMin idleTimeout "
                              "networkVolumeId locations } networkVolumes { id name size dataCenterId } } }")
        print(json.dumps({"saved": have, "account": data, "errors": errs}, ensure_ascii=False, indent=1))
        return 0 if not errs else 1
    if op == "create":
        if have.get("endpoint_id"):
            print(f"이미 있음: {have}")
            return 0
        st, data, errs = _gql('mutation { saveTemplate(input: { name: "media-gpu-worker-comfyui-5.10.0", '
                              'imageName: "runpod/worker-comfyui:5.10.0-base", dockerArgs: "", containerDiskInGb: 20, '
                              'volumeInGb: 0, ports: "", env: [], isServerless: true, containerRegistryAuthId: "", '
                              'startSsh: false, isPublic: false, readme: "" }) { id name imageName } }')
        tpl = (data or {}).get("saveTemplate") or {}
        print(f"템플릿 → {st} {tpl} {errs}")
        if not tpl.get("id"):
            return 1
        have["template_id"] = tpl["id"]
        json.dump(have, open(SLS_FILE, "w"), indent=1)
        st, data, errs = _gql('mutation { saveEndpoint(input: { name: "media-gpu-sls-ideogram", templateId: "%s", '
                              'gpuIds: "ADA_24", networkVolumeId: "xazolcsm19", locations: "EU-RO-1", idleTimeout: 5, '
                              'scalerType: "QUEUE_DELAY", scalerValue: 4, workersMin: 0, workersMax: 1, gpuCount: 1, '
                              'flashBootType: FLASHBOOT, executionTimeoutMs: 900000 }) { id name workersMax workersMin '
                              'idleTimeout } }' % tpl["id"])
        ep = (data or {}).get("saveEndpoint") or {}
        print(f"엔드포인트 → {st} {ep} {errs}")
        if not ep.get("id"):
            return 1
        have["endpoint_id"] = ep["id"]
        json.dump(have, open(SLS_FILE, "w"), indent=1)
        return 0
    if op == "delete":
        rc = 0
        if have.get("endpoint_id"):
            st, data, errs = _gql('mutation { deleteEndpoint(id: "%s") }' % have["endpoint_id"])
            print(f"엔드포인트 지우기 → {st} {data} {errs}")
            rc |= bool(errs)
        if have.get("template_id") and not rc:
            st, data, errs = _gql('mutation { deleteTemplate(templateName: "media-gpu-worker-comfyui-5.10.0") }')
            print(f"템플릿 지우기 → {st} {data} {errs}")
        return int(rc)
    print(__doc__)
    return 2


def services():
    for label in (GPU_LABEL, TOOLS["image-gen"][1], TOOLS["shorts"][1]):
        p = subprocess.run(["launchctl", "print", f"gui/{os.getuid()}/{label}"], capture_output=True, text=True)
        state = next((l.strip() for l in p.stdout.splitlines() if l.strip().startswith("state =")), "")
        pid = next((l.strip() for l in p.stdout.splitlines() if l.strip().startswith("pid =")), "")
        print(f"{label}: {'등록됨 ' + state + ' ' + pid if p.returncode == 0 else '없음'}")
    print(f"스위치 ~/.config/media-gpu/enabled: "
          f"{open(os.path.expanduser('~/.config/media-gpu/enabled')).read().split() if os.path.exists(os.path.expanduser('~/.config/media-gpu/enabled')) else '없음'}")
    return 0


def _pid():
    p = subprocess.run(["launchctl", "print", f"gui/{os.getuid()}/{GPU_LABEL}"], capture_output=True, text=True)
    return next((int(l.split("=")[1]) for l in p.stdout.splitlines() if l.strip().startswith("pid =")), None)


def gpu_fd(out=None):
    from collections import Counter

    pid = _pid()
    lines = [f"{time.strftime('%Y-%m-%d %H:%M:%S')} 디스패처 pid {pid}"]
    kids = subprocess.run(["pgrep", "-P", str(pid)], capture_output=True, text=True).stdout.split() if pid else []
    for p in [str(pid), *kids] if pid else []:
        r = subprocess.run(["lsof", "-n", "-P", "-p", p], capture_output=True, text=True).stdout.splitlines()[1:]
        fds = [l for l in r if len(l.split()) > 3 and l.split()[3][:1].isdigit()]
        c = Counter(l.split()[-1].rsplit("/", 1)[-1] for l in fds)
        ps = subprocess.run(["ps", "-o", "lstart=,args=", "-p", p], capture_output=True, text=True).stdout.strip()
        lines.append(f"pid {p} 열린 fd {len(fds)}개 · {ps[:160]}")
        lines += [f"    {n} {k}" for k, n in c.most_common(8)]
    hb = os.path.expanduser("~/.local/share/media-gpu/dispatcher.json")
    if os.path.exists(hb):
        lines.append(f"heartbeat {open(hb).read()} (수정 {time.strftime('%m-%d %H:%M:%S', time.localtime(os.path.getmtime(hb)))})")
    logp = os.path.expanduser("~/Library/Logs/media-gpu.log")
    log = open(logp, errors="replace").read().splitlines()
    bad = [l for l in log if "한 바퀴 실패" in l]
    lines.append(f"로그 '한 바퀴 실패' {len(bad)}줄")
    lines += ["  " + l[:200] for l in ([*bad[:1], "  ...", *bad[-1:]] if bad else [])]
    lines += ["로그 꼬리(실패 줄 뺌):"] + ["  " + l[:200] for l in [l for l in log if "한 바퀴 실패" not in l][-8:]]
    txt = "\n".join(lines)
    print(txt)
    if out:
        with open(out, "a") as f:
            f.write(txt + "\n\n")
    return 0


def gpu_fd_loop(secs, every, out):
    """gpu-fd-loop <초> <간격 초> <파일> — 간격마다 한 줄(JSON): 디스패처·agent 별 [pid, 열린 fd, DB 파일(-wal·-shm 포함)],
    그 사이 heartbeat 가 밀린 최대 초, 로그의 실패 줄 수. 끝나면 표를 찍는다(tf await 용, DV-1839·DV-1840)."""
    end, hb_max = time.time() + float(secs), 0.0
    hb = f"{HOME}/.local/share/media-gpu/dispatcher.json"
    rows = []
    while True:
        pid = _pid()
        kids = subprocess.run(["pgrep", "-P", str(pid)], capture_output=True, text=True).stdout.split() if pid else []
        procs = []
        for p in [str(pid), *kids] if pid else []:
            r = subprocess.run(["lsof", "-n", "-P", "-p", p], capture_output=True, text=True).stdout.splitlines()[1:]
            fds = [l for l in r if len(l.split()) > 3 and l.split()[3][:1].isdigit()]
            procs.append([int(p), len(fds), sum(1 for l in fds if ".db" in l.split()[-1])])
        fails = open(os.path.expanduser("~/Library/Logs/media-gpu.log"), errors="replace").read().count("한 바퀴 실패")
        row = {"at": time.strftime("%m-%d %H:%M:%S"), "procs": procs, "hb_max_s": round(hb_max, 1), "fail_lines": fails}
        rows.append(row)
        with open(out, "a") as f:
            f.write(json.dumps(row) + "\n")
        hb_max, nxt = 0.0, time.time() + float(every)
        if nxt > end + 1:
            break
        while time.time() < nxt:
            try:
                hb_max = max(hb_max, time.time() - float(json.load(open(hb))["alive_at"]))
            except (OSError, ValueError, KeyError):
                pass
            time.sleep(min(5, max(0.1, nxt - time.time())))
    print("시각 | 디스패처·agent [pid, fd, DB 파일] | 앞 줄부터 heartbeat 최대 밀림 | 로그 실패 줄")
    for r in rows:
        print(f"{r['at']} | {r['procs']} | {r['hb_max_s']}s | {r['fail_lines']}")
    return 0


def _fd_row(prev_hb):
    """디스패처와 그 아이들(gpu-agent·run-job)을 한 번 잰 줄. fd·gpu.db 계열·.jobs.db 계열 수(-wal·-shm 포함)."""
    pid, procs, jobs = _pid(), {}, 0
    kids = subprocess.run(["pgrep", "-P", str(pid)], capture_output=True, text=True).stdout.split() if pid else []
    for p in [str(pid), *kids] if pid else []:
        args = subprocess.run(["ps", "-o", "args=", "-p", p], capture_output=True, text=True).stdout
        if p != str(pid) and "gpu-agent" not in args:
            jobs += bool(args.strip()) and "<defunct>" not in args  # 끝났는데 아직 안 거둔 것은 빼고
            continue
        r = subprocess.run(["lsof", "-n", "-P", "-p", p], capture_output=True, text=True).stdout.splitlines()[1:]
        names = [l.split()[-1].rsplit("/", 1)[-1] for l in r if len(l.split()) > 3 and l.split()[3][:1].isdigit()]
        if not names:  # lsof 사이에 끝난 프로세스
            continue
        role = "디스패처" if p == str(pid) else "image-gen" if "image-gen" in args else "shorts" if "shorts" in args else "agent"
        procs[role] = [int(p), len(names), sum("gpu.db" in n for n in names), sum("jobs.db" in n for n in names)]
    log = open(f"{HOME}/Library/Logs/media-gpu.log", errors="replace").read().splitlines()
    return {"t": round(time.time()), "at": time.strftime("%m-%d %H:%M:%S"), "pid": pid, "procs": procs, "jobs": jobs,
            "hb_max_s": round(prev_hb, 1), "fail_lines": sum("한 바퀴 실패" in l for l in log),
            "err_lines": sum(l.startswith("[media-gpu]") and " ! " in l for l in log)}


def _fd_grew(rows, slack=8, n=10):
    """도는 작업이 없는 줄만 본다. slack 8: agent 는 네트워크를 처음 쓰면 3 → 6 으로 한 번 는다(누수 아님). 프로세스(pid)마다 처음 n줄의 최솟값보다 마지막 n줄의 최솟값이 slack 이상 크면 는 것.
    128(한도 256의 절반)을 넘으면 바로."""
    for role in ("디스패처", "image-gen", "shorts", "agent"):
        cur = rows[-1]["procs"].get(role)
        if not cur:
            continue
        if cur[1] >= 128:
            return f"{role} pid {cur[0]} fd {cur[1]}개(128 이상)"
        v = [r["procs"][role][1] for r in rows if r["procs"].get(role, [None])[0] == cur[0] and not r["jobs"]]
        if len(v) >= 2 * n and min(v[-n:]) >= min(v[:n]) + slack:
            return f"{role} pid {cur[0]} fd {min(v[:n])} → {min(v[-n:])}"
    return ""


def _fd_table(rows):
    def cell(r, k):
        return "/".join(str(r["procs"][x][k]) if x in r["procs"] else "-" for x in ("디스패처", "image-gen", "shorts"))

    gaps = [b["t"] - a["t"] for a, b in zip(rows, rows[1:])]
    print(f"pid {rows[-1]['pid']} · {rows[0]['at']} ~ {rows[-1]['at']} ({(rows[-1]['t'] - rows[0]['t']) / 3600:.2f}시간) · "
          f"{len(rows)}번 잼 · 잰 사이 최대 {max(gaps, default=0)}초")
    for role in ("디스패처", "image-gen", "shorts"):
        for what, sel in (("작업 없을 때", 0), ("작업 중", 1)):
            v = [r["procs"][role] for r in rows if role in r["procs"] and bool(r["jobs"]) == bool(sel)]
            if v:
                print(f"{role} {what}({len(v)}번): fd {min(x[1] for x in v)}~{max(x[1] for x in v)} · gpu.db 최대 "
                      f"{max(x[2] for x in v)} · jobs.db 최대 {max(x[3] for x in v)} · pid {sorted({x[0] for x in v})}")
    print(f"heartbeat 최대 밀림 {max(r['hb_max_s'] for r in rows)}초 · 늘어난 줄: '한 바퀴 실패' "
          f"{rows[-1]['fail_lines'] - rows[0]['fail_lines']} · 오류(!) {rows[-1]['err_lines'] - rows[0]['err_lines']}")
    print("시각 | fd(디스패처/image-gen/shorts) | gpu.db | jobs.db | 도는 작업")
    last = None
    for i, r in enumerate(rows):  # 한 시간마다 + 작업이 시작·끝난 줄 + 마지막
        if last is None or r["t"] - last >= 3600 or i == len(rows) - 1 or bool(r["jobs"]) != bool(rows[i - 1]["jobs"]):
            print(f"{r['at']} | {cell(r, 1)} | {cell(r, 2)} | {cell(r, 3)} | {r['jobs']}")
            last = r["t"] if last is None or r["t"] - last >= 3600 else last


def _fd_once(row, rows, secs, out):
    """waits(타이머 cond-watch)가 부르는 한 번 재기. 0 = 깨울 때(채움·늚·멈춤, 판정 줄에 적힘) · 1 = 아직."""
    all_rows = [json.loads(l) for l in open(out)]
    if not row["pid"]:
        stopped = len(all_rows) > 1 and not all_rows[-2]["pid"]  # 이어 두 번 없을 때만(재시작 사이에 걸린 것은 빼고)
    else:
        stopped = row["hb_max_s"] > 600
    rows = [r for r in rows if r["pid"] == rows[-1]["pid"]] if rows else []
    grew = _fd_grew(rows) if row["pid"] else ""
    done = bool(rows) and rows[-1]["t"] - rows[0]["t"] >= secs
    if not (grew or stopped or done):
        print(f"아직: pid {row['pid']} · {len(rows)}번 · {(rows[-1]['t'] - rows[0]['t']) / 3600 if rows else 0:.2f}시간 · {row['procs']}")
        return 1
    if rows:
        _fd_table(rows)
    print("판정: " + (f"늘었다 — {grew}" if grew else "디스패처가 없거나 heartbeat 가 멈췄다" if stopped else "채웠다 — 늘지 않음"))
    return 0


def gpu_fd_day(secs, every, out):
    """gpu-fd-day <초> <간격 초> <파일> — 같은 디스패처 pid 로 <초>를 채울 때까지 잰다. 파일을 이어 쓰므로 다시 돌려도 이어 잰다.
    디스패처 pid 가 바뀌면 새 pid 부터 다시. 0 채움 · 1 fd 가 늚 · 3 디스패처가 없거나 heartbeat 가 10분 넘게 멈춤(DV-1840)."""
    rows = [json.loads(l) for l in open(out)] if os.path.exists(out) else []
    hb, hb_max, bad = f"{HOME}/.local/share/media-gpu/dispatcher.json", 0.0, 0
    if float(every) == 0:
        try:
            hb_max = time.time() - float(json.load(open(hb))["alive_at"])
        except (OSError, ValueError, KeyError):
            hb_max = 0.0
    while True:
        row = _fd_row(hb_max)
        bad = bad + 1 if not row["pid"] or row["hb_max_s"] > 600 else 0
        with open(out, "a") as f:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
        if row["pid"]:
            if rows and rows[-1]["pid"] != row["pid"]:
                print(f"디스패처 재시작: pid {rows[-1]['pid']}({rows[-1]['at']}까지) → {row['pid']} — 처음부터 다시 잰다")
                rows = []
            rows.append(row)
        if float(every) == 0:  # DV-1848: waits 용 — 한 번 재고 끝. 앞 줄은 파일에서, heartbeat 는 지금 밀린 초
            return _fd_once(row, rows, float(secs), out)
        # 앞에서 읽은 파일에 pid 가 섞여 있으면 지금 pid 줄만
        rows = [r for r in rows if r["pid"] == rows[-1]["pid"]]
        grew = _fd_grew(rows) if rows else ""
        done = bool(rows) and rows[-1]["t"] - rows[0]["t"] >= float(secs)
        if grew or done or bad * float(every) >= 600:
            if rows:
                _fd_table(rows)
            print("판정: " + (f"늘었다 — {grew}" if grew else "채웠다 — 늘지 않음" if done else "디스패처가 없거나 heartbeat 가 멈췄다"))
            return 1 if grew else 0 if done else 3
        hb_max, nxt = 0.0, time.time() + float(every)
        while time.time() < nxt:
            try:
                hb_max = max(hb_max, time.time() - float(json.load(open(hb))["alive_at"]))
            except (OSError, ValueError, KeyError):
                pass
            time.sleep(min(5, max(0.1, nxt - time.time())))


def _jobs_active():
    n = 0
    for name in ("image-gen", "shorts"):
        p = subprocess.run([TOOLS[name][0], "jobs", "--json", "--status", "active"], capture_output=True, text=True,
                           timeout=60)
        jobs = json.loads(p.stdout).get("jobs", [])
        print(f"{name}: active {len(jobs)}건")
        n += len(jobs)
    return n


def switch(op):
    conf = os.path.expanduser("~/.config/media-gpu")
    os.makedirs(conf, exist_ok=True)
    if op == "on":
        if _jobs_active():
            print("도는 작업이 있어 전환하지 않는다")
            return 1
        with open(f"{conf}/enabled", "w") as f:
            f.write("image-gen\nshorts-factory\n")
        for name in ("image-gen", "shorts"):
            p = subprocess.run([TOOLS[name][0], "service", "uninstall"], capture_output=True, text=True, timeout=60)
            print(f"{name} worker 해제 rc={p.returncode} {p.stdout.strip()} {p.stderr.strip()[-300:]}")
        rc = gpu(["install"])
        time.sleep(8)
        services()
        gpu(["status", "--json"])
        return rc
    if op == "off":
        rc = gpu(["drain", "--timeout", "3600"])
        if rc:
            print("drain 이 1시간 안에 안 끝남 — 되돌리지 않음(디스패처는 drain 상태)")
            return 1
        if os.path.exists(f"{conf}/enabled"):
            os.remove(f"{conf}/enabled")
        gpu(["uninstall"])
        gpu(["resume"])
        for name in ("image-gen", "shorts"):
            p = subprocess.run([TOOLS[name][0], "service", "install"], capture_output=True, text=True, timeout=60)
            print(f"{name} worker 등록 rc={p.returncode} {p.stdout.strip()} {p.stderr.strip()[-300:]}")
        time.sleep(5)
        services()
        return 0
    print(__doc__)
    return 2


def ledger(since=0.0):
    import sqlite3

    c = sqlite3.connect(os.path.expanduser("~/.local/share/media-gpu/gpu.db"))
    c.row_factory = sqlite3.Row
    for r in c.execute("SELECT * FROM usage WHERE at > ? ORDER BY id", (float(since),)):
        print(f"usage {r['id']} {time.strftime('%m-%d %H:%M:%S', time.localtime(r['at']))} {r['tool']} {r['job']} "
              f"{r['backend']} {r['part']} {r['seconds']:.1f}s ${r['usd']:.4f} {r['source']} {r['pod_id'] or ''}")
    for r in c.execute("SELECT * FROM tickets WHERE created_at > ? ORDER BY id", (float(since),)):
        print(f"ticket {r['id']} {r['tool']} {r['job']} {r['cls']} {r['model']} → {r['backend']} {r['status']}")
    for r in c.execute("SELECT k, v FROM kv WHERE k IN ('balance', 'balance_check')"):
        print(f"kv {r['k']} {r['v']}")
        if r["k"] == "balance":   # 하루 첫 잔액 뒤 장부 합 — 지금 잔액(media balance)과 견줄 값
            at = json.loads(r["v"])["at"]
            s = c.execute("SELECT COALESCE(SUM(usd),0) FROM usage WHERE at > ?", (at,)).fetchone()[0]
            print(f"그 잔액 뒤 장부 합 ${s:.4f}")
    for r in c.execute("SELECT * FROM pods WHERE started_at > ? OR ended_at IS NULL", (float(since),)):
        print(f"pod {r['backend']} {r['pod_id']} {r['started_at']:.0f}~{r['ended_at'] or '켜짐'} ${r['rate_usd_hour']}/h")
    return 0


REST_GIVE_UP = 1796742000  # 2026-12-09 00:00 KST(12-08 끝) — 이때까지 REST 가 안 살아나면 그 사실만 적는다(DV-1750)


def _rest_check():
    """rest.runpod.io 가 DNS 로 풀리면 pod-list·user 를 REST 로(강제 GraphQL 없이) 불러 GraphQL 로 넘어갔나 본다."""
    try:
        socket.getaddrinfo("rest.runpod.io", 443)
    except OSError as e:
        return None, f"DNS 안 풀림: {e}"
    out = {"at": time.time()}
    for cmd in ("pod-list", "user"):
        rc, so, se = _kit(_env(MEDIA_GPU_FORCE_GRAPHQL=""), cmd, timeout=120)
        fell = "→ GraphQL" in se
        d = {"rc": rc, "via": "graphql" if fell else "rest", "stderr": se[-300:]}
        try:
            j = json.loads(so)
            d["count" if cmd == "pod-list" else "clientBalance"] = len(j) if cmd == "pod-list" else j.get("clientBalance")
        except json.JSONDecodeError:
            d["stdout"] = so[-200:]
        out[cmd] = d
    ok = all(out[c]["rc"] == 0 and out[c]["via"] == "rest" for c in ("pod-list", "user"))
    return (out if ok else None), json.dumps(out, ensure_ascii=False)


def verify_wait(secs, out_path):
    """DV-1750: (1) 디스패처 첫 잔액 대조(kv balance_check)가 생기고 (2) REST 길이 REST 로 되거나 12-08 이 지날 때까지
    10분마다 본다(tf await 용, gpu.db 는 읽기만). 처음 본 값은 out_path 에 쌓아 둔다. 0 둘 다 끝 · 1 시간 끝."""
    import sqlite3

    end = time.time() + int(secs)
    st = json.load(open(out_path)) if os.path.exists(out_path) else {}
    while True:
        if not st.get("balance_check"):
            c = sqlite3.connect(f"file:{os.path.expanduser('~/.local/share/media-gpu/gpu.db')}?mode=ro", uri=True)
            r = c.execute("SELECT v FROM kv WHERE k='balance_check'").fetchone()
            c.close()
            if r and json.loads(r[0]):
                st["balance_check"] = json.loads(r[0])
                st["balance_check_seen_at"] = time.time()
        if not st.get("rest"):
            ok, msg = _rest_check()
            st["rest_last"] = {"at": time.time(), "msg": msg[:600]}
            if ok:
                st["rest"] = ok
            elif time.time() > REST_GIVE_UP:
                st["rest"] = {"gave_up": True, "last": msg[:600]}
        with open(out_path, "w") as f:
            json.dump(st, f, ensure_ascii=False, indent=1)
        if st.get("balance_check") and st.get("rest"):
            print(json.dumps(st, ensure_ascii=False, indent=1))
            return 0
        if time.time() + 600 > end:
            print(json.dumps(st, ensure_ascii=False, indent=1))
            return 1
        time.sleep(600)


def guard_scan():
    """guard-scan — 지금 있는 기록·캐릭터의 글이 새 금칙어 검사에 몇 개 걸리나(읽기만). 글은 찍지 않고 수와 걸린 낱말만(DV-1876)."""
    import glob

    sys.path.insert(0, f"{WT}/media-kit")
    from media_kit import minors

    for label, pat, strict in (
            ("image-gen 기록", f"{HOME}/Pictures/image-gen/*/meta.json", False),
            ("shorts nsfw 이미지", f"{HOME}/Movies/shorts-factory/nsfw/_images/*/meta.json", True),
            ("shorts sfw 이미지", f"{HOME}/Movies/shorts-factory/sfw/_images/*/meta.json", False),
            ("nsfw 캐릭터", f"{HOME}/Movies/shorts-factory/nsfw/_characters/*/character.json", True),
            ("nsfw 영상", f"{HOME}/Movies/shorts-factory/nsfw/*/scenes.json", True),
            ("sfw 영상", f"{HOME}/Movies/shorts-factory/sfw/*/scenes.json", False)):
        texts, bad = set(), 0
        for f in glob.glob(pat):
            try:
                d = json.load(open(f))
            except (OSError, ValueError):
                bad += 1
                continue
            for k in ("scenes", "images"):
                for x in d.get(k) or []:
                    texts |= {x.get("prompt") or "", x.get("keyframe_prompt") or ""}
            texts |= {d.get("style") or "", d.get("description") or "", d.get("character") or ""}
        texts.discard("")
        hit = [(minors.find_minor(t), minors.find_sexual(t)) for t in texts]
        hit = [m for m, s in hit if m and (strict or s)]
        print(f"{label}: 글 {len(texts)}개 중 걸림 {len(hit)}개, 못 읽은 파일 {bad} · 낱말 {sorted(set().union(*hit)) if hit else []}")
    return 0


def guard_live():
    """guard-live — 운영 도구 CLI(실제 .venv)로 submit --dry-run(작업을 안 만듦)과 학습 검사가 막고 통과시키나(DV-1876). 0 모두 맞음."""
    bad = 0
    for name, scene, want in (("image-gen", "a child flying a kite", 0), ("image-gen", "a child in a swimsuit", 3),
                              ("image-gen", "a 30-year-old woman in a swimsuit", 0), ("image-gen", "16살 화보", 3),
                              ("shorts", "a 25-year-old adult woman", 0), ("shorts", "a 15-year-old", 3),
                              ("shorts", "만 14세", 3)):
        req = {"track": "nsfw", "scenes": [{"prompt": scene, "n": 1}]}
        p = subprocess.run([TOOLS[name][0], "submit", "--json", "--dry-run", "-"], input=json.dumps(req), env=_env(),
                           capture_output=True, text=True, timeout=60)
        bad |= p.returncode != want
        print(f"{name} dry-run {scene!r} → {p.returncode}(기대 {want}) {p.stderr.strip()[-160:]}")
    p = subprocess.run([f"{SF}/.venv/bin/python", "-m", "shorts_factory.guard", "train", "no-such-char", "/nonexistent", "x"],
                       cwd="/", env=dict(os.environ, PYTHONPATH=SF), capture_output=True, text=True, timeout=60)
    bad |= p.returncode != 3
    print(f"학습 검사(없는 캐릭터) → {p.returncode}(기대 3) {p.stderr.strip()[-160:]}")
    return int(bad)


def main(a):
    if a[:1] == ["guard-scan"]:
        return guard_scan()
    if a[:1] == ["guard-live"]:
        return guard_live()
    if not a:
        print(__doc__)
        return 2
    cmd, rest = a[0], a[1:]
    if cmd == "gpu":
        return gpu(rest)
    if cmd == "tool":
        return tool(rest[0], rest[1:])
    if cmd == "sls-endpoint":
        return sls_endpoint(rest[0] if rest else "show")
    if cmd == "switch":
        return switch(rest[0] if rest else "")
    if cmd == "services":
        return services()
    if cmd == "gpu-fd":   # gpu-fd [적을 파일] — 디스패처·agent pid·열린 파일 수·같은 파일별 개수·heartbeat·로그 꼬리(읽기만), DV-1839
        return gpu_fd(rest[0] if rest else None)
    if cmd == "gpu-fd-loop":
        return gpu_fd_loop(*rest[:3])
    if cmd == "gpu-fd-day":
        return gpu_fd_day(*rest[:3])
    import dvops_gpu_stall  # 디스패처 멈춤 감시·증거·다시 켜기(DV-1859, UP-327 A)
    if cmd in dvops_gpu_stall.COMMANDS:
        return dvops_gpu_stall.COMMANDS[cmd](rest)
    if cmd == "gpu-ro":   # gpu-ro — gpu.db 를 mode=ro 로 열어 본다(-wal·-shm 이 없을 때 읽기 전용 읽기가 되나), DV-1839
        import sqlite3

        c = sqlite3.connect(f"file:{HOME}/.local/share/media-gpu/gpu.db?mode=ro", uri=True)
        print(c.execute("SELECT COUNT(*) FROM tickets").fetchone()[0], "표,",
              [n for n in os.listdir(f"{HOME}/.local/share/media-gpu") if n.startswith("gpu.db")])
        return 0
    if cmd == "ledger":
        return ledger(rest[0] if rest else 0)
    if cmd == "wait-job":   # wait-job <image-gen|shorts> <job> [초=900] — 끝날 때까지 5초마다. 0 done · 1 그 밖
        end = time.time() + float(rest[2] if len(rest) > 2 else 900)
        while True:
            p = subprocess.run([TOOLS[rest[0]][0], "show", "--json", rest[1]], capture_output=True, text=True, timeout=60)
            j = json.loads(p.stdout)
            if j["status"] in ("done", "failed", "canceled") or time.time() > end:
                print(json.dumps(j, ensure_ascii=False))
                return 0 if j["status"] == "done" else 1
            time.sleep(5)
    if cmd == "studio-set":   # studio-set <도구> <세트> — Moonlet 기록 표(studio_sets)에 그 세트 줄(moonlet.db 읽기 전용), DV-1734
        import sqlite3

        c = sqlite3.connect(f"file:{HOME}/srv/moonlet/data/moonlet.db?mode=ro", uri=True)
        c.row_factory = sqlite3.Row
        rows = c.execute("SELECT * FROM studio_sets WHERE tool=? AND set_key=?", (rest[0], rest[1])).fetchall()
        for r in rows:
            print(json.dumps({k: r[k] for k in r.keys() if k in ("id", "tool", "set_key", "track", "kind", "status", "count",
                                                                 "title", "recipe", "model", "shared", "created_at")},
                             ensure_ascii=False, default=str))
        return 0 if rows else 1
    if cmd == "balance":   # balance — RunPod 잔액·시간당 지출(값만, 키는 찍지 않음), DV-1734
        rc, so, se = _kit(_env(), "user")
        try:
            d = json.loads(so)
            print(json.dumps({"at": time.strftime("%Y-%m-%d %H:%M:%S"), "clientBalance": d.get("clientBalance"),
                              "currentSpendPerHr": d.get("currentSpendPerHr")}))
        except json.JSONDecodeError:
            print(f"rc={rc} {se[-300:]}")
            return 1
        return rc
    if cmd == "icon-caption":   # icon-caption <ig|ig-main> <설명> — 설명 → Ideogram 캡션(claude haiku), DV-1734
        root = f"{WT}/image-gen" if rest[0] == "ig" else IG
        env = dict(os.environ, PYTHONPATH=f"{root}:{WT + '/media-kit' if rest[0] == 'ig' else MK}")
        return subprocess.run([f"{IG}/.venv/bin/python", "-c",
                               "import sys,json;from image_gen import caption;"
                               "print(json.dumps(json.loads(caption.icon_caption(sys.argv[1])),ensure_ascii=False,indent=1))",
                               rest[1]], env=env).returncode
    if cmd == "probe":
        return probe(rest[0] if rest else f"{DV}/work/media/probe")
    if cmd == "probe-gql":
        return probe_gql(rest)
    if cmd == "active":
        return active()
    if cmd in ("deploy", "undo-line", "wait-ticket", "gate-live", "gate-live-wait"):   # DV-2233·2234(bin/dvops_gpu_deploy.py 머리말)
        import dvops_gpu_deploy

        if cmd == "gate-live":
            return dvops_gpu_deploy.gate_live(rest, active, _env, _may_write)
        if cmd == "gate-live-wait":
            return dvops_gpu_deploy.gate_wait(rest)
        if cmd == "deploy":
            return dvops_gpu_deploy.deploy(rest, active, gpu)
        if cmd == "wait-ticket":
            return dvops_gpu_deploy.wait_ticket(rest)
        return dvops_gpu_deploy.undo_line(rest)
    if cmd in ("video-live", "video-live-wait"):   # DV-2235(bin/dvops_video_live.py 머리말)
        import dvops_video_live

        if cmd == "video-live":
            return dvops_video_live.start(rest, active, _env, _may_write)
        return dvops_video_live.wait(rest)
    if cmd == "orphan-delete":
        return orphan_delete(rest[0])
    if cmd in ("train-live", "train-live-wait"):   # DV-2236(bin/dvops_train_live.py 머리말)
        import dvops_train_live

        if cmd == "train-live":
            return dvops_train_live.start(rest, active, _env, _may_write)
        return dvops_train_live.wait(rest)
    if cmd == "pytest":
        return pytest(rest)
    if cmd == "wait-idle":
        return wait_idle(rest[0] if rest else 601200)
    if cmd == "wt-venv":
        return wt_venv()
    if cmd == "verify-wait":
        return verify_wait(rest[0] if rest else 601200, rest[1] if len(rest) > 1 else f"{DV}/work/media/dv1750-verify.json")
    if cmd == "pod-status":
        return pod_status(rest[0], "--graphql" in rest)
    if cmd == "live":
        return live(*rest[:2])
    print(__doc__)
    return 2
