"""Kotlin 파일 옮기기·이름 바꾸기와 스냅샷 비교 — DV-1237(앱 대화 부품 ui/griffin → ui/chat).

손으로 1,700곳을 고치면 빠뜨리기 쉬워서, 정해 둔 계획(JSON)대로 한 번에 바꾼다. 판단은 계획에 있고, 이 스크립트는 그대로 한다.
  kt-move <작업 트리> <계획.json>
        계획: {"moves": [[옛 경로, 새 경로], ...],            — 트리 기준 경로, git mv
               "packages": {"옛 패키지": "새 패키지"},           — 옮긴 파일의 package 줄만 바꾼다
               "renames": [[옛 이름, 새 이름], ...],           — 낱말 단위(\\b), 차례대로, client/**/*.kt 전체
               "ui_renames": [[옛, 새], ...],                  — 위와 같되 client/shared/ui 아래 .kt만
               "regex": [[패턴, 바꿀 글], ...],                — 정규식 그대로, client/**/*.kt 전체
               "siblings": [[패키지 A, 패키지 B], ...],         — 서로 import 없이 보던 두 패키지(옮겨서 갈라진 것)
               "md": [파일, ...], "md_renames": [[옛, 새], ...]}  — 글 파일은 이 목록만, 이 이름만
        한 뒤 import를 맞춘다: siblings 패키지의 import 줄은 그 이름이 실제로 선언된 쪽으로 고치고,
        siblings 안 파일은 짝 패키지에서 선언된 이름을 쓰면 import를 더한다(제 패키지에 같은 이름이 있으면 안 더함).
        0 됨 · 1 실패(출력이 원인)
  kt-tidy <작업 트리> <계획.json>
        kt-move가 package 줄 바로 뒤에 따로 더한 import 묶음을 다시 본다 — 안 쓰는 것(멤버 접근 `x.name`을 쓰임으로 잘못 센 것)은 빼고
        (점 뒤 쓰임은 확장 선언일 때만 남긴다), 남은 것은 원래 import 묶음과 합쳐 정렬
  kt-tokens <작업 트리> <정규식>
        client/**/*.kt에서 정규식에 맞는 낱말과 수(바꾸기 전 목록·바꾼 뒤 남은 것 확인용, 읽기 전용)
  snap-input <앞 스냅샷 폴더> <새 폴더>
        앞 스냅샷의 서버 json 폴더들(png 말고)을 새 폴더로 복사 — build gradle --snap-dir로 같은 json을 다른 코드로 다시 그릴 때
  snap-same <전 폴더> <후 폴더> [확장자=png | '*'가 든 이름 거르개, 예 'admin-cc-new*.png']
        같은 이름 파일(기본 PNG)의 바이트를 비교한다. 같음·다름·한쪽만 수를 찍고 다른 이름을 나열. 0 모두 같음 · 1 다름이 있음
        DV-8390: 바이트가 다른 PNG는 bin/SnapDiff.java(JDK)로 픽셀을 견줘 셋으로 나눈다 —
          배치 다름: 크기가 다르거나, 다른 픽셀 띠 하나라도 높이 > BAND_MAX(줄 하나를 넘음 = 밀림·높이 변화),
                     또는 그 화면 json(<폴더>/../json/<이름 첫 토막>.json)이 숫자·요일 말고도 바뀜
          글자만 다름: 모든 띠가 글자 한 줄 높이 안이고 json이 숫자·요일만 다름(또는 json 없음) — 날짜·시각 글자 바뀜 추정
          잡음만: 채널 차 16 이하의 픽셀만 다름
        "배치 다름"만 이름마다 띠와 함께 찍고, 나머지는 수만(-v면 다 찍는다). 스냅샷은 찍을 때마다 날짜가 바뀐다(DV-8354: 612장 다름).
"""
import glob
import hashlib
import json
import os
import re
import subprocess
import sys

DECL = re.compile(
    r"^(?:@[\w.]+(?:\([^)]*\))?\s+)*"
    r"(?:(?:public|internal|inline|data|sealed|enum|abstract|open|suspend|operator|infix|tailrec|const|lateinit|value|annotation|expect|actual)\s+)*"
    r"(?:fun\s+interface|fun|class|interface|object|val|var|typealias)\s+"
    r"(?:<[^>]*>\s*)?(?:[\w<>?, *]+\.)?(\w+)"
)
PKG = re.compile(r"^package\s+([\w.]+)", re.M)
IMPORT = re.compile(r"^import[ \t]+([\w.]+)\.(\w+)([ \t]+as[ \t]+\w+)?[ \t]*$", re.M)


def kt_files(tree, sub="client"):
    return sorted(glob.glob(os.path.join(tree, sub, "**", "*.kt"), recursive=True))


def read(p):
    with open(p, encoding="utf-8") as f:
        return f.read()


def write(p, s):
    with open(p, "w", encoding="utf-8") as f:
        f.write(s)


def word_sub(text, pairs):
    for old, new in pairs:
        text = re.sub(r"\b" + re.escape(old) + r"\b", new, text)
    return text


def is_test(p):
    return "/jvmTest/" in p or "/commonTest/" in p or "/androidUnitTest/" in p or "/iosTest/" in p


def tops(s, private):
    """맨 위 선언 이름(private=True면 private도)."""
    names = set()
    for line in s.splitlines():
        if line.startswith((" ", "\t", "//", "*", "/*")):
            continue
        if line.startswith("private ") and not private:
            continue
        d = DECL.match(line.removeprefix("private "))
        if d:
            names.add(d.group(1))
    return names


def declared(files):
    """패키지 → 그 패키지의 private 아닌 맨 위 선언 이름. 본 코드만 본 것과 시험까지 본 것 둘."""
    main, every = {}, {}
    for p in files:
        s = read(p)
        m = PKG.search(s)
        if not m:
            continue
        names = tops(s, private=False)
        every.setdefault(m.group(1), set()).update(names)
        if not is_test(p):
            main.setdefault(m.group(1), set()).update(names)
    return main, every


def strip_noise(s):
    """주석·글자열을 빼고 이름 쓰임만 본다(대략)."""
    s = re.sub(r"/\*.*?\*/", " ", s, flags=re.S)
    s = re.sub(r"//[^\n]*", " ", s)
    s = re.sub(r'"""(?:.|\n)*?"""', '""', s)
    s = re.sub(r'"(?:\\.|[^"\\\n])*"', '""', s)
    return s


def kt_move(tree, plan_path):
    plan = json.load(open(plan_path, encoding="utf-8"))
    tree = os.path.abspath(tree)
    for old, new in plan.get("moves", []):
        os.makedirs(os.path.dirname(os.path.join(tree, new)), exist_ok=True)
        r = subprocess.run(["git", "-C", tree, "mv", old, new], capture_output=True, text=True)
        if r.returncode:
            print(f"git mv 실패: {old} → {new}: {r.stderr.strip()}")
            return 1
    pk = plan.get("packages", {})
    for _, new in plan.get("moves", []):
        p = os.path.join(tree, new)
        s = read(p)
        s = PKG.sub(lambda m: "package " + pk.get(m.group(1), m.group(1)), s, count=1)
        write(p, s)
    files = kt_files(tree)
    ui = os.path.join(tree, "client", "shared", "ui") + os.sep
    changed = 0
    for p in files:
        s0 = s = read(p)
        s = word_sub(s, plan.get("renames", []))
        if p.startswith(ui):
            s = word_sub(s, plan.get("ui_renames", []))
        for pat, rep in plan.get("regex", []):
            s = re.sub(pat, rep, s)
        if s != s0:
            write(p, s)
            changed += 1
    # import 맞추기
    decl_main, decl_all = declared(files)
    sib = {}
    for a, b in plan.get("siblings", []):
        sib.setdefault(a, set()).add(b)
        sib.setdefault(b, set()).add(a)
    fixed = added = 0
    for p in files:
        s0 = s = read(p)
        m = PKG.search(s)
        own = m.group(1) if m else ""
        decl = decl_all if is_test(p) else decl_main

        def fix(im):
            pkg, name, alias = im.group(1), im.group(2), im.group(3) or ""
            if pkg in sib and name not in decl.get(pkg, set()):
                for other in sorted(sib[pkg]):
                    if name in decl.get(other, set()):
                        pkg = other
                        break
            if pkg == own and not alias:
                return "\x00DROP\x00"
            return f"import {pkg}.{name}{alias}"

        s = IMPORT.sub(fix, s)
        s = s.replace("\x00DROP\x00\n", "")
        if own in sib:
            have = {f"{a}.{b}" for a, b, _ in IMPORT.findall(s)}
            used = set(re.findall(r"\b[A-Za-z_]\w*\b", strip_noise(s)))
            own_names = decl.get(own, set()) | tops(s, private=True)
            new_imports = []
            for other in sorted(sib[own]):
                for name in sorted(decl.get(other, set()) & used):
                    if name in own_names or f"{other}.{name}" in have:
                        continue
                    new_imports.append(f"import {other}.{name}")
            if new_imports:
                pm = PKG.search(s)
                at = s.find("\n", pm.end()) + 1
                s = s[:at] + "\n" + "\n".join(new_imports) + "\n" + s[at:]
                added += len(new_imports)
        # 같은 import 두 번은 하나로
        lines, seen = [], set()
        for line in s.split("\n"):
            if line.startswith("import "):
                if line in seen:
                    continue
                seen.add(line)
            lines.append(line)
        s = "\n".join(lines)
        if s != s0:
            write(p, s)
            fixed += 1
    md = 0
    for rel in plan.get("md", []):
        p = os.path.join(tree, rel)
        s0 = read(p)
        s = word_sub(s0, plan.get("md_renames", []))
        if s != s0:
            write(p, s)
            md += 1
    print(f"옮김 {len(plan.get('moves', []))} · 이름 바꾼 파일 {changed} · import 고친 파일 {fixed}(더한 import {added}) · 글 {md}")
    return 0


def extensions(files):
    """패키지 → 확장(받는 쪽이 있는) 맨 위 선언 이름 — `x.name` 꼴로 불려도 import가 필요한 것."""
    out = {}
    for p in files:
        s = read(p)
        m = PKG.search(s)
        if not m:
            continue
        for line in s.splitlines():
            if line.startswith((" ", "\t", "//", "*", "/*", "private ")):
                continue
            d = re.match(DECL.pattern.replace(r"(?:[\w<>?, *]+\.)?(\w+)", r"([\w<>?, *]+\.)(\w+)"), line)
            if d:
                out.setdefault(m.group(1), set()).add(d.group(2))
    return out


def kt_tidy(tree, plan_path):
    """kt-move가 package 줄 바로 뒤에 따로 더한 import 묶음을 다시 본다: 안 쓰는 것은 빼고, 남은 것은 원래 import와 합쳐 정렬."""
    plan = json.load(open(plan_path, encoding="utf-8"))
    tree = os.path.abspath(tree)
    files = kt_files(tree)
    sibs = {p for pair in plan.get("siblings", []) for p in pair}
    ext = extensions(files)
    dropped = tidied = 0
    for p in files:
        s0 = s = read(p)
        m = re.match(r"(package [\w.]+\n)\n((?:import [\w.]+\n)+)\n((?:import [^\n]+\n)+)", s)
        if m:  # kt-move가 따로 더한 묶음 → 원래 묶음과 합쳐 정렬
            block = sorted(set(m.group(2).splitlines()) | set(m.group(3).splitlines()))
            s = s[:m.start()] + m.group(1) + "\n" + "\n".join(block) + "\n" + s[m.end():]
        body = strip_noise(IMPORT.sub("", s))
        # 이름 붙은 인자(`(name =`·`, name =`)는 쓰임이 아니다. `val x: Type =`의 Type은 쓰임이다
        bare = set()
        for w in re.finditer(r"(?<![.\w])([A-Za-z_]\w*)\b", body):
            named = re.match(r"\s*=[^=]", body[w.end():w.end() + 3]) and re.search(r"[(,]\s*$", body[max(0, w.start() - 40):w.start()])
            if not named:
                bare.add(w.group(1))
        dotted = set(re.findall(r"(?<=\.)[A-Za-z_]\w*\b", body))

        def keep(im):
            nonlocal dropped
            pkg, name, alias = im.group(1), im.group(2), im.group(3)
            if pkg not in sibs or alias:
                return im.group(0)
            if name in bare or (name in dotted and name in ext.get(pkg, set())):
                return im.group(0)
            dropped += 1
            return "\x00DROP\x00"

        s = IMPORT.sub(keep, s).replace("\x00DROP\x00\n", "")
        if s != s0:
            write(p, s)
            tidied += 1
    print(f"정리한 파일 {tidied} · 뺀 import {dropped}")
    return 0


BAND_MAX = 80  # px — 스냅샷은 2배율이라 본문 한 줄(글자 1.3배·큰 제목 포함)이 이 안에 든다
DATEISH = re.compile(r"(?:(?:오늘|어제|그제|\d+/\d+|\d+월 \d+일)\s*)?\d+:\d+|오늘|어제|그제|\b[0-9a-f]{6,}\b|\d+|[월화수목금토일]요일|(?<=\()[월화수목금토일](?=\))")
JAVA = [os.path.join(os.environ.get("JAVA_HOME", ""), "bin", "java"),
        "/opt/homebrew/opt/openjdk@21/libexec/openjdk.jdk/Contents/Home/bin/java"]


def _json_dateish_only(a, b, name):
    """그 화면의 서버 json이 둘 다 있으면 숫자·요일을 지우고 견준다. None = json 없음(네이티브 화면)."""
    stem = name.split(".")[0]
    pa, pb = (os.path.join(d, "..", "json", stem + ".json") for d in (a, b))
    if not (os.path.exists(pa) and os.path.exists(pb)):
        return None
    return DATEISH.sub("0", read(pa)) == DATEISH.sub("0", read(pb))


def classify(a, b, names):
    """{이름: (배치|글자만|잡음만, 사유)} — bin/SnapDiff.java로 픽셀 띠를 잰다. java가 없으면 모두 배치(예전처럼)."""
    java = next((j for j in JAVA if os.path.exists(j)), None)
    if not names or not java:
        return {k: ("배치", "java 없음") for k in names}
    import tempfile
    with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False) as f:
        f.write("\n".join(names))
    src = os.path.join(os.path.dirname(os.path.abspath(__file__)), "SnapDiff.java")
    try:
        p = subprocess.run([java, "-Djava.awt.headless=true", src, a, b, f.name], capture_output=True, text=True, timeout=3600)
    finally:
        os.unlink(f.name)
    out = {k: ("배치", "픽셀 비교 실패") for k in names}
    for line in p.stdout.splitlines():
        k, kind, *rest = line.split("\t")
        if kind == "SIZE":
            out[k] = ("배치", f"크기 {rest[0]} → {rest[1]}")
        elif kind == "BANDS":
            bands = [s for s in rest[1].split(",") if s]
            if not bands:
                out[k] = ("잡음만", "")
                continue
            tall = [s for s in bands if (lambda y: int(y[1]) - int(y[0]) + 1)(s.split(":")[0].split("-")) > BAND_MAX]
            js = _json_dateish_only(a, b, k)
            if tall:
                out[k] = ("배치", f"높은 띠 y {','.join(s.split(':')[0] for s in tall[:3])}")
            elif js is False:
                out[k] = ("배치", "json이 숫자·요일 밖으로도 바뀜")
            else:
                out[k] = ("글자만", f"띠 {len(bands)}개 y {','.join(s.split(':')[0] for s in bands[:3])}")
        else:
            out[k] = ("배치", f"픽셀 비교 실패: {' '.join(rest)[:80]}")
    if p.returncode:
        print(f"픽셀 비교 종료 {p.returncode}: {p.stderr.strip()[:300]}")
    return out


def snap_same(a, b, ext="png", verbose=False):
    def table(d):
        return {os.path.relpath(p, d): hashlib.sha256(open(p, "rb").read()).hexdigest()
                for p in glob.glob(os.path.join(d, "**", ext if "*" in ext else f"*.{ext}"), recursive=True)}
    ta, tb = table(a), table(b)
    same = sorted(k for k in ta if k in tb and ta[k] == tb[k])
    diff = sorted(k for k in ta if k in tb and ta[k] != tb[k])
    only_a = sorted(set(ta) - set(tb))
    only_b = sorted(set(tb) - set(ta))
    kinds = classify(a, b, diff) if ext.endswith("png") else {k: ("배치", "") for k in diff}
    n = {c: sum(1 for v in kinds.values() if v[0] == c) for c in ("배치", "글자만", "잡음만")}
    print(f"같음 {len(same)} · 다름 {len(diff)}(배치 {n['배치']} · 글자만 {n['글자만']} · 잡음만 {n['잡음만']})"
          f" · 전에만 {len(only_a)} · 후에만 {len(only_b)}")
    for k in diff:
        c, why = kinds[k]
        if c == "배치" or verbose:
            print(f"{'다름' if c == '배치' else c} {k}{'  ' + why if why else ''}")
    for k in only_a:
        print(f"전에만 {k}")
    for k in only_b:
        print(f"후에만 {k}")
    return 0 if not (diff or only_a or only_b) else 1


def kt_tokens(tree, pattern):
    """client/**/*.kt에서 정규식에 맞는 낱말을 모아 수와 함께(많은 것부터)."""
    count = {}
    for p in kt_files(os.path.abspath(tree)):
        for t in re.findall(pattern, read(p)):
            count[t] = count.get(t, 0) + 1
    for t, n in sorted(count.items(), key=lambda x: (-x[1], x[0])):
        print(f"{n:5d} {t}")
    return 0


def snap_input(src, dst):
    """앞 스냅샷의 입력(서버 json — png·index.html 말고 모든 폴더)을 새 폴더로 복사하고 빈 png/를 만든다. 둘 다 내 홈 work/ 아래만."""
    import shutil
    work = os.path.realpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "work")) + os.sep
    src, dst = os.path.realpath(src), os.path.realpath(dst)
    if not (src.startswith(work) and dst.startswith(work)) or not os.path.isdir(src):
        print("work/ 아래 있는 폴더만")
        return 1
    n = 0
    for name in sorted(os.listdir(src)):
        p = os.path.join(src, name)
        if os.path.isdir(p) and name != "png":
            shutil.copytree(p, os.path.join(dst, name), dirs_exist_ok=True)
            n += 1
    os.makedirs(os.path.join(dst, "png"), exist_ok=True)
    print(f"입력 폴더 {n}개 복사 → {dst}")
    return 0


def main(a):
    if a[:1] == ["snap-input"] and len(a) == 3:
        return snap_input(a[1], a[2])
    if a[:1] == ["kt-tokens"] and len(a) == 3:
        return kt_tokens(a[1], a[2])
    if a[:1] == ["kt-move"] and len(a) == 3:
        return kt_move(a[1], a[2])
    if a[:1] == ["kt-tidy"] and len(a) == 3:
        return kt_tidy(a[1], a[2])
    if a[:1] == ["snap-same"]:
        v = "-v" in a
        a = [x for x in a if x != "-v"]
        if len(a) in (3, 4):
            return snap_same(*a[1:], verbose=v)
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
