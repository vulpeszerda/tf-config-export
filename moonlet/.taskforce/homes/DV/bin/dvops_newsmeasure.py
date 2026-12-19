"""DV-1854: 브리핑 새 이슈가 단계마다 얼마나 빠지는지 재기(moonlet.db mode=ro, 집주인 것만).

  news-measure runs            — 회차별: 시작·끝·상태·받은 기사·출처 실패·한도 걸린 출처(새 기사 30개)·상태별 카드·단계별 시간
  news-measure funnel          — 회차×관점: 본 기사·버린 기사(신호 제외)·열린 이슈에 붙은 기사·새 이슈·통과·자리·스냅샷·화면
  news-measure sim             — 자리·기준·화면 줄 수를 바꿨을 때 새 이슈 수(되살린 점수로 추정, 실제 통과·남김 수와 맞춰 봄)
  news-measure repeat          — 이슈가 몇 회차에 되풀이해 실렸나, 같은 회차 상태 비율
  news-measure opens           — 집주인이 브리핑을 연 시각마다 보인 회차의 나이·새 이슈 수·앞서 연 뒤 새로 생긴 것
  news-measure attached [n]    — 열린 이슈에 붙은 새 기사 표본(원제 ↔ 이슈 제목)
  news-measure dropped [n]     — 버려진 기사(신호 아님) 표본
  news-measure errors          — 성공 못 한 회차의 오류 글 원문(DV-1872: 한도 글에서 풀리는 시각을 읽는 꼴)
  news-measure after <run> [n] — DV-1872: 그 run부터 성공 회차의 처음 실린 카드·why 빈 카드·토큰과 실제 피드. n개가 안 되면 1(waits용)
  news-measure backlog         — DV-2003: 한도로 밀린 국내경제 478건이 들어갔나·아주 빠졌나, 회차 27부터 한도 실패분. 판가름 전이면 1(waits용)
  news-measure lost            — 새 이슈로 생겼는데 카드가 못 된 것: 이유별 수와 예
"""

import json
import sqlite3
import sys
from collections import Counter, defaultdict
from datetime import datetime, timedelta

DB = "file:/Users/stella/srv/moonlet/data/moonlet.db?mode=ro"
CFG = "/Users/stella/srv/moonlet/data/news/config.json"
KST = timedelta(hours=9)
PS = ("kr_econ", "world_econ", "ai", "android", "real_estate")


def _t(s):
    return datetime.fromisoformat(str(s)[:19]) if s else None


def _k(t, f="%m-%d %H:%M"):
    return (t + KST).strftime(f) if t else "-"


class D:
    def __init__(self):
        self.db = sqlite3.connect(DB, uri=True)
        self.cfg = json.load(open(CFG, encoding="utf-8"))
        self.trust = {s["id"]: max(-.5, min(.5, float(s.get("trust", 0)))) for s in self.cfg["sources"]}
        q = self.db.execute
        self.runs = [dict(id=r[0], slot=_t(r[1]), start=_t(r[2]), end=_t(r[3]), status=r[4], kind=r[5], sources=json.loads(r[6] or "{}"),
                          stats=json.loads(r[7] or "{}"), usage=json.loads(r[8] or "{}"), error=r[9])
                     for r in q("select id,slot_at,started_at,finished_at,status,error_kind,sources,stats,usage,error from news_runs order by slot_at")]
        self.ok = [r for r in self.runs if r["status"] == "ok"]
        self.issues = {r[0]: dict(id=r[0], p=r[1], anchor=r[2], title=r[3], version=r[4], score=r[5], first=_t(r[6]), prog=_t(r[7]), last=_t(r[8]))
                       for r in q("select id,perspective,anchor_title,title_ko,version,score,first_seen_at,last_progress_at,last_article_at from news_issues")}
        self.arts = [dict(id=r[0], src=r[1], p=r[2], title=r[3], pub=_t(r[4]), fetched=_t(r[5]), sig=r[6], scored=_t(r[7]), issue=r[8])
                     for r in q("select id,source,perspective,title,published_at,fetched_at,signal_only,scored_at,issue_id from news_articles")]
        self.by_issue = defaultdict(list)
        for a in self.arts:
            if a["issue"]:
                self.by_issue[a["issue"]].append(a)
        self.items = defaultdict(list)
        for rid, iid, rank, score, p, st in q("select run_id,issue_id,rank,score,perspective,state from news_run_items order by run_id,rank"):
            self.items[rid].append(dict(i=iid, rank=rank, score=score, p=p, st=st))
        owner = [r[0] for r in q("select id from users where is_owner")]
        if len(owner) != 1:
            raise SystemExit(f"집주인 계정이 하나가 아님: {len(owner)}")
        self.owner = owner[0]
        self.ui = {r[0]: dict(read=_t(r[1]), rv=r[2], skipped=r[3], hidden=r[4]) for r in q(
            "select issue_id,read_at,read_version,skipped,hidden from news_user_issue where user_id=?", (self.owner,))}
        # 회차의 pipeline.now = 그 회차에 붙인 scored_at(시작 직후). 시작 시각 ±120초로 맞춘다
        for r in self.runs:
            c = Counter(a["scored"] for a in self.arts if a["scored"] and abs((a["scored"] - r["start"]).total_seconds()) <= 120)
            r["now"] = c.most_common(1)[0][0] if c else r["start"]

    def value(self, iid, now):
        """회차 시각의 보정 점수를 되살린다(이슈 점수는 지금 값 — 나중에 바뀐 이슈는 어림)."""
        g = [a for a in self.by_issue[iid] if a["scored"] and a["scored"] <= now]
        if not g:
            return None
        real = [a for a in g if not a["sig"]] or g
        fresh = sum(1 for a in g if (a["pub"] or a["fetched"]) >= now - timedelta(hours=2))
        return (self.issues[iid]["score"] + min(1.5, .5 * (len({a["src"] for a in g}) - 1))
                + sum(self.trust.get(a["src"], 0) for a in real) / len(real) + (.5 if fresh >= 3 else .25 if fresh >= 2 else 0))

    def open_at(self, now):
        lo = now - timedelta(hours=self.cfg["open_hours"])
        out = defaultdict(list)
        for iid, i in self.issues.items():
            if any(a["scored"] and lo <= a["scored"] <= now for a in self.by_issue[iid]):
                out[i["p"]].append(iid)
        return out

    def new_at(self, r):
        return [i for i in self.issues.values() if i["first"] == r["now"]]

    def screen(self, r, limit=30, per=None):
        """회차가 막 나왔을 때 집주인 화면(새 것 먼저, 관심 없음 뺌, 읽은 판 접음) — 어림: 점수 감쇠는 '이 회차 전 마지막 진전'으로."""
        hidden = {k for k, v in self.ui.items() if v["hidden"]}
        fresh, rest, seen = [], [], 0
        slots = [x["slot"] for x in self.ok if x["slot"] <= r["slot"]]
        for it in self.items[r["id"]]:
            if it["i"] in hidden:
                continue
            if it["st"] == "new":
                fresh.append((it["score"], it))
                continue
            prog = self.issues[it["i"]]["first"]
            for x in self.ok:
                if x["slot"] > r["slot"]:
                    break
                if any(j["i"] == it["i"] and j["st"] == "update" for j in self.items[x["id"]]):
                    prog = x["now"]
            u = self.ui.get(it["i"])
            if u and u["read"] and prog <= u["read"] <= r["now"]:
                seen += 1
                continue
            n = sum(1 for s in slots if s >= prog - timedelta(minutes=30))
            rest.append((it["score"] * .85 ** max(0, n - 1), it))
        fresh.sort(key=lambda x: -x[0])
        rest.sort(key=lambda x: -x[0])
        return [x[1] for x in fresh], [x[1] for x in rest], seen


def runs(d):
    prev = None
    for r in d.runs:
        st = r["stats"]
        bad = [f"{k}" for k, v in r["sources"].items() if not v.get("ok", True)]
        cap = [k for k, v in r["sources"].items() if v.get("new", 0) >= d.cfg["per_source_max"]]
        c = Counter(i["st"] for i in d.items[r["id"]])
        print(f"run {r['id']}\t{_k(r['slot'])}\t시작 {_k(r['start'], '%H:%M:%S')} 끝 {_k(r['end'], '%H:%M:%S')}\t{r['status']}/{r['kind'] or '-'}\t"
              f"받은 {st.get('collected', '-')}\t출처실패 {bad or 0}\t30개꽉 {cap or 0}\t후보 {st.get('candidates', '-')} 합침 {st.get('merged_same_event', '-')}"
              f"\tnew {c['new']} update {c['update']} same {c['same']}\t초 {st.get('seconds', '-')}")
        prev = r
    n = [a for a in d.arts if not a["scored"]]
    print("scored_at 빈 기사(아직 안 본 것):", len(n), Counter(_k(a["fetched"]) for a in n).most_common(8))
    now = datetime.utcnow()
    print("36시간 지나 영영 못 본 것:", sum(1 for a in n if a["fetched"] < now - timedelta(hours=36)))
    print("기간", _k(d.runs[0]["slot"]), _k(d.runs[-1]["slot"]), "기사", len(d.arts), "신호", sum(1 for a in d.arts if a["sig"]), "이슈", len(d.issues))


def funnel(d, out=None):
    tot = defaultdict(Counter)
    rows = []
    for r in d.ok:
        arts = [a for a in d.arts if a["scored"] == r["now"]]
        new = d.new_at(r)
        items = {i["i"]: i for i in d.items[r["id"]]}
        fresh, rest, seen = d.screen(r)
        shown = {i["i"] for i in fresh[:30]}
        line = Counter()
        per = {}
        for p in PS:
            pa = [a for a in arts if a["p"] == p]
            ps = r["stats"].get("perspectives", {}).get(p, {})
            c = Counter()
            c["기사"] = len(pa)
            c["신호"] = sum(1 for a in pa if a["sig"])
            c["버림_일반"] = sum(1 for a in pa if not a["issue"] and not a["sig"])
            c["버림_신호"] = sum(1 for a in pa if not a["issue"] and a["sig"])
            c["옛이슈에"] = sum(1 for a in pa if a["issue"] and d.issues[a["issue"]]["first"] < r["now"])
            c["새이슈기사"] = sum(1 for a in pa if a["issue"] and d.issues[a["issue"]]["first"] == r["now"])
            c["새이슈"] = sum(1 for i in new if i["p"] == p)
            c["stat새이슈"] = ps.get("new_issues", 0)
            c["열린"] = ps.get("open_issues", 0)
            c["통과"] = ps.get("passed", 0)
            c["남김"] = ps.get("kept", 0)
            c["새카드"] = sum(1 for i in items.values() if i["p"] == p and i["st"] == "new")
            c["업뎃카드"] = sum(1 for i in items.values() if i["p"] == p and i["st"] == "update")
            c["같은카드"] = sum(1 for i in items.values() if i["p"] == p and i["st"] == "same")
            c["화면새"] = sum(1 for i in new if i["p"] == p and i["id"] in shown)
            per[p] = c
            line.update(c)
            tot[p].update(c)
        line["관심없음"] = line["새카드"] - len(fresh)
        line["화면옛"] = len(rest[: max(0, 30 - len(fresh))])
        line["읽음접힘"] = seen
        rows.append((r, line, per))
        tot["합"].update(line)
        print(f"run {r['id']} {_k(r['slot'])}  " + " ".join(f"{k}{v}" for k, v in line.items()))
        for p in PS:
            print("     ", p.ljust(11), " ".join(f"{k}{v}" for k, v in per[p].items()))
    print("=== 합계")
    for k, c in tot.items():
        print(k.ljust(11), " ".join(f"{a}{b}" for a, b in c.items()))
    return rows, tot


def lost(d, show=12):
    """새 이슈 → 카드 못 됨의 이유."""
    per_run = []
    ex = defaultdict(list)
    for r in d.ok:
        items = {i["i"] for i in d.items[r["id"]]}
        c = Counter()
        c["new"] = 0
        for i in d.new_at(r):
            c["new"] += 1
            v = d.value(i["id"], r["now"])
            if i["id"] in items:
                c["카드"] += 1
                continue
            ps = r["stats"]["perspectives"][i["p"]]
            why = "기준점 미달" if v is None or v < d.cfg["min_score"] else "자리 밀림/합침" if ps["passed"] > ps["kept"] else "합침"
            c[why] += 1
            ex[why].append((r, i, v))
            if why == "기준점 미달":
                c["  4점대"] += v is not None and v >= 4
        per_run.append((r, c))
        print(f"run {r['id']} {_k(r['slot'])} per_persp남김 {[r['stats']['perspectives'][p].get('kept') for p in PS if p in r['stats']['perspectives']]} {dict(c)} AI합침 {r['stats'].get('merged_same_event')}")
    for w, rows in ex.items():
        print("==", w, len(rows))
        rows = rows[-200:]
        for r, i, v in rows[:: max(1, len(rows) // show)][:show]:
            print(f"   run {r['id']} [{i['p']}] {v:.2f}(점수 {i['score']}) {i['anchor'][:90]}")
    later = sum(1 for rows in ex.values() for r, i, v in rows if any(i["id"] in {x["i"] for x in d.items[q["id"]]} for q in d.ok if q["slot"] > r["slot"]))
    print("뒤 회차에 카드가 된 것:", later, "/", sum(len(v) for v in ex.values()))
    print("뒤 회차에 카드가 되면 그때 상태:", Counter(
        next(x["st"] for q in d.ok if q["slot"] > r["slot"] for x in d.items[q["id"]] if x["i"] == i["id"])
        for rows in ex.values() for r, i, v in rows
        if any(i["id"] in {x["i"] for x in d.items[q["id"]]} for q in d.ok if q["slot"] > r["slot"])))


def sim(d, frm=0):
    """되살린 점수로 자리 배정을 다시 해 본다. 실제 통과·남김·새카드와 맞는지 먼저 보인다."""
    variants = {"지금": dict(), "새 것 먼저(자리 그대로)": dict(first=True), "min_score 4": dict(mn=4.0), "자리 30·상한 150": dict(per=30, total=150),
                "옛 것 자리 감쇠 0.85": dict(decay=.85), "열린 시간 24": dict(oh=24), "열린 시간 12": dict(oh=12),
                "자리 30·상한 100": dict(per=30, total=100), "자리 30·상한 100·min 4": dict(per=30, total=100, mn=4.0), "자리 40·상한 200": dict(per=40, total=200), "새 자리 10칸 먼저": dict(quota=10), "감쇠 0.85+min 4": dict(decay=.85, mn=4.0),
                "새 것 먼저+min 4.5": dict(first=True, mn=4.5), "새 것 먼저+min 4": dict(first=True, mn=4.0), "새 것 제한 없음(min 5)": dict(free=True), "새 것 제한 없음(min 4)": dict(free=True, mn=4.0)}
    acc = defaultdict(list)
    for r in d.ok:
        if r["id"] < frm:
            continue
        per0 = 20 if r["id"] >= 11 else 12
        tot0 = 100 if r["id"] >= 11 else 60
        op = d.open_at(r["now"])
        newids = {i["id"] for i in d.new_at(r)}
        act = sum(1 for x in d.items[r["id"]] if x["st"] == "new")
        acc["실제 새카드"].append(act)
        acc["실제 통과"].append(sum(v.get("passed", 0) for v in r["stats"]["perspectives"].values()))
        acc["되살린 통과"].append(sum(1 for p in PS for i in op[p] if (d.value(i, r["now"]) or 0) >= 5))
        acc["새 이슈"].append(len(newids))
        hid = {k for k, v in d.ui.items() if v["hidden"]}
        for name, o in variants.items():
            ch = []
            for p in PS:
                lo = r["now"] - timedelta(hours=o.get("oh", 36))
                rows = [(d.value(i, r["now"]) or 0, i) for i in op[p] if any(a["scored"] and lo <= a["scored"] <= r["now"] for a in d.by_issue[i])]
                rows = [x for x in rows if x[0] >= o.get("mn", 5.0)]
                if o.get("decay"):  # 앉히는 순서만 감쇠한다(기준점은 원 점수)
                    age = lambda i: sum(1 for x in d.ok if d.issues[i]["first"] < x["now"] <= r["now"])
                    rows = [(v * o["decay"] ** age(i), i) for v, i in rows]
                rows.sort(key=lambda x: (-(x[1] in newids) if o.get("first") or o.get("free") else 0, -x[0]))
                per = o.get("per", per0)
                if o.get("free"):
                    per = max(per, sum(1 for x in rows if x[1] in newids))
                if o.get("quota"):
                    nw = [x for x in rows if x[1] in newids][:o["quota"]]
                    rows = nw + [x for x in rows if x not in nw]
                ch += rows[:per]
            ch.sort(key=lambda x: -x[0])
            cap = 9999 if o.get("free") else o.get("total", tot0)
            ch = ch[:cap]
            n = [i for _, i in ch if i in newids]
            acc[name + " · 카드"].append(len(ch))
            acc[name + " · 새카드"].append(len(n))
            acc[name + " · 화면30 새"].append(min(30, sum(1 for i in n if i not in hid)))
            acc[name + " · 화면 제한 없음 새"].append(sum(1 for i in n if i not in hid))
    print("회차", [r["id"] for r in d.ok if r["id"] >= frm])
    for k, v in acc.items():
        print(k.ljust(34), f"평균 {sum(v) / len(v):.1f}", v)


def repeat(d):
    n = Counter(x["i"] for r in d.ok for x in d.items[r["id"]])
    print("이슈당 실린 회차 수 분포(전체):", sorted(Counter(n.values()).items()))
    print("실린 이슈", len(n), "카드", sum(n.values()), "이슈당 평균", round(sum(n.values()) / len(n), 2))
    old = {i for i in n if d.issues[i]["first"] < d.ok[-1]["now"] - timedelta(hours=36)}
    print("36시간 지난 이슈만:", sorted(Counter(n[i] for i in old).items()), "평균", round(sum(n[i] for i in old) / max(1, len(old)), 2))
    c = Counter(x["st"] for r in d.ok for x in d.items[r["id"]])
    print("상태:", c)
    recent = d.ok[-6:]
    for lim, rs in (("전체", d.ok), ("최근 6", recent)):
        top = Counter()
        for r in rs:
            f, o, _ = d.screen(r)
            for x in (f + o)[:30]:
                top[x["st"]] += 1
        print("화면 30개 상태", lim, top)
    ever, scr = set(), set()
    for r in d.ok:
        f, o, _ = d.screen(r)
        top = [x for x in (f + o)[:30]]
        a = [x for x in d.items[r["id"]] if x["i"] not in ever]
        b = [x for x in top if x["i"] not in scr]
        print(f"run {r['id']} {_k(r['slot'])} 카드 처음 실림 {len(a)} {dict(Counter(x['st'] for x in a))} · 화면30 처음 보임 {len(b)} {dict(Counter(x['st'] for x in b))}"
              f" · 화면 관점별 {dict(Counter(x['p'] for x in top))}")
        ever |= {x["i"] for x in d.items[r["id"]]}
        scr |= {x["i"] for x in top}
    print("안 본 기사(scored 빈) 관점별", Counter(a["p"] for a in d.arts if not a["scored"]), "오래된 순 36시간 남은 시각",
          sorted({_k(a["fetched"] + timedelta(hours=36)) for a in d.arts if not a["scored"]}))
    for r in d.ok[-8:]:
        prev = d.ok[d.ok.index(r) - 1]
        a, b = {x["i"] for x in d.items[r["id"]]}, {x["i"] for x in d.items[prev["id"]]}
        f, o, seen = d.screen(r)
        pf, po, _ = d.screen(prev)
        sa, sb = {x["i"] for x in (f + o)[:30]}, {x["i"] for x in (pf + po)[:30]}
        print(f"run {r['id']} 앞 회차와 겹침: 카드 {len(a & b)}/{len(a)} · 화면 30개 {len(sa & sb)}/{len(sa)} · 접힌 읽음 {seen}")


def opens(d):
    rows = d.db.execute("select at,name,target,detail,platform,app_version from usage_events where user_id=? and at >= ? and "
                        "(target='news' or target like 'news/%') order by at", (d.owner, str(d.runs[0]["slot"] - timedelta(hours=2)))).fetchall()
    print("이용 기록 종류:", Counter((r[1], r[2], r[3]) for r in rows).most_common(20))
    last = None
    vis, acc = [], Counter()
    for at, name, target, detail, plat, ver in rows:
        if name not in ("screen",) or target != "news":
            continue
        t = _t(at)
        if vis and t - vis[-1]["end"] < timedelta(minutes=10):
            vis[-1]["end"] = t
            vis[-1]["n"] += 1
            continue
        vis.append(dict(start=t, end=t, n=1, plat=plat))
    print("연 묶음(10분 안은 한 번):", len(vis))
    for v in vis:
        r = next((x for x in reversed(d.ok) if x["end"] and x["end"] <= v["start"]), None)
        if r is None:
            continue
        f, o, seen = d.screen(r)
        same = last is not None and last == r["id"]
        due = [x for x in d.runs if x["slot"] <= v["start"] and x["slot"] > r["slot"]]
        print(f"{_k(v['start'])} {v['plat']} x{v['n']}\t회차 run {r['id']} {_k(r['slot'], '%H:%M')} (나이 {(v['start'] - r['slot']).total_seconds() / 3600:.1f}시간)"
              f"\t새 {min(30, len(f))}/{len(f)}\t{'앞서 연 회차 그대로(새것 0)' if same else '새 회차'}\t못 나온 회차 {[(_k(x['slot'], '%H'), x['status']) for x in due] or 0}")
        last = r["id"]
        k = "11-24 07시부터" if v["start"] + KST >= datetime(2026, 11, 24, 7) else "그 전"
        acc[k, "연 묶음"] += 1
        acc[k, "앞서 본 회차 그대로"] += same
        acc[k, "회차가 빠진 채"] += bool(due)
        acc[k, "새 기사 5개 이하"] += len(f) <= 5
    print(dict(acc))


def attached(d, n=40):
    rows = [(r, a) for r in d.ok[-8:] for a in d.arts if a["scored"] == r["now"] and a["issue"] and d.issues[a["issue"]]["first"] < r["now"]]
    print("최근 8회차 열린 이슈에 붙은 기사", len(rows))
    for r, a in rows[:: max(1, len(rows) // n)][:n]:
        i = d.issues[a["issue"]]
        st = next((x["st"] for x in d.items[r["id"]] if x["i"] == i["id"]), "카드 아님")
        print(f"run {r['id']} [{a['p']}/{st}{'/신호' if a['sig'] else ''}] {a['title'][:80]}\n      → 이슈 {i['id']}(판 {i['version']}, 기사 {len(d.by_issue[i['id']])}): {(i['title'] or i['anchor'])[:70]}  | 원제 {i['anchor'][:70]}")


def dropped(d, n=40):
    rows = [(r, a) for r in d.ok[-8:] for a in d.arts if a["scored"] == r["now"] and not a["issue"] and not a["sig"]]
    print("최근 8회차 버린 기사(신호 아님)", len(rows), Counter(a["p"] for _, a in rows))
    for r, a in rows[:: max(1, len(rows) // n)][:n]:
        print(f"run {r['id']} [{a['p']}] {a['src']}: {a['title'][:100]}")


def sources(d):
    """출처별: 본 기사·버린 기사·카드가 된 이슈에 든 기사, 회차 단계별 토큰."""
    cards = {x["i"] for r in d.ok for x in d.items[r["id"]]}
    c = defaultdict(Counter)
    for a in d.arts:
        k = c[a["p"], a["src"]]
        k["전체"] += 1
        if not a["scored"]:
            k["안 봄"] += 1
        elif not a["issue"]:
            k["버림"] += 1
        else:
            k["이슈"] += 1
            k["카드 이슈"] += a["issue"] in cards
    for (p, s), k in sorted(c.items(), key=lambda x: (x[0][0], -x[1]["전체"])):
        print(p.ljust(12), s.ljust(22), dict(k))
    print("--- kr_econ 회차마다: 들어온 기사 / 본 기사(상한 150)")
    for r in d.runs:
        print(r["id"], _k(r["slot"]), sum(1 for a in d.arts if a["p"] == "kr_econ" and a["fetched"] == r["now"]),
              sum(1 for a in d.arts if a["p"] == "kr_econ" and a["scored"] == r["now"] and r["status"] == "ok"))
    print("--- 단계별 토큰(입력 캐시 포함/출력)·호출, 회차 11부터")
    t = defaultdict(Counter)
    for r in d.ok:
        if r["id"] >= 11:
            for k, v in r["usage"].items():
                t[k].update(calls=v["calls"], inp=v["input_tokens"] + v["cache_read"] + v["cache_write"], out=v["output_tokens"], n=1)
    for k, v in t.items():
        print(k, {a: round(b / max(1, sum(1 for r in d.ok if r["id"] >= 11)), 1) for a, b in v.items()})


def html(d, path):
    """회차별·관점별 표(단일 HTML). 숫자는 위 함수들과 같은 계산."""
    names = {p: v["label"] for p, v in d.cfg["perspectives"].items()}
    rows, per_rows, ever = [], [], set()
    for r in d.runs:
        if r["status"] != "ok":
            why = "구독 한도" if r["kind"] == "limit" else "배포 재시작으로 끊김" if r["status"] == "running" else r["kind"]
            rows.append(f"<tr class=bad><td>{_k(r['slot'])}<td>{r['id']}<td>{why}<td>{r['stats'].get('collected', '-')}<td colspan=9>만들지 못함</tr>")
            continue
        new = d.new_at(r)
        ids = {i["id"] for i in new}
        p5 = sum(1 for i in new if (d.value(i["id"], r["now"]) or 0) >= 5)
        st = Counter(x["st"] for x in d.items[r["id"]])
        f, o, seen = d.screen(r)
        top = Counter(x["st"] for x in (f + o)[:30])
        first = sum(1 for x in d.items[r["id"]] if x["i"] not in ever)
        ever |= {x["i"] for x in d.items[r["id"]]}
        seen_arts = [a for a in d.arts if a["scored"] == r["now"]]
        rows.append(f"<tr><td>{_k(r['slot'])}<td>{r['id']}<td>나옴<td>{r['stats']['collected']}<td>{len(seen_arts)}<td>{sum(1 for a in seen_arts if a['issue'])}"
                    f"<td>{len(ids)}<td>{p5}<td class=k>{st['new']}<td class=k>{top['new']}<td>{st['update']} / {st['same']}<td>{top['update']} / {top['same']}<td>{first}</tr>")
        cells = ""
        for p in PS:
            n = [i for i in new if i["p"] == p]
            c = sum(1 for x in d.items[r["id"]] if x["p"] == p and x["st"] == "new")
            t = sum(1 for x in f[:30] if x["p"] == p)
            cells += f"<td>{len(n)} → {sum(1 for i in n if (d.value(i['id'], r['now']) or 0) >= 5)} → {c} → <b>{t}</b>"
        per_rows.append(f"<tr><td>{_k(r['slot'])}{cells}</tr>")
    doc = ("<!doctype html><meta charset=utf-8><title>DV-1854 브리핑 새 소식 재기</title><style>body{font:14px/1.5 sans-serif;margin:24px;max-width:1150px}"
           "table{border-collapse:collapse;margin:8px 0 28px}td,th{border:1px solid #bbb;padding:3px 8px;text-align:right}td:first-child{text-align:left}"
           ".bad td{background:#fbe3e0;text-align:left}.k{background:#e6f0ff;font-weight:bold}th{background:#eee}</style>"
           "<h1>브리핑 새 소식이 단계마다 얼마나 남나</h1><p>회차는 한국 시각. 새 이슈 = 그 회차에 처음 생긴 같은 사건 묶음. "
           "‘5점 넘음’은 기록으로 되살린 어림값(실제 통과 수와 회차당 평균 1 이내로 맞음). 화면 = 집주인이 그 회차가 막 나왔을 때 볼 30개(회차 1을 빼면 새 것은 잘리지 않음).</p>"
           "<h2>회차별</h2><table><tr><th>회차<th>번호<th>결과<th>받은 새 기사<th>AI가 본 기사<th>이슈에 묶인 기사<th>새 이슈<th>그중 5점 넘음<th>순위에 실린 새 이슈<th>화면의 새 이슈"
           "<th>실림 업데이트/같은 소식<th>화면 업데이트/같은 소식<th>처음 실린 카드(모든 표시)</tr>" + "".join(rows) +
           "</table><h2>관점별: 새 이슈 → 5점 넘음 → 순위에 실림 → 화면</h2><table><tr><th>회차" + "".join(f"<th>{names.get(p, p)}" for p in PS) + "</tr>" + "".join(per_rows) + "</table>")
    open(path, "w", encoding="utf-8").write(doc)
    print(path, len(doc))


def errors(d):
    for r in d.runs:
        if r["status"] != "ok":
            print(r["id"], _k(r["slot"]), r["status"], r["kind"], repr(r["error"]))


FEED_PY = """
import json, sys, time
from collections import Counter
from sqlalchemy import text
from moonlet_server.db import Database
from moonlet_server.news import feed
db = Database("sqlite:///file:/Users/stella/srv/moonlet/data/moonlet.db?mode=ro&uri=true")
cfg = json.load(open(sys.argv[1], encoding="utf-8"))
with db.open() as s:
    owner = s.execute(text("select id from users where is_owner")).scalar_one()
    ok = [r[0] for r in s.execute(text("select id from news_runs where status='ok' order by slot_at"))]
picks = [r for r in ok if r >= int(sys.argv[2])]
for rid in picks:
    t = time.perf_counter()
    f = feed.build_feed(db, owner, cfg, run_id=rid, pages=1)
    ms = (time.perf_counter() - t) * 1000
    mine = [c for c in f["items"] if c["run_id"] == rid]
    print(f"run {rid} 머리 줄 새 소식 {f['run']['new']} 업데이트 {f['run']['update']} · 첫 쪽 {len(f['items'])}장 "
          f"맨 위 묶음 {dict(Counter(c['state'] for c in mine))} · why 없는 카드(첫 쪽) {sum(not c['why'] for c in f['items'])} "
          f"· 더 있나 {f['more']} · {ms:.0f}ms · 칩 {f['fresh']}")
ids, page = [], 0
while True:
    page += 1
    f = feed.build_feed(db, owner, cfg, pages=page)
    ids = [c["issue_id"] for c in f["items"]]
    if not f["more"]:
        break
print(f"지금 피드 끝까지 {page}쪽 {len(ids)}장 · 겹침 {len(ids) - len(set(ids))} · 읽음 {sum(c['read'] for c in f['items'])} · 안내 {f['notice']}")
"""


def after(d, frm, need=0):
    """run frm부터 성공 회차: 처음 실린 카드·why 없는 카드·단계별 토큰, 그리고 배포 클론 코드로 그린 집주인 피드(읽기 전용).
    need를 주면 성공 회차가 그만큼 없을 때 1(waits용)."""
    import os
    import subprocess
    rs = [r for r in d.ok if r["id"] >= frm]
    if len(rs) < need:
        print(f"성공 회차 {len(rs)}/{need} — 아직")
        return 1
    why = dict(d.db.execute("select id, coalesce(why_ko,'') from news_issues"))
    ever = {x["i"] for r in d.ok if r["id"] < frm for x in d.items[r["id"]]}
    for r in rs:
        it = [x["i"] for x in d.items[r["id"]]]
        first = [i for i in it if i not in ever]
        ever |= set(it)
        u = {k: (v["calls"], v["input_tokens"] + v["cache_read"] + v["cache_write"], v["output_tokens"]) for k, v in r["usage"].items()}
        print(f"run {r['id']} {_k(r['slot'])} 카드 {len(it)} 상태 {dict(Counter(x['st'] for x in d.items[r['id']]))} 처음 실림 {len(first)} "
              f"· why 빈 카드 {sum(not why.get(i, '').strip() for i in it)} · retry {r['stats'].get('retry')}\n    토큰(호출,입력,출력) {u}")
    app = "/Users/stella/srv/moonlet/app/server"
    uv = next((p for p in ("/opt/homebrew/bin/uv", os.path.expanduser("~/.local/bin/uv")) if os.path.exists(p)), "uv")
    p = subprocess.run([uv, "run", "--frozen", "--no-sync", "--project", app, "python", "-c", FEED_PY, CFG, str(frm)],
                       cwd=app, capture_output=True, text=True, timeout=120)
    print(p.stdout.strip() or p.stderr.strip()[-800:])
    return p.returncode


def backlog(d):
    """한도로 밀린 국내경제 478건(회차 21·22·24·25가 받고 회차 26까지 안 묶인 것)과 회차 27부터의 한도 실패분(DV-2003).
    받은 회차 = 기준 시각 10분 전이 받은 시각보다 앞인 마지막 회차(다시 만들면 started_at이 바뀌어 시작 시각으로 잇지 않는다).
    478건과 11-27 07시 회차까지의 한도 실패분이 모두 판가름났고, 회차 27부터 성공이 3개면 0, 아니면 1(waits용)."""
    now, span = datetime.utcnow(), timedelta(hours=d.cfg["open_hours"])
    lead = timedelta(minutes=d.cfg["lead_minutes"], seconds=60)
    by_now = {r["now"]: r["id"] for r in d.ok}
    cut = next(r["now"] for r in d.runs if r["id"] == 26)
    got = defaultdict(list)
    for a in d.arts:
        if a["p"] == "kr_econ":
            owner = [r["id"] for r in d.runs if r["slot"] - lead <= a["fetched"]]
            if owner:
                got[owner[-1]].append(a)

    def line(rid, g):
        done = Counter(by_now.get(a["scored"], _k(a["scored"])) for a in g if a["scored"])
        lost = sum(1 for a in g if not a["scored"] and a["fetched"] < now - span)
        left = sum(1 for a in g if not a["scored"]) - lost
        last = max((a["fetched"] for a in g), default=None)
        print(f"  회차 {rid}: {len(g)}건 → 들어감 {sum(done.values())} {dict(done)} · 아주 빠짐 {lost} · 남음 {left}"
              f" · 36시간 끝 {_k(last + span) if last else '-'}")
        return len(g), sum(done.values()), lost, left

    print("지금", _k(now), "· 밀린 것(회차 26까지 안 묶인 국내경제)")
    old = [line(i, [a for a in got[i] if not a["scored"] or a["scored"] > cut]) for i in (21, 22, 24, 25)]
    tot = [sum(x) for x in zip(*old)]
    print(f"  합 {tot[0]}(478이어야 함) · 들어감 {tot[1]} · 아주 빠짐 {tot[2]} · 남음 {tot[3]} · 절반 239 넘음: {tot[2] > 239}")
    print("참고(478 밖)")
    for i in (15, 16, 20):
        line(i, [a for a in got[i] if not a["scored"] or a["scored"] > cut])
    print("회차 27부터 한도 실패(다시 만들어 성공한 것 포함)")
    lim = [r for r in d.runs if r["id"] >= 27 and (r["kind"] == "limit" or r["stats"].get("retry"))]
    new = {r["id"]: line(r["id"], got[r["id"]]) for r in lim}
    print(f"  한도 회차 {len(lim)}개 · 아주 빠짐 합 {sum(v[2] for v in new.values())} · 남음 합 {sum(v[3] for v in new.values())}")
    print("회차 27부터 국내경제: 상태 · 받은 새 기사 · 묶은 수(150이면 상한)")
    for r in d.runs:
        if r["id"] >= 27:
            print(f"  회차 {r['id']} {_k(r['slot'])} {r['status']}/{r['kind'] or '-'} · 받은 {len(got[r['id']])} · "
                  f"묶은 {sum(1 for v in d.arts if v['p'] == 'kr_econ' and r['status'] == 'ok' and v['scored'] == r['now'])}")
    ok3 = sum(1 for r in d.ok if r["id"] >= 27) >= 3
    edge = datetime(2026, 11, 27, 7) - KST
    wait = tot[3] + sum(new[r["id"]][3] for r in lim if r["slot"] <= edge)
    busy = any(not r["end"] for r in d.runs[-1:])
    print(f"판가름: 남음 {wait} · 성공 3개 {ok3} · 도는 회차 {busy}")
    return 0 if ok3 and not wait and not busy else 1


def main(a):
    d = D()
    if a[:1] == ["backlog"]:
        return backlog(d)
    if a[:1] == ["after"]:
        return after(d, *[int(x) for x in a[1:]])
    if a[:1] == ["errors"]:
        errors(d)
        return 0
    if a[:1] == ["html"]:
        html(d, a[1])
        return 0
    if a[:1] == ["sources"]:
        sources(d)
        return 0
    f = {"runs": runs, "funnel": funnel, "sim": sim, "repeat": repeat, "opens": opens, "attached": attached, "dropped": dropped, "lost": lost}.get(a[0] if a else "")
    if f is None:
        print(__doc__)
        return 2
    f(d, *[int(x) for x in a[1:]])
    return 0
