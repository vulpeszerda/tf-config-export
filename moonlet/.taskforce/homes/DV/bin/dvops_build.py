"""DV의 무거운 빌드 줄 세우기·정리 — DV-678(LEADER-667).

DV 실행 여러 개가 각자 worktree에서 ./gradlew·ui-snapshot.sh를 한꺼번에 돌려 Gradle daemon 8개·load 16이 되고,
Bash 10분 한도에 걸려 같은 빌드를 다시 거는 일이 잦았다. 그래서 무거운 빌드는 이 명령으로만 돌린다(agent.toml에서 ./gradlew·ui-snapshot.sh를 닫음).
  build gradle <ID> <W폴더> [--secret-env SENTRY_DSN_<앱>]... <gradle 인자...>
        — --secret-env: 그 금고 값(secret get)을 같은 이름의 환경 변수로만 gradle에 넘긴다(로그·인자에 안 남음, Sentry 연동 시험용 DV-1158)
        — --snap-dir <work/ 아래 폴더>: MOONLET_UI_SNAPSHOT_DIR로 넘긴다 — 앞 스냅샷의 json을 다른 코드로 다시 그려 맞댈 때(DV-1237).
          snap은 서버 json을 새로 만들어 시각이 든 화면이 늘 달라지므로, "코드만 바뀌었나"는 같은 json으로 본다
        — W의 지금 내용(커밋 안 한 변경·새 파일 포함)을 커밋 SHA로 묶고, 빌드 자리(BUILD_SLOTS개) 하나를 기다려 잡아
          그 자리의 고정 빌드 worktree(work/build/b<자리>)에 SHA를 꺼내 ./gradlew를 실행과 떨어진 프로세스로 돌린다.
          빌드 출력·설정 캐시가 남아 증분으로 돌고, 기다리는 동안 W를 고쳐도 맡긴 내용 그대로 빌드된다. assemble이면 APK를 W로 복사.
          --max-workers·daemon idle 10분(DV-1083)·--no-watch-fs(DV-12105, 감시가 바뀐 소스를 놓쳐 옛 코드로 빌드됨)를 붙인다. 최대 9분 기다린다(도구 한도 10분).
          종료 = gradle 종료 코드 · 20 아직 줄 서거나 도는 중(같은 명령을 그대로 다시 — 다시 띄우지 않고 이어 기다린다)
  build snap <ID> <W폴더> <before|after>
        — scripts/ui-snapshot.sh를 같은 빌드 자리로 → work/snap-<ID>/<label>/png. 종료는 위와 같다.
          before는 W가 깨끗하면(커밋 안 한 변경 없음) 같은 커밋의 그림을 work/snap-cache/<커밋>에 두고 다시 쓴다(빌드 없음)
  build status  — 빌드 자리 주인·줄·Gradle/Kotlin daemon(pid·상태·CPU·메모리)·load(읽기 전용)
  build cancel <내 ID>  — 내 티켓이 띄운 빌드만 멈춰 자리를 돌려준다(잘못 띄웠거나 더 필요 없을 때, DV-1838).
          W를 고친 뒤 `snap … before`를 다시 부르지 않는다 — 고친 내용으로 새 before가 떠 앞 그림 폴더를 지운다
  build clean [--dry]
        — 끝난 일의 worktree 지우기(directive-DV-N·dvN…: 티켓 done/drop · issue-N: issue 닫힘 — 둘 다 열린 PR이 없고 커밋 안 한 변경이 없을 때만)
          + 아무 빌드도 안 돌 때만 IDLE Gradle daemon과 Kotlin daemon을 내린다(BUSY는 사람 것이든 아니든 안 건드림). 타이머 build-clean의 [gates]
  build --wait=<초> gradle|snap …  — 위 기다림 9분 대신 <초>(10740까지). tf await --timeout 3h로 맡길 때 --wait=10740을 준다(DV-875·DV-986)
          <ID>의 `moonlet.` 앞머리는 뗀다(같은 티켓을 두 표기로 불러도 이어 기다린다). 같은 명령이 아직 줄에 있으면 내용만 지금 W로 바꾼다
  build stats [DV-시작번호 | @YYYY-MM-DDTHH:MM]  — 끝난 build 기록(work/build-run/*.done.json)의 줄 선 시간·빌드 시간 합계·티켓당 빌드 수(전후 비교용)
  build await-stats <시작> <끝>  — 내가 맡긴 @await(AW-시작..끝)의 결과 한 줄씩과 실패 수(읽기 전용, DV-986)
  build measure-gate  — 타이머 build-measure의 [gates]: load 한 줄 적기, 빌드 자리 3개 시험을 잴 때가 되면 1(DV-986)
"""
import contextlib
import fcntl
import glob
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import time

HOME = "/Users/stella/workspace/moonlet/.taskforce/homes/DV"
WORK = f"{HOME}/work"
C = f"{WORK}/moonlet"
WT = f"{WORK}/wt"
RUNS = f"{WORK}/build-run"
CACHE = f"{WORK}/snap-cache"
BUILDS = f"{WORK}/build"  # 빌드 자리마다 고정된 빌드 worktree b1·b2(빌드 출력이 남아 다음 빌드가 증분으로 돈다)
BUILD_SLOTS = 3   # 10코어 기기 — 2개일 때 load 4.5에 줄이 늘 4건이라 3으로(DV-986, DV-1004가 재서 유지: 건당 줄 637→204초, load 5.3 이하). load가 10을 자주 넘으면 2로(DV-678)
MAX_WORKERS = 4   # 빌드 하나가 쓰는 Gradle 일꾼 수
IDLE_MS = 600000  # Gradle daemon이 빌드 없이 이만큼 쉬면 스스로 내려간다(DV-1083: 30분→10분)
WAIT = 540        # 도구 한도(10분)보다 짧게 — 넘으면 20
AWAIT_WAIT = 10740  # --wait 상한: tf await --timeout 3h(10800초)보다 짧게. 30분 제한(1740) 안에서는 줄+빌드가 못 끝나 20·-15로
                    # 깨어나 다시 맡겼다(DV-986: AW-81·87·94·95)
JAVA21 = "/opt/homebrew/opt/openjdk@21/libexec/openjdk.jdk/Contents/Home"
SDK = "/Users/stella/Library/Android/sdk"
SECRET_BIN = "/Users/stella/.local/bin/secret"
SECRET_ENV_OK = r"SENTRY_DSN_[A-Z]+"  # 빌드에 넘겨도 되는 금고 값 — 앱에 실려 나가는 공개 성격의 DSN만(DV-1158)
R = "vulpeszerda/moonlet"
UI_ELEMENT = "-Dapple.awt.UIElement=true"


def quiet_jvm_env(env):
    """DV가 부르는 Gradle·그 자식 JVM(daemon·테스트 JVM·jpackage)이 macOS Dock 앱으로 떠 집주인 화면의 포커스를
    가져가지 않게 JAVA_TOOL_OPTIONS에 apple.awt.UIElement=true를 더한다(LEADER-1030, DV-1665).
    Moonlet 빌드 설정에도 같은 값이 있지만, 그 PR 전 브랜치·옛 빌드 worktree에서 도는 Gradle까지 덮으려고 환경으로도 준다.
    java.awt.headless는 Compose UI 테스트를 깨뜨릴 수 있어 쓰지 않는다."""
    cur = env.get("JAVA_TOOL_OPTIONS", "")
    if UI_ELEMENT not in cur:
        env["JAVA_TOOL_OPTIONS"] = f"{cur} {UI_ELEMENT}".strip()
    return env


def sh(*cmd, cwd=None, timeout=120):
    try:
        p = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=timeout)
        return p.returncode, (p.stdout + p.stderr).strip()
    except (OSError, subprocess.TimeoutExpired) as e:
        return 1, str(e)


def _alive(pid):
    try:
        os.kill(pid, 0)
        return True
    except (OSError, TypeError):
        return False


def _slot_files():
    os.makedirs(RUNS, exist_ok=True)
    return [f"{RUNS}/slot{i}.lock" for i in range(1, BUILD_SLOTS + 1)]


def _held(path):
    """그 빌드 자리를 누가 쥐고 있나 — 쥔 프로세스가 파일에 써 둔 주인, 비었으면 None."""
    try:
        fd = os.open(path, os.O_RDONLY)
    except FileNotFoundError:
        return None
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        fcntl.flock(fd, fcntl.LOCK_UN)
        return None
    except BlockingIOError:
        with open(path) as f:
            return f.read().strip() or "?"
    finally:
        os.close(fd)


@contextlib.contextmanager
def _locked(base):
    """job 파일 읽고 쓰기를 worker와 submit이 번갈아 하게(줄 선 일의 내용 바꾸기, DV-986)."""
    fd = os.open(f"{base}.lk", os.O_RDWR | os.O_CREAT, 0o644)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX)
        yield
    finally:
        os.close(fd)


def _active(tid, wt, kind, args):
    """같은 티켓·worktree·명령으로 아직 도는(줄 선 것 포함) 일의 base."""
    for j in glob.glob(f"{RUNS}/{tid}-*.json"):
        if j.endswith(".done.json"):
            continue
        st, rc = _state(j[:-5])
        if st and rc is None and _alive(st.get("pid")) and (st["wt"], st["kind"], st["args"]) == (wt, kind, args):
            yield j[:-5], st


def _job(tid, wt, kind, args, tree=""):
    key = hashlib.sha1(json.dumps([wt, kind, args, tree]).encode()).hexdigest()[:8]
    return f"{RUNS}/{tid}-{key}"


def _git(*a, cwd=None, env=None):
    p = subprocess.run(["git", *a], cwd=cwd, env=env, capture_output=True, text=True)
    if p.returncode:
        raise RuntimeError(f"git {' '.join(a)}: {(p.stdout + p.stderr).strip()[-500:]}")
    return p.stdout.strip()


def _snapshot(w):
    """W의 지금 내용(커밋 안 한 변경·새 파일 포함, gitignore 제외)을 커밋으로 → (sha, tree). W의 index·파일은 안 건드린다.
    빌드는 이 SHA를 빌드 worktree에 꺼내 돌리므로, 기다리는 동안 W가 바뀌어도 맡긴 내용 그대로 빌드된다."""
    idx = f"{RUNS}/index-{os.getpid()}"
    env = {**os.environ, "GIT_INDEX_FILE": idx}
    try:
        _git("read-tree", "HEAD", cwd=w, env=env)
        _git("add", "-A", cwd=w, env=env)
        tree = _git("write-tree", cwd=w, env=env)
    finally:
        with contextlib.suppress(FileNotFoundError):
            os.remove(idx)
    head = _git("rev-parse", "HEAD", cwd=w)
    if tree == _git("rev-parse", "HEAD^{tree}", cwd=w):
        return head, tree
    return _git("commit-tree", tree, "-p", head, "-m", "dv build snapshot", cwd=w), tree


def _checkout(slot, sha):
    """빌드 자리마다 고정된 빌드 worktree(work/build/b<자리>)에 sha를 꺼낸다. build/·.gradle/·.venv(gitignore)는 남겨 증분 빌드를 쓴다."""
    bw = f"{BUILDS}/b{slot}"
    if not os.path.isdir(bw):
        os.makedirs(BUILDS, exist_ok=True)
        _git("-C", C, "worktree", "add", "--detach", bw, sha)
    else:
        _git("-C", bw, "checkout", "--force", "--detach", sha)
        _git("-C", bw, "clean", "-fdq")  # 추적 안 하는 파일만 — 무시 목록(빌드 출력)은 남긴다
    lp = f"{bw}/client/local.properties"
    if not os.path.exists(lp):
        with open(lp, "w") as f:
            f.write(f"sdk.dir={SDK}\n")
    return bw


def _state(base):
    try:
        with open(f"{base}.json") as f:
            st = json.load(f)
    except (OSError, ValueError):
        return None, None
    try:
        with open(f"{base}.rc") as f:
            rc = int(f.read().strip())
    except (OSError, ValueError):
        rc = None
    return st, rc


def worker(base):
    """떨어진 프로세스: 빌드 자리를 flock으로 잡고(프로세스가 죽으면 저절로 풀림) 명령을 돌리고 rc를 쓴다."""
    with open(f"{base}.json") as f:
        st = json.load(f)
    fd = None
    while fd is None:
        for path in _slot_files():
            f = os.open(path, os.O_RDWR | os.O_CREAT, 0o644)
            try:
                fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                os.close(f)
                continue
            os.ftruncate(f, 0)
            os.write(f, f"{st['tid']} {st['kind']} {st['wt']} pid {os.getpid()}".encode())
            fd = f
            break
        if fd is None:
            time.sleep(5)
    with _locked(base):  # 줄 서는 동안 submit이 내용(sha)을 새것으로 바꿨을 수 있다
        with open(f"{base}.json") as f:
            st = json.load(f)
        st["slot_at"] = time.time()
        with open(f"{base}.json", "w") as f:
            json.dump(st, f, ensure_ascii=False)
    slot = int(os.path.basename(path)[4:-5])
    env = quiet_jvm_env(dict(os.environ))
    if not os.path.exists(f"{env.get('JAVA_HOME', '')}/bin/java") and os.path.isdir(JAVA21):
        env["JAVA_HOME"] = JAVA21
    env.setdefault("ANDROID_HOME", SDK)
    # ui-snapshot.sh 안의 gradlew에도 같은 일꾼 수·daemon idle을(gradle 인자로 못 넣는 곳)
    # idle 10분(DV-1083): 맥 메모리가 모자라 스왑이 차서 30분에서 줄였다. 새 daemon 빌드 중앙 605초 vs 살던 daemon 575초(+5%, 같은 인자)
    env["GRADLE_OPTS"] = f"{env.get('GRADLE_OPTS', '')} -Dorg.gradle.workers.max={MAX_WORKERS} -Dorg.gradle.daemon.idletimeout={IDLE_MS}".strip()
    missing = []
    if st["kind"] == "gradle":
        snap_dir = _snap_dir(st["args"])
        if snap_dir:
            env["MOONLET_UI_SNAPSHOT_DIR"] = snap_dir
        for name in _secret_env(st["args"])[0]:  # 금고 값은 환경 변수로만 넘기고 로그·인자에 쓰지 않는다(DV-1158)
            p = subprocess.run([SECRET_BIN, "get", name], capture_output=True, text=True)
            if p.returncode == 0 and p.stdout:
                env[name] = p.stdout
            else:
                missing.append(name)
    with open(f"{base}.log", "a") as log:
        if missing:
            log.write(f"⚠ 금고에서 못 꺼냄(그 값 없이 빌드): {missing}\n")
        log.write(f"== 빌드 자리 {slot} 잡음({int(st['slot_at'] - st['started'])}초 줄 섬)\n")
        log.flush()
        try:
            cmd, cwd = st["cmd"], st["cwd"]
            if st.get("sha"):  # selftest는 꺼내지 않는다
                bw = _checkout(slot, st["sha"])
                log.write(f"== {bw} ← {st['sha'][:10]}\n")
                log.flush()
                cwd = os.path.join(bw, os.path.relpath(cwd, st["w"]))
                cmd = [c.replace(st["w"], bw) for c in cmd]
            rc = subprocess.call(cmd, cwd=cwd, env=env, stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT)
            if rc == 0 and any("assemble" in x for x in st["args"]):
                # 에뮬레이터 찍기(dvops.py android shot --no-build)는 W의 APK를 본다
                src = f"{bw}/client/apps/android/build/outputs/apk"
                if os.path.isdir(src):
                    shutil.copytree(src, f"{st['w']}/client/apps/android/build/outputs/apk", dirs_exist_ok=True)
                    log.write("== APK를 W로 복사함\n")
        except RuntimeError as e:
            log.write(f"✘ 빌드 worktree 준비 실패: {e}\n")
            rc = 1
    st["ended"] = time.time()
    with open(f"{base}.json", "w") as f:
        json.dump(st, f, ensure_ascii=False)
    with open(f"{base}.rc", "w") as f:
        f.write(str(rc))
    os.close(fd)


def _finish(base, st, rc, tail=60):
    with open(f"{base}.log") as f:
        lines = f.read().splitlines()
    print("\n".join(lines[-tail:]))
    q = int(st.get("slot_at", st["started"]) - st["started"])
    b = int(st.get("ended", time.time()) - st.get("slot_at", st["started"]))
    print(f"끝남: 종료 {rc} · 줄 선 시간 {q}초 · 빌드 {b}초 (전체 로그 {base}.done.log)")
    # 다음 같은 명령은 새로 돌린다 — 기록만 남긴다(build stats)
    os.replace(f"{base}.log", f"{base}.done.log")
    with open(f"{base}.done.json", "w") as f:
        json.dump({**st, "rc": rc}, f, ensure_ascii=False)
    for ext in (".json", ".rc", ".lk"):
        with contextlib.suppress(FileNotFoundError):
            os.remove(base + ext)
    return rc


def submit(tid, wt_name, kind, args, cmd, cwd, post=None):
    """같은 티켓·worktree·명령·내용(tree)이면 같은 일 — 이미 띄웠으면 이어 기다린다.
    내용만 바뀌었고 앞 일이 아직 줄에 있으면 그 일의 내용을 바꿔 줄 자리 그대로 이어 기다린다(DV-986). 빌드가 이미 돌면 새 일."""
    w = f"{WT}/{wt_name}"
    try:
        sha, tree = _snapshot(w)
    except RuntimeError as e:
        print(f"✘ W 내용을 커밋으로 못 묶음: {e}")
        return 1
    base = _job(tid, wt_name, kind, args, tree)
    st, rc = _state(base)
    if st is None:
        for b, old in _active(tid, wt_name, kind, args):
            with _locked(b):
                old, _ = _state(b)
                if old and old.get("tree") == tree:  # 앞서 내용을 바꿔 둔 일
                    base, st = b, old
                    break
                if old and "slot_at" not in old:
                    old.update(sha=sha, tree=tree)
                    with open(f"{b}.json", "w") as f:
                        json.dump(old, f, ensure_ascii=False)
                    base, st = b, old
                    print(f"줄 서 있던 같은 빌드({int((time.time() - old['started']) // 60)}분 전)의 내용을 지금 W로 바꿔 이어 기다린다")
                    break
    if st is None:
        st = {"tid": tid, "wt": wt_name, "w": w, "sha": sha, "tree": tree, "kind": kind, "args": args, "cmd": cmd, "cwd": cwd,
              "started": time.time()}
        with open(f"{base}.json", "w") as f:
            json.dump(st, f, ensure_ascii=False)
        with open(f"{base}.log", "w") as log:
            p = subprocess.Popen([sys.executable, os.path.abspath(__file__), "_worker", base], stdin=subprocess.DEVNULL,
                                 stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
        with _locked(base):  # worker가 자리를 잡으며 다시 쓰기 전에 pid를 넣는다
            cur, _ = _state(base)
            st = {**(cur or st), "pid": p.pid}
            with open(f"{base}.json", "w") as f:
                json.dump(st, f, ensure_ascii=False)
        print(f"띄움: {kind} {' '.join(args)} (pid {p.pid}, 로그 {base}.log)")
    else:
        print(f"이미 띄운 것을 이어 본다: {int((time.time() - st['started']) // 60)}분 전 시작 — 다시 띄우지 않는다")
    end = time.time() + WAIT
    shown = False
    while rc is None and _alive(st.get("pid")) and time.time() < end:
        time.sleep(5)
        st2, rc = _state(base)
        st = st2 or st
        if not shown and "slot_at" not in st:
            print("빌드 자리 줄 서는 중 — 쥔 것: " + " · ".join(filter(None, map(_held, _slot_files()))))
            shown = True
    if rc is None and not _alive(st.get("pid")):
        time.sleep(1)
        st2, rc = _state(base)
        st = st2 or st
        if rc is None:
            print("✘ 빌드 프로세스가 끝 기록 없이 사라짐 — 같은 명령을 다시 부르면 새로 띄운다")
            _finish(base, st, 1)
            return 1
    if rc is None:
        where = "빌드 중" if "slot_at" in st else "줄 서는 중"
        print(f"{where}({int((time.time() - st['started']) // 60)}분째) — 같은 명령으로 다시 기다린다(실행을 끝내도 빌드는 계속 돈다)")
        return 20
    if post and rc == 0:
        post()
    return _finish(base, st, rc)


def _wt(name):
    path = f"{WT}/{name}"
    if not os.path.isdir(path):
        print(f"✘ worktree 없음: {path}")
        return None
    return path


def _snap_dir(args):
    """앞머리 `--snap-dir <work 아래 폴더>`(DV-1237) — 같은 화면 JSON을 다른 코드로 다시 그려 맞댈 때 MOONLET_UI_SNAPSHOT_DIR로 넘긴다."""
    for i in range(len(args) - 1):
        if args[i] == "--snap-dir":
            d = os.path.realpath(os.path.join(HOME, args[i + 1]))
            if not d.startswith(WORK + os.sep) or not os.path.isdir(d):
                raise ValueError(f"--snap-dir는 work/ 아래 있는 폴더만: {args[i + 1]}")
            return d
    return None


def _secret_env(args):
    """앞머리 `--secret-env NAME`·`--snap-dir 폴더`들을 떼어 (금고 이름들, 나머지 gradle 인자). 이름은 SECRET_ENV_OK에 맞는 것만(DV-1158)."""
    names = []
    while args[:1] in (["--secret-env"], ["--snap-dir"]) and len(args) >= 2:
        if args[0] == "--secret-env":
            names.append(args[1])
        args = args[2:]
    bad = [n for n in names if not re.fullmatch(SECRET_ENV_OK, n)]
    if bad:
        raise ValueError(f"--secret-env는 {SECRET_ENV_OK}만: {bad}")
    return names, args


def gradle(tid, wt_name, args):
    w = _wt(wt_name)
    if not w:
        return 2
    try:
        _, gargs = _secret_env(args)
        _snap_dir(args)
    except ValueError as e:
        print(f"✘ {e}")
        return 2
    # --no-watch-fs: 빌드 자리는 git이 파일을 갈아 끼우는데 daemon의 파일 감시가 그 변경을 놓쳐, 고친 소스가 UP-TO-DATE로
    # 건너뛰어지고 옛 코드로 컴파일·시험됐다(DV-12105: 고친 MoonletApp에도 같은 컴파일 오류, 고친 시험도 컴파일 안 됨). 늘 해시로 본다.
    cmd = ["./gradlew", f"--max-workers={MAX_WORKERS}", "--no-watch-fs", *gargs]
    return submit(tid, wt_name, "gradle", args, cmd, f"{w}/client")


def snap(tid, wt_name, label):
    w = _wt(wt_name)
    if not w:
        return 2
    out = f"{WORK}/snap-{tid}/{label}"
    key = _snapshot(w)[1]  # 내용(tree)이 같으면 그림도 같다 — 다른 티켓이 같은 main에서 찍은 before를 다시 쓴다
    if os.path.isdir(f"{CACHE}/{key}/png"):
        shutil.rmtree(out, ignore_errors=True)
        shutil.copytree(f"{CACHE}/{key}", out)
        print(f"같은 내용 {key[:7]}의 스냅샷을 다시 씀(빌드 없음)\n{out}/png")
        return 0

    def keep():
        shutil.rmtree(f"{CACHE}/{key}", ignore_errors=True)
        shutil.copytree(out, f"{CACHE}/{key}")

    rc = submit(tid, wt_name, "snap", [label], ["bash", f"{w}/scripts/ui-snapshot.sh", out], w, post=keep)
    if rc == 0:
        print(f"{out}/png")
    return rc


def _procs():
    """Gradle·Kotlin daemon과 gradle 클라이언트 — (pid, 경과, cpu%, rss MB, 종류)."""
    _, out = sh("ps", "-axww", "-o", "pid=,etime=,%cpu=,rss=,command=")
    rows = []
    for line in out.splitlines():
        parts = line.split(None, 4)
        if len(parts) < 5:
            continue
        cmd = parts[4]
        kind = ("gradle-daemon" if "GradleDaemon" in cmd else "kotlin-daemon" if "KotlinCompileDaemon" in cmd
                else "gradle-client" if re.search(r"GradleWrapperMain|gradle-wrapper|GradleMain|gradle-launcher|gradle-cli", cmd) else None)
        if kind:
            rows.append((int(parts[0]), parts[1], parts[2], int(parts[3]) // 1024, kind))
    return rows


def _daemon_status():
    """./gradlew --status의 pid → IDLE/BUSY/… (이 Gradle 버전 daemon만)."""
    if not os.path.isdir(f"{C}/client"):
        return {}
    _, out = sh("./gradlew", "--status", cwd=f"{C}/client", timeout=180)
    st = {}
    for line in out.splitlines():
        m = re.match(r"\s*(\d+)\s+(\w+)\s+", line)
        if m:
            st[int(m.group(1))] = m.group(2)
    return st


def status():
    print("load:", sh("sysctl", "-n", "vm.loadavg")[1])
    for path in _slot_files():
        print(f"빌드 자리 {os.path.basename(path)}: {_held(path) or '비었음'}")
    waiting = []
    for j in glob.glob(f"{RUNS}/*.json"):
        if j.endswith(".done.json"):
            continue
        st, rc = _state(j[:-5])
        if st and rc is None and "slot_at" not in st and _alive(st.get("pid")):
            waiting.append(f"{st['tid']} {st['kind']} {st['wt']}")
    print("줄 선 것: " + (" · ".join(waiting) or "없음"))
    ds = _daemon_status()
    for pid, et, cpu, mb, kind in _procs():
        print(f"{kind:14} pid {pid:>6} 경과 {et:>12} cpu {cpu:>5}% {mb:>5}MB {ds.get(pid, '')}")
    return 0


def cancel(tid):
    """그 티켓이 띄운 빌드만 멈춘다(DV-1838). worker는 두고 그 프로세스 그룹의 자식(gradlew·bash)만 내려
    worker가 rc를 쓰고 자리를 스스로 풀게 한다. 그룹 = start_new_session이라 pgid가 worker pid — 남의 빌드·daemon은 다른 그룹이다."""
    _, out = sh("ps", "-axww", "-o", "pid=,pgid=,command=")
    procs = [(int(p[0]), int(p[1]), p[2]) for p in (x.split(None, 2) for x in out.splitlines()) if len(p) == 3]
    n = 0
    for j in glob.glob(f"{RUNS}/{tid}-*.json"):
        if j.endswith(".done.json"):
            continue
        base = j[:-5]
        st, rc = _state(base)
        pid = (st or {}).get("pid")
        if not pid or rc is not None:
            continue
        if not any(p == pid == g and c.endswith(f"_worker {base}") for p, g, c in procs):
            print(f"건너뜀(그 worker가 아님): {os.path.basename(base)} pid {pid}")
            continue
        kids = [p for p, g, _ in procs if g == pid and p != pid] if "slot_at" in st else [pid]  # 줄만 서 있으면 worker를 내린다
        for p in kids:
            with contextlib.suppress(OSError):
                os.kill(p, 15)
        n += 1
        print(f"멈춤: {os.path.basename(base)} {st['kind']} {' '.join(st['args'])} worker {pid} · 내린 프로세스 {kids}")
    print(f"멈춘 빌드 {n}개")
    return 0


def _finished(tid):
    code, out = sh("tf", "show", tid)
    try:
        return code == 0 and json.loads(out).get("status") in ("done", "drop", "dropped", "cancelled")
    except ValueError:
        return False


def _owner_done(name):
    m = re.match(r"(?i)^issue-(\d+)$", name)
    if m:
        code, out = sh("gh", "issue", "view", m.group(1), "-R", R, "--json", "state", "-q", ".state")
        return code == 0 and out == "CLOSED", f"issue #{m.group(1)} {out}"
    m = re.match(r"(?i)^(?:directive-|screens-)?dv-?(\d+)", name)  # screens-DV-N: 묶음 화면 검증(DV-5945)
    if m:
        tid = f"DV-{m.group(1)}"
        return _finished(tid), tid
    return False, "주인을 모름"


def clean(dry=False):
    busy_wt = set()
    for j in glob.glob(f"{RUNS}/*.json"):
        if not j.endswith(".done.json"):
            st, rc = _state(j[:-5])
            if st and rc is None and _alive(st.get("pid")):
                busy_wt.add(st["wt"])
    slots = {o for s in glob.glob(f"{WORK}/dev.slot*") for o in os.listdir(s)}
    removed, kept = [], []
    for w in sorted(glob.glob(f"{WT}/*")):
        name = os.path.basename(w)
        done, who = _owner_done(name)
        why = None
        if name in busy_wt:
            why = "빌드 도는 중"
        elif not done:
            why = f"주인 안 끝남({who})"
        elif who in slots:
            why = "개발 자리 잡혀 있음"
        else:
            code, dirty = sh("git", "-C", w, "status", "--porcelain")
            branch = sh("git", "-C", w, "rev-parse", "--abbrev-ref", "HEAD")[1]
            if code != 0:
                why = "git 상태를 못 읽음"
            elif dirty:
                why = "커밋 안 한 변경 있음"
            elif branch not in ("HEAD", "main"):
                _, prs = sh("gh", "pr", "list", "-R", R, "--head", branch, "--state", "open", "--json", "number", "-q", ".[].number")
                if prs:
                    why = f"열린 PR #{prs}"
        if why:
            kept.append(f"{name}: {why}")
            continue
        if not dry:
            code, out = sh("git", "-C", C, "worktree", "remove", w)
            if code != 0:
                kept.append(f"{name}: 지우기 실패 {out[-200:]}")
                continue
            if branch not in ("HEAD", "main"):
                sh("git", "-C", C, "branch", "-D", branch)
        removed.append(f"{name}({who})")
    if not dry:
        sh("git", "-C", C, "worktree", "prune")
    print(("지울 것" if dry else "지움") + f" {len(removed)}: " + (" · ".join(removed) or "없음"))
    print(f"남김 {len(kept)}:" + "".join(f"\n  {k}" for k in kept))
    # daemon: 우리 빌드 자리도 비고 gradle 클라이언트도 없을 때만, IDLE만 내린다(BUSY는 누구 것이든 안 건드린다)
    procs = _procs()
    if any(map(_held, _slot_files())) or any(k == "gradle-client" for *_, k in procs):
        print("daemon: 빌드가 돌고 있어 그대로 둠")
        return 0
    ds = _daemon_status()
    idle = [p for p, s in ds.items() if s == "IDLE"]
    busy = [p for p, s in ds.items() if s not in ("IDLE", "STOPPED")]
    kotlin = [p for p, *_, k in procs if k == "kotlin-daemon"] if not busy else []
    for p in idle + kotlin:
        if not dry:
            with contextlib.suppress(OSError):
                os.kill(p, 15)
    print(f"daemon: {'내릴 것' if dry else '내림'} Gradle IDLE {len(idle)} · Kotlin {len(kotlin)} · 남김(BUSY 등) {len(busy)}")
    return 0


def stats(since=0, after=0):
    rows = []
    for j in glob.glob(f"{RUNS}/*.done.json"):
        with open(j) as f:
            st = json.load(f)
        n = int(st["tid"].rsplit("-", 1)[1]) if st["tid"].rsplit("-", 1)[-1].isdigit() else 0
        if n >= since and st["started"] >= after:
            rows.append(st)
    q = sum(r.get("slot_at", r["started"]) - r["started"] for r in rows)
    b = sum(r.get("ended", 0) - r.get("slot_at", r["started"]) for r in rows)
    for r in sorted(rows, key=lambda r: r["started"]):
        print(f"{r['tid']:8} {r['kind']:6} rc {r.get('rc')} 줄 {int(r.get('slot_at', r['started']) - r['started']):>5}초 "
              f"빌드 {int(r.get('ended', 0) - r.get('slot_at', r['started'])):>5}초 {' '.join(r['args'])[:80]}")
    long = sum(r.get("ended", 0) - r["started"] > WAIT for r in rows)
    print(f"합계 {len(rows)}건 · 줄 선 시간 {int(q)}초 · 빌드 {int(b)}초 · 9분 넘긴 것(20을 돌려준 것) {long}건")
    n = len(rows) or 1
    tix = {re.sub(r"^moonlet\.", "", r["tid"]) for r in rows}
    full = sum(r["kind"] == "gradle" and not any("--tests" in x for x in r["args"]) and any("jvmTest" in x for x in r["args"])
               for r in rows)
    print(f"건당 줄 {int(q / n)}초 · 건당 빌드 {int(b / n)}초 · 티켓 {len(tix)}개 · 티켓당 빌드 {len(rows) / max(len(tix), 1):.1f}번"
          f" · 전체 묶음(--tests 없는 jvmTest) {full}번")
    return 0


CUT = "2026-11-17T01:20"  # 빌드 자리 3개·await 3시간을 켠 때(DV-986)
LOADS = f"{RUNS}/load.log"


def measure_gate():
    """타이머 build-measure의 [gates](DV-986): 매시 load·빌드 자리를 한 줄 적고, CUT 뒤 끝난 빌드가 30건이 되거나
    3일이 지나면 1(claude가 전후를 비교해 3개를 둘지 정한다). 아니면 0(claude 없이 끝)."""
    load = sh("sysctl", "-n", "vm.loadavg")[1].strip("{} ")
    busy = sum(bool(_held(p)) for p in _slot_files())
    with open(LOADS, "a") as f:
        f.write(f"{time.strftime('%Y-%m-%dT%H:%M')} load {load} · 빌드 자리 {busy}/{BUILD_SLOTS}\n")
    cut = time.mktime(time.strptime(CUT, "%Y-%m-%dT%H:%M"))
    done = 0
    for j in glob.glob(f"{RUNS}/*.done.json"):
        with open(j) as f:
            done += json.load(f)["started"] >= cut
    if done < 30 and time.time() < cut + 3 * 86400:
        print(f"{CUT} 뒤 끝난 빌드 {done}건 — 30건(또는 3일)까지 load만 적는다")
        return 0
    print(f"잴 때가 됐다: {CUT} 뒤 끝난 빌드 {done}건. `build stats @{CUT}`과 그 앞을 비교하고 {LOADS}를 본다")
    return 1


def await_stats(lo, hi):
    """내가 맡긴 @await(AW-lo..hi)의 상태·결과 한 줄씩과 실패 수(전후 비교용, DV-986). 읽기 전용."""
    n = bad = 0
    for i in range(lo, hi + 1):
        code, out = sh("tf", "show", f"AW-{i}")
        try:
            t = json.loads(out) if code == 0 else None
        except ValueError:
            t = None
        if not t or t.get("from_addr") != "/DV":
            continue
        d, r = t.get("data") or {}, t.get("result") or ""
        m = re.search(r"await 결과: ([^\n]*)", r)
        res = (m.group(1) if m else r[:60]).replace("\n", " ")
        lost = any("잃음" in x.get("text", "") for x in t.get("thread", []))
        fail = t["status"] != "done" or "실패" in res
        n += 1
        bad += fail
        print(f"AW-{i:<4} {t['status']:8} 제한 {int(d.get('timeout') or 0):>6}초 {'엔진재시작에 잃음 ' if lost else ''}{res[:70]} | "
              f"{' '.join(d.get('command', []))[-90:]}")
    print(f"합계 {n}건 · 실패·끊김 {bad}건")
    return 0


def main(a):
    global WAIT
    if a == ["measure-gate"]:
        return measure_gate()
    if a[:1] == ["await-stats"] and len(a) == 3:
        return await_stats(int(a[1]), int(a[2]))
    if a[:1] and a[0].startswith("--wait="):  # tf await 밑(제한 1800초)에서는 줄 서는 동안도 스크립트 안에서 기다린다(DV-875)
        WAIT = min(int(a[0].split("=", 1)[1]), AWAIT_WAIT)
        a = a[1:]
    if a[:1] == ["_worker"] and len(a) == 2:
        worker(a[1])
        return 0
    if a[:1] in (["gradle"], ["snap"]) and len(a) >= 2:
        # moonlet.DV-N과 DV-N은 같은 티켓 — 다르게 쓰면 이어 기다리지 못하고 같은 빌드를 새로 줄 세웠다(DV-986: DV-931·939·934)
        a = [a[0], re.sub(r"^moonlet\.", "", a[1]), *a[2:]]
    if a[:1] == ["gradle"] and len(a) >= 4:
        return gradle(a[1], a[2], a[3:])
    if a[:1] == ["snap"] and len(a) == 4 and a[3] in ("before", "after"):
        return snap(a[1], a[2], a[3])
    if a == ["selftest"]:  # 가짜 명령(sleep 4) 셋을 함께 띄워 빌드 자리가 BUILD_SLOTS개만 함께 도는지
        bases = []
        for i in range(BUILD_SLOTS + 1):
            bases.append(_job("SELFTEST-0", f"t{i}", "test", []))
            with open(f"{bases[-1]}.json", "w") as f:
                json.dump({"tid": "SELFTEST-0", "wt": f"t{i}", "kind": "test", "args": [], "cmd": ["sleep", "4"],
                           "cwd": HOME, "started": time.time()}, f)
            subprocess.Popen([sys.executable, os.path.abspath(__file__), "_worker", bases[-1]], start_new_session=True)
        while not all(_state(b)[1] is not None for b in bases):
            time.sleep(0.5)
        spans = sorted((_state(b)[0]["slot_at"], _state(b)[0]["ended"]) for b in bases)
        for b in bases:
            for ext in (".json", ".rc", ".lk"):
                with contextlib.suppress(FileNotFoundError):
                    os.remove(b + ext)
        overlap = max(sum(s <= t < e for s, e in spans) for t, _ in spans)
        print(f"함께 돈 최대 {overlap}개(한도 {BUILD_SLOTS}) · 시작 간격 {[round(s - spans[0][0], 1) for s, _ in spans]}")
        return 0 if overlap <= BUILD_SLOTS and spans[BUILD_SLOTS][0] - spans[0][0] >= 3.5 else 1
    if a == ["status"]:
        return status()
    if a[:1] == ["cancel"] and len(a) == 2 and re.fullmatch(r"(moonlet\.)?DV-\d+", a[1]):
        return cancel(re.sub(r"^moonlet\.", "", a[1]))
    if a[:1] == ["clean"] and a[1:] in ([], ["--dry"]):
        return clean(dry=bool(a[1:]))
    if a[:1] == ["stats"] and len(a) <= 2:
        if a[1:] and a[1].startswith("@"):  # @YYYY-MM-DDTHH:MM 뒤에 맡긴 빌드만(전후 비교, DV-986)
            return stats(after=time.mktime(time.strptime(a[1][1:], "%Y-%m-%dT%H:%M")))
        return stats(int(a[1]) if len(a) == 2 else 0)
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
