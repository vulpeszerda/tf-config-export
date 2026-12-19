"""DV-1488: 브리핑 회차·묶음을 운영 DB에서 읽기만 해서 본다(moonlet.db mode=ro).

  news-runs [개수=10]                    — 최근 회차: id·기준 시각(KST)·상태·오류 종류·후보 수·AI 호출·토큰
  news-wait <회차 수> <기준 이후 KST "YYYY-MM-DD HH:MM"> <최대 초> [real]
                                         — 그 시각 뒤 기준 시각인 회차가 <회차 수>만큼 끝날(ok·failed) 때까지 5분마다 봄(tf await용).
                                           real: 한도(limit)·재시작(restart) 실패는 세지 않음(DV-1879)
                                           0 다 쌓임(회차 목록) · 1 시간 끝(그때까지 쌓인 것)
  news-groups <회차 id...> [--all]       — 회차 스냅샷의 묶음마다 대표 원제·한국어 제목과 묶인 기사(출처·원제).
                                           기본은 기사 2개 이상 묶음만, --all은 전부
  news-feedback <시작 KST "YYYY-MM-DD HH:MM"> [<기다릴 끝 KST "YYYY-MM-DD HH:MM">]
                                         — DV-1526: 시작 뒤 회차에 실린 카드의 관점별 노출(카드 수·사람×카드)과
                                           ♡·관심 없음·지나침·읽음 수·비율, 관심 없음 받은 경제 카드 예.
                                           끝 시각을 주면 그때까지 10분마다 자다가 찍는다(tf await용, 0 다 됨)
  news-pairs [회차 id...]                — DV-2085: 번역 짝 표(news_translation_pairs) 전체 줄 수와, 회차마다(기본 최근 ok 5개)
                                           번역 단계 기록·그 회차에 생긴 번역 수·짝 있음/없음·기사별 짝 수(= 기사 상세 segments 길이)
  news-retry <기준 이후 KST "YYYY-MM-DD HH:MM"> — DV-2165: 한도 실패 회차 다시 만들기를 한 번 봄(waits용).
                                           다시 시작 시각과 '풀린 시각'(첫 오류 글) 차이·결과. 0 볼 것 있음 · 1 아직
  news-hidden <시작 KST "YYYY-MM-DD HH:MM"> <건수> — DV-7781: 시작 뒤 카드의 관심 없음 합계가 건수 이상인가(waits용). 0 넘음 · 1 아직
"""

import sqlite3
import sys
import time
from datetime import datetime, timedelta

DB = "file:/Users/stella/srv/moonlet/data/moonlet.db?mode=ro"
KST = timedelta(hours=9)


def _db():
    return sqlite3.connect(DB, uri=True)


def _kst(s):
    if not s:
        return "-"
    return (datetime.fromisoformat(str(s)[:19]) + KST).strftime("%m-%d %H:%M")


def runs(n=10):
    db = _db()
    rows = db.execute("select r.id, r.slot_at, r.status, r.error_kind, r.ai_calls, r.input_tokens, r.output_tokens, "
                      "(select count(*) from news_run_items i where i.run_id=r.id), r.error "
                      "from news_runs r order by r.slot_at desc limit ?", (int(n),)).fetchall()
    for rid, slot, st, ek, calls, it, ot, items, err in rows:
        print(f"run {rid}\t{_kst(slot)} KST\t{st}\t{ek or '-'}\t카드 {items}\tAI {calls}회\t입력 {it}\t출력 {ot}"
              + (f"\t{(err or '')[:120]}" if err else ""))
    return 0


def wait(count, after_kst, max_s, real=None):
    skip = " and coalesce(error_kind,'') not in ('limit','restart')" if real else ""
    after = (datetime.strptime(after_kst, "%Y-%m-%d %H:%M") - KST).strftime("%Y-%m-%d %H:%M:%S")
    end = time.time() + int(max_s)
    while True:
        rows = _db().execute("select id, slot_at, status from news_runs where slot_at > ? and status in ('ok','failed')"
                             + skip + " order by slot_at", (after,)).fetchall()
        if len(rows) >= int(count) or time.time() >= end:
            for rid, slot, st in rows:
                print(f"run {rid}\t{_kst(slot)} KST\t{st}")
            print(f"끝난 회차 {len(rows)}/{count}")
            return 0 if len(rows) >= int(count) else 1
        time.sleep(300)


def groups(ids, show_all=False):
    db = _db()
    for rid in ids:
        slot = db.execute("select slot_at, status from news_runs where id=?", (int(rid),)).fetchone()
        print(f"=== run {rid} · {_kst(slot[0]) if slot else '?'} KST · {slot[1] if slot else '?'} ===")
        items = db.execute("select i.rank, i.perspective, i.state, i.issue_id, s.anchor_title, s.title_ko "
                           "from news_run_items i join news_issues s on s.id=i.issue_id where i.run_id=? order by i.rank",
                           (int(rid),)).fetchall()
        multi = 0
        for rank, persp, state, iid, anchor, title_ko in items:
            arts = db.execute("select source, title, signal_only from news_articles where issue_id=? order by fetched_at",
                              (iid,)).fetchall()
            if len(arts) > 1:
                multi += 1
            if len(arts) < 2 and not show_all:
                continue
            print(f"#{rank} [{persp}/{state}] issue {iid} 기사 {len(arts)}")
            print(f"   대표 원제: {anchor}")
            print(f"   카드 제목: {title_ko}")
            for src, t, sig in arts:
                print(f"   - {src}{' (신호)' if sig else ''}: {t}")
        print(f"--- 카드 {len(items)} · 기사 2개 이상 묶음 {multi}")
    return 0


def _utc(kst):
    return (datetime.strptime(kst, "%Y-%m-%d %H:%M") - KST).strftime("%Y-%m-%d %H:%M:%S")


def feedback(since_kst, until_kst=None):
    if until_kst:
        end = datetime.strptime(until_kst, "%Y-%m-%d %H:%M") - KST
        while datetime.utcnow() < end:
            time.sleep(max(1, min(600, (end - datetime.utcnow()).total_seconds())))
    since = _utc(since_kst)
    db = _db()
    runs = db.execute("select count(*), min(slot_at), max(slot_at) from news_runs where slot_at > ? and status='ok'",
                      (since,)).fetchone()
    print(f"끝난(ok) 회차 {runs[0]} · {_kst(runs[1])} ~ {_kst(runs[2])} KST")
    users = db.execute("select count(distinct user_id) from news_user_issue").fetchone()[0]
    shown = {p: n for p, n in db.execute(
        "select i.perspective, count(distinct i.issue_id) from news_run_items i join news_runs r on r.id=i.run_id "
        "where r.slot_at > ? group by i.perspective", (since,))}
    print(f"피드백 남긴 사람 {users}")
    print("관점\t노출 카드\t피드백 카드\t♡\t관심없음\t지나침\t읽음\t관심없음/노출\t관심없음/피드백카드")
    rows = db.execute(
        "select s.perspective, count(*), sum(u.liked), sum(u.hidden), sum(coalesce(u.skipped,0)), sum(u.read_at is not null) "
        "from news_user_issue u join news_issues s on s.id=u.issue_id "
        "where u.issue_id in (select i.issue_id from news_run_items i join news_runs r on r.id=i.run_id where r.slot_at > ?) "
        "group by s.perspective", (since,)).fetchall()
    got = {r[0]: r for r in rows}
    for p in ("kr_econ", "world_econ", "ai", "android"):
        _, n, lk, hd, sk, rd = got.get(p, (p, 0, 0, 0, 0, 0))
        sh = shown.get(p, 0)
        pct = lambda x, d: f"{100 * x / d:.1f}%" if d else "-"
        print(f"{p}\t{sh}\t{n}\t{lk}\t{hd}\t{sk}\t{rd}\t{pct(hd, sh)}\t{pct(hd, n)}")
    print("--- 관심 없음 받은 경제 카드(최근 순, 관점별 15건까지)")
    for p in ("kr_econ", "world_econ"):
        for iid, anchor, title_ko, oc, sc in db.execute(
                "select s.id, s.anchor_title, s.title_ko, s.outlet_count, s.score from news_user_issue u "
                "join news_issues s on s.id=u.issue_id where u.hidden and s.perspective=? and s.first_seen_at > ? "
                "group by s.id order by s.first_seen_at desc limit 15", (p, since)):
            print(f"[{p}] issue {iid} 언론 {oc} 점수 {sc}: {title_ko} | 원제: {anchor}")
    return 0


def pairs(ids):
    """DV-2085: 회차마다 번역 단계 기록(stats.translate)과, 그 회차 번역 시각에 생긴 번역(news_translation)·짝(news_translation_pairs).
    기사 상세 액션의 segments는 이 짝 줄의 pairs 목록 그대로다(ui/screens/news.py article_data, 렌더러 40 이상·번역 ok일 때)."""
    import json
    db = _db()
    if not db.execute("select 1 from sqlite_master where type='table' and name='news_translation_pairs'").fetchone():
        print("news_translation_pairs 표 없음")
        return 1
    total, first, last = db.execute("select count(*), min(created_at), max(created_at) from news_translation_pairs").fetchone()
    empty = db.execute("select count(*) from news_translation_pairs where json_array_length(pairs)=0").fetchone()[0]
    print(f"짝 표 전체 {total}줄(빈 목록 {empty}) · {_kst(first)} ~ {_kst(last)} KST (원값 {first} ~ {last})")
    tn, tf, tl = db.execute("select count(*), min(created_at), max(created_at) from news_translation").fetchone()
    print(f"번역 표 전체 {tn}줄 · 원값 {tf} ~ {tl}")
    if not ids:
        ids = [r[0] for r in db.execute("select id from news_runs where status='ok' order by slot_at desc limit 5")][::-1]
    for rid in ids:
        r = db.execute("select slot_at, status, started_at, stats from news_runs where id=?", (int(rid),)).fetchone()
        if not r:
            print(f"=== run {rid} 없음")
            continue
        slot, st, start, stats = r
        tr = (json.loads(stats) if stats else {}).get("translate")
        print(f"=== run {rid} · {_kst(slot)} KST(시작 {_kst(start)}) · {st} · 번역 기록 "
              f"{json.dumps(tr, ensure_ascii=False) if tr else '없음'}")
        # 번역은 회차를 ok로 적은 뒤 돈다 — 이 회차 시작부터 다음 회차 시작 전까지 생긴 번역을 이 회차 것으로 본다
        nxt = db.execute("select min(started_at) from news_runs where started_at > ?", (start,)).fetchone()[0] or "9999-12-31 00:00:00"  # 숫자처럼 보이는 "9999"는 DATETIME 열 친화성으로 정수가 돼 글자 비교가 늘 거짓
        rows = db.execute(
            "select t.article_id, t.ok, length(t.html), p.article_id is not null, json_array_length(p.pairs), "
            "(select count(*) from json_each(p.pairs) j where json_extract(j.value,'$.head')), a.source, a.title "
            "from news_translation t left join news_translation_pairs p on p.article_id=t.article_id "
            "join news_articles a on a.id=t.article_id where t.created_at >= ? and t.created_at < ? order by t.article_id",
            (start, nxt)).fetchall()
        ok = sum(1 for x in rows if x[1])
        withp = sum(1 for x in rows if x[1] and x[3] and (x[4] or 0) > 0)
        print(f"   창 {start} ~ {nxt} (UTC)")
        print(f"   이 회차 번역 {len(rows)}건(ok {ok}) · 짝 있음 {withp} · ok인데 짝 없음·빈 목록 {ok - withp}")
        for aid, tok, hl, hasp, n, heads, src, title in rows:
            print(f"   기사 {aid} [{src}] 번역 {'ok' if tok else '실패'}({hl or 0}자) 짝 {n if hasp else '줄 없음'}"
                  f"(제목·소제목 {heads or 0}) | {title[:70]}")
    return 0


def _reset_from(text, before):
    """한도 오류 글의 'resets 5:30pm (Asia/Seoul)' → before(UTC) 이전 가장 가까운 그 시각(UTC). 못 읽으면 None."""
    import re
    m = re.search(r"resets (\d{1,2})(?::(\d{2}))?\s*([ap]m)", text or "", re.I)
    if not m:
        return None
    h = int(m.group(1)) % 12 + (12 if m.group(3).lower() == "pm" else 0)
    k = (before + KST).replace(hour=h, minute=int(m.group(2) or 0), second=0, microsecond=0)
    if k > before + KST:
        k -= timedelta(days=1)
    return k - KST


def retry_check(since_kst):
    """DV-2165: 한도로 실패한 회차의 다시 만들기를 한 번 본다(waits용, 읽기만).
    0 볼 것 있음(다시 만든 회차가 끝남, 또는 풀린 시각+2분+20분이 지났는데 다시 만들기가 없는 한도 실패) · 1 아직."""
    import json
    since = _utc(since_kst)
    now = datetime.utcnow()
    found = 0
    for rid, slot, st, ek, start, fin, stats, err in _db().execute(
            "select id, slot_at, status, error_kind, started_at, finished_at, stats, error from news_runs "
            "where slot_at > ? order by slot_at", (since,)):
        s = json.loads(stats) if stats else {}
        r = s.get("retry")
        if r and st in ("ok", "failed"):
            at = datetime.fromisoformat(r["at"][:19])
            reset = _reset_from(r.get("first_error"), at)
            gap = f"{(at - reset).total_seconds() / 60:+.1f}분" if reset else "풀린 시각 못 읽음"
            print(f"run {rid}\t회차 {_kst(slot)} KST\t다시 만든 결과 {st}({ek or '-'})\t다시 시작 {_kst(at)}"
                  f"\t풀린 시각 {_kst(reset) if reset else '-'}\t차이 {gap}\t끝 {_kst(fin)}\t첫 오류: {(r.get('first_error') or '')[:100]}")
            found += 1
        elif not r and st == "failed" and ek == "limit" and s.get("resets_at"):
            reset = datetime.fromisoformat(s["resets_at"][:19])
            if now > reset + timedelta(minutes=22):
                print(f"run {rid}\t회차 {_kst(slot)} KST\t한도 실패, 다시 만들기 없음\t풀린 시각 {_kst(reset)}"
                      f"\t(다음 회차까지 30분 안 남으면 안 하는 것이 맞음 — scheduler.retry_at)\t오류: {(err or '')[:100]}")
                found += 1
    if not found:
        print(f"{since_kst} 뒤 볼 다시 만들기 없음")
    return 0 if found else 1


def hidden_check(since_kst, n):
    """DV-7781: 시작 뒤 회차에 실린 카드의 관심 없음 합계가 n건 이상인가 한 번 봄(waits용, 읽기만)."""
    since = _utc(since_kst)
    hd = _db().execute(
        "select coalesce(sum(u.hidden),0) from news_user_issue u where u.issue_id in "
        "(select i.issue_id from news_run_items i join news_runs r on r.id=i.run_id where r.slot_at > ?)",
        (since,)).fetchone()[0]
    print(f"{since_kst} 뒤 관심 없음 합계 {hd}건 (기준 {n})")
    return 0 if hd >= int(n) else 1


def main(a):
    if a[:1] == ["news-hidden"] and len(a) == 3 and a[2].isdigit():
        return hidden_check(a[1], a[2])
    if a[:1] == ["news-retry"] and len(a) == 2:
        return retry_check(a[1])
    if a[:1] == ["news-pairs"]:
        return pairs(a[1:])
    if a[:1] == ["news-feedback"] and len(a) in (2, 3):
        return feedback(*a[1:])
    if a[:1] == ["news-runs"] and len(a) in (1, 2):
        return runs(*a[1:])
    if a[:1] == ["news-wait"] and (len(a) == 4 or (len(a) == 5 and a[4] == "real")):
        return wait(*a[1:])
    if a[:1] == ["news-groups"] and len(a) >= 2:
        rest = [x for x in a[1:] if x != "--all"]
        return groups(rest, "--all" in a)
    print(__doc__)
    return 2
