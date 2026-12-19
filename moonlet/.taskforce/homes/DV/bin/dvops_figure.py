"""DV-1878(LEADER-1092): 대화 답 그림(canvas) 글자가 얹힌 면과의 대비를 잰다 — dvops.py `figure …`가 부른다.

  figure table                          — 글 색 × 면(바탕·옅은 색 25%·진한 색) 대비표(밝음·어두움, 흰 면 셋 중 가장 나쁜 값)
  figure nova <ID> <질문 JSON 파일>     — 파일의 질문(글 목록)마다 운영 엔진 진짜 노바(cc-live-nova) 한 턴 → 답을 work/figure-<ID>/<n>.txt에 두고 잰다
  figure griffin|tfmod <ID> <질문 JSON> — 같은 꼴로 그리핀(알림이 안 가는 임시 엔진, bin/dvops_figgriffin.py)·tf 모듈 대화(운영 엔진 cc-live-tfmod). 답 = <griffin|tfmod>-<n>.txt
  figure judge <답 글 파일…>            — 저장한 답만 다시 잰다
검사·펼치기는 배포 클론 서버의 chat_ui.check(앱에 그릴 때와 같음), 색은 배포 클론 Theme.kt에서 읽는다.
글 칸은 폭 304dp·글자 크기로 어림한 네모를 15점으로 찍고, 도형 채우기를 그리는 차례대로 겹쳐(alpha 포함) 가장 낮은 대비를 낸다.
선(stroke)이 글을 지나가는 것은 재지 않고, 글끼리 겹침은 어림 네모로 알리기만 한다(종료 코드에 안 넣음). 0 모두 4.5:1 이상 · 1 모자란 글 있음 · 2 잴 그림 없음/실패."""

import contextlib
import io
import json
import math
import os
import re
import subprocess
import unicodedata

import dvops

NEED = 4.5
FACES = ("bg", "surface", "surface_raised")
CHARTS = tuple(f"chart_{i}" for i in range(1, 7))
SERIES = CHARTS + ("success", "warning", "danger")
TEXTS = ("text", "text_muted", "success", "warning", "danger", "paper")
SIZES = {"label_small": 12, "label_medium": 12, "label_large": 14, "body_small": 12, "body_medium": 14, "body_large": 16,
         "title_small": 14, "title_medium": 16}
NARROW = 304

CHECK_PY = """
import json, sys
from moonlet_server.ui import chat_ui, markdown
def walk(v):
    if isinstance(v, dict):
        if v.get("type") == "canvas": yield v
        for k, x in v.items():
            if k != "fallback": yield from walk(x)
    elif isinstance(v, list):
        for x in v: yield from walk(x)
out = []
for src in markdown.ui_sources(sys.stdin.read()):
    r = chat_ui.check(src)
    out.append({"errors": r.errors, "shape": r.shape, "source": src, "canvas": list(walk(r.node)) if r.node else []})
print(json.dumps(out, ensure_ascii=False))
"""


def themes():
    path = f"{dvops.APP}/client/shared/ui/src/commonMain/kotlin/com/stellaforge/moonlet/ui/theme/Theme.kt"
    with open(path, encoding="utf-8") as f:
        src = f.read()
    rgb = lambda h: tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))
    charts = re.findall(r"0xFF([0-9A-F]{6})", re.search(r"ChartColors = listOf\((.*?)\)", src).group(1))
    kt = {"text": "text", "text_muted": "textMuted", "line": "line", "line_strong": "lineStrong", "track": "track", "success": "success",
          "warning": "warning", "danger": "danger", "bg": "bg", "surface": "surface", "surface_raised": "surfaceRaised"}
    out = {}
    for name, part in zip(("밝음", "어두움"), re.split(r"\n\s+accent = Color\(", src)[1:3]):
        out[name] = {k: rgb(re.search(rf"\b{v} = Color\(0xFF([0-9A-F]{{6}})\)", part).group(1)) for k, v in kt.items()}
        out[name] |= {c: rgb(h) for c, h in zip(CHARTS, charts)}
    return out


def lum(c):
    f = lambda v: v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    r, g, b = (f(x / 255) for x in c)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def ratio(a, b):
    x, y = sorted((lum(a), lum(b)))
    return (y + 0.05) / (x + 0.05)


def over(top, alpha, below):
    return tuple(t * alpha + b * (1 - alpha) for t, b in zip(top, below))


def in_poly(pts, x, y):
    hit = False
    for (x1, y1), (x2, y2) in zip(pts, pts[1:] + pts[:1]):
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            hit = not hit
    return hit


def flat(cmds):
    """경로 → 닫힌 점 목록들(곡선은 12토막)."""
    subs, cur = [], []
    for c in cmds:
        op, n = c[0], c[1:]
        p = list(zip(n[::2], n[1::2]))
        if op == "M":
            cur = [p[0]]
            subs.append(cur)
        elif op == "L":
            cur.append(p[0])
        elif op in "CQ":
            b = [cur[-1], *p]
            for k in range(1, 13):
                t, q = k / 12, b
                while len(q) > 1:
                    q = [((1 - t) * u[0] + t * v[0], (1 - t) * u[1] + t * v[1]) for u, v in zip(q, q[1:])]
                cur.append(q[0])
    return subs


def inside(o, x, y):
    k = o["op"]
    if k == "rect":
        return o["x"] <= x <= o["x"] + o["w"] and o["y"] <= y <= o["y"] + o["h"]
    if k == "circle":
        return math.hypot(x - o["cx"], y - o["cy"]) <= o["r"]
    if k == "arc":
        sweep = 360 if o["to"] - o["from"] >= 360 else (o["to"] - o["from"]) % 360
        pts = [(o["cx"] + o["r"] * math.sin(math.radians(o["from"] + sweep * i / 60)),
                o["cy"] - o["r"] * math.cos(math.radians(o["from"] + sweep * i / 60))) for i in range(61)]
        return in_poly(pts + ([(o["cx"], o["cy"])] if o.get("pie") else []), x, y)
    if k == "poly":
        return in_poly([tuple(p) for p in o["points"]], x, y)
    if k == "path":
        return sum(in_poly(s, x, y) for s in flat(o["cmds"])) % 2 == 1
    return False


def points(o, w):
    scale = NARROW / w
    fs = SIZES[o.get("style", "label_small")]
    wide = sum(fs * (1.0 if unicodedata.east_asian_width(c) in "WF" else 0.58) for c in o["text"]) / scale
    high = fs * 0.8 / scale
    left = o["x"] - {"center": wide / 2, "end": wide}.get(o.get("anchor", "start"), 0)
    return [(left + wide * i / 4, o["y"] + high * (j - 1) / 2) for j in range(3) for i in range(5)]


def judge_canvas(cv, th):
    """글마다 (글, 색, 얹힌 면들, {테마: 가장 낮은 대비})."""
    w = cv["size"][0]
    rows = []
    for i, t in enumerate(cv["draw"]):
        if t["op"] != "text":
            continue
        pts, low, names = points(t, w), {}, []
        for o in cv["draw"]:
            if o["op"] not in ("text", "line") and o.get("fill") and any(inside(o, *p) for p in pts):
                n = o["fill"] + (f"({o['alpha']:g})" if o.get("alpha", 1) != 1 else "")
                if cv["draw"].index(o) > i:
                    n += "[글 뒤에 그려 덮음]"
                if not all(inside(o, *p) for p in pts):
                    n += "[일부]"
                names.append(n)
        for name, c in th.items():
            worst = 99
            for face in FACES:
                col = lambda k: c[face] if k == "paper" else c[k]
                for p in pts:
                    ink, below = None, c[face]
                    for j, o in enumerate(cv["draw"]):
                        if j == i:
                            ink = col(t.get("color", "text"))
                        elif o["op"] not in ("text", "line") and o.get("fill") and inside(o, *p):
                            a = o.get("alpha", 1)
                            below = over(col(o["fill"]), a, below)
                            ink = over(col(o["fill"]), a, ink) if ink else ink
                    worst = min(worst, ratio(ink, below))
            low[name] = worst
        rows.append((t["text"], t.get("color", "(비움=text)"), names or ["바탕"], low))
    return rows


def judge(text, th):
    uv = next((p for p in ("/opt/homebrew/bin/uv", os.path.expanduser("~/.local/bin/uv")) if os.path.exists(p)), "uv")
    r = subprocess.run([uv, "run", "--frozen", "--project", f"{dvops.APP}/server", "python", "-c", CHECK_PY], input=text,
                       cwd=f"{dvops.APP}/server", capture_output=True, text=True, timeout=120)
    if r.returncode:
        print((r.stdout + r.stderr).strip()[-2000:])
        return 2
    n = bad = 0
    for b in json.loads(r.stdout.strip().splitlines()[-1]):
        if b["errors"]:
            print(f"검사 오류({b['shape']}): {b['errors']}")
        for cv in b["canvas"]:
            n += 1
            print(f"그림 {cv['size']} {cv['desc'][:60]}")
            for t, color, names, low in judge_canvas(cv, th):
                ok = min(low.values()) >= NEED
                bad += not ok
                print(f"  {'  ' if ok else '✗ '}'{t}' 글 색 {color} · 면 {' → '.join(names)} · " + " · ".join(f"{k} {v:.2f}" for k, v in low.items()))
            boxes = [(o["text"], points(o, cv["size"][0])) for o in cv["draw"] if o["op"] == "text"]
            for k, (t1, p) in enumerate(boxes):
                for t2, q in boxes[k + 1:]:
                    dx = min(p[-1][0], q[-1][0]) - max(p[0][0], q[0][0])
                    dy = min(p[-1][1], q[-1][1]) - max(p[0][1], q[0][1])
                    if dx > 0 and dy > 0:
                        print(f"  ? 글끼리 겹침(어림 네모): '{t1}' × '{t2}' 가로 {dx:.1f} 세로 {dy:.1f}")
    print(f"그림 {n}개 · 4.5:1 모자란 글 {bad}개")
    return 2 if not n else 1 if bad else 0


def table(th):
    under = [("바탕", None, 1)] + [(f"{c} 25%", c, 0.25) for c in SERIES] + [(f"{c} 진함", c, 1) for c in SERIES]
    under += [(f"{c} 진함", c, 1) for c in ("text", "text_muted", "line", "line_strong", "track")]
    print("면 | " + " | ".join(f"{t}(밝음/어두움)" for t in TEXTS))
    for label, fill, a in under:
        cells = []
        for t in TEXTS:
            v = []
            for c in th.values():
                v.append(min(ratio(c[f] if t == "paper" else c[t], over(c[fill], a, c[f]) if fill else c[f]) for f in FACES))
            cells.append("/".join(f"{x:.1f}{'' if x >= NEED else '✗'}" for x in v))
        print(f"{label} | " + " | ".join(cells))
    return 0


def main(a):
    th = themes()
    if a[1:] == ["table"]:
        return table(th)
    if a[1:2] == ["judge"] and len(a) > 2:
        rc = 0
        for p in a[2:]:
            print(f"== {p}")
            with open(p, encoding="utf-8") as f:
                rc = max(rc, judge(f.read(), th))
        return rc
    if a[1:2] == ["nova"] and len(a) == 4:
        tid = a[2].removeprefix("moonlet.")
        out = os.path.join(dvops.HOME, "work", f"figure-{tid}") if hasattr(dvops, "HOME") else os.path.abspath(f"work/figure-{tid}")
        os.makedirs(out, exist_ok=True)
        with open(a[3], encoding="utf-8") as f:
            qs = json.load(f)
        rc = 0
        for i, q in enumerate(qs, 1):
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                dvops.cc_live_nova(tid, q)
            text = buf.getvalue()
            with open(os.path.join(out, f"{i}.txt"), "w", encoding="utf-8") as f:
                f.write(text)
            print(f"== {i} {q}")
            print("\n".join(ln for ln in text.splitlines() if ln.startswith(("에이전트:", "도구:", "턴 끝:", "세션"))) + "\n" + text.splitlines()[-1])
            rc = max(rc, judge(text, th))
        return rc
    if a[1:2] in (["griffin"], ["tfmod"]) and len(a) == 4:
        kind, tid = a[1], a[2].removeprefix("moonlet.")
        out = os.path.join(dvops.HOME, "work", f"figure-{tid}")
        os.makedirs(out, exist_ok=True)
        with open(a[3], encoding="utf-8") as f:
            qs = json.load(f)
        if kind == "griffin":
            import dvops_figgriffin
            texts = dvops_figgriffin.ask_all(tid, qs)
        else:
            texts = []
            for q in qs:
                buf = io.StringIO()
                with contextlib.redirect_stdout(buf):
                    dvops.cc_live_tfmod(tid, q)
                texts.append(buf.getvalue())
        rc = 0 if len(texts) == len(qs) else 2
        for i, (q, text) in enumerate(zip(qs, texts), 1):
            with open(os.path.join(out, f"{kind}-{i}.txt"), "w", encoding="utf-8") as f:
                f.write(text)
            print(f"== {kind} {i} {q}")
            print("\n".join(ln for ln in text.splitlines() if ln.startswith(("모델:", "도구:", "턴 끝:", "승인", "세션"))))
            rc = max(rc, judge(text, th))
        return rc
    print(__doc__)
    return 2
