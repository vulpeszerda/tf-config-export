"""DV-1795: 배포된 Moonlet 코드(StockService)로 토스 조회만 부르고 응답 꼴을 문서 사본과 맞댄다. `dvops.py toss live-check`가 부른다.

주문·취소·주문 목록 호출 없음(POST는 토큰 발급뿐). DB에는 쓰지 않는다(종목 목록도 저장하지 않음).
찍는 것: 조회 이름·성공 여부·오류 코드·칸 이름·칸의 종류(글자열·수 …)뿐. 값·금액·종목·계좌는 찍지 않는다.
인자: <배포 클론 server 경로> <openapi.json> | --selftest <openapi.json>
"""
import json
import re
import sys
import time

KEY = re.compile(r"[a-z][A-Za-z0-9]{0,39}")  # 칸 이름 꼴만 — 종목 코드·계좌가 이름 자리에 와도 안 찍는다


class Spec:
    def __init__(self, path):
        with open(path, encoding="utf-8") as f:
            self.doc = json.load(f)

    def flat(self, s):
        """$ref·allOf를 펼친 (properties, required, 나머지)."""
        if "$ref" in s:
            t = self.doc
            for p in s["$ref"].lstrip("#/").split("/"):
                t = t[p]
            base = self.flat(t)
            return {**base, **{k: v for k, v in s.items() if k in ("nullable",)}}
        out = {k: v for k, v in s.items() if k != "allOf"}
        out["properties"] = dict(s.get("properties") or {})
        out["required"] = list(s.get("required") or [])
        for part in s.get("allOf") or []:
            p = self.flat(part)
            out["properties"].update({k: v for k, v in p["properties"].items()})
            out["required"] += p["required"]
            for k, v in p.items():
                out.setdefault(k, v)
        return out

    def result(self, path):
        r = self.doc["paths"][path]["get"]["responses"]["200"]["content"]["application/json"]
        return self.flat(r["schema"]), r


def kind(v):
    return ("null" if v is None else "boolean" if isinstance(v, bool) else "integer" if isinstance(v, int)
            else "number" if isinstance(v, float) else "string" if isinstance(v, str) else "array" if isinstance(v, list) else "object")


def diff(spec, schema, v, at, out):
    s = spec.flat(schema)
    alts = s.get("oneOf") or s.get("anyOf")
    if alts:
        best = None
        for a in alts:
            o = set()
            diff(spec, a, v, at, o)
            if best is None or len(o) < len(best):
                best = o
        out |= best
        return
    types = s.get("type")
    types = [types] if isinstance(types, str) else list(types or [])
    if not types and s["properties"]:
        types = ["object"]
    k = kind(v)
    if k == "null":
        if types and "null" not in types and not s.get("nullable"):
            out.add(f"{at}: 문서는 {'/'.join(types)}, 응답은 null")
        return
    if types and k not in types and not (k == "integer" and "number" in types):
        out.add(f"{at}: 문서는 {'/'.join(types)}, 응답은 {k}")
        return
    if k == "object" and s["properties"]:
        for name, x in v.items():
            if name in s["properties"]:
                diff(spec, s["properties"][name], x, f"{at}.{name}", out)
            elif not s.get("additionalProperties"):
                out.add(f"{at}: 문서에 없는 칸 {name if KEY.fullmatch(name) else '(이름 안 찍음)'}")
        for name in s["required"]:
            if name not in v:
                out.add(f"{at}: 필수 칸 {name} 없음")
        opt = [n for n in s["properties"] if n not in v and n not in s["required"]]
        if opt:
            out.add(f"(선택 칸 없음) {at}: {', '.join(opt)}")
    elif k == "array" and isinstance(s.get("items"), dict):
        for x in v:
            diff(spec, s["items"], x, f"{at}[]", out)
    elif k == "string" and isinstance(s.get("enum"), list) and v not in s["enum"]:
        out.add(f"{at}: 문서에 없는 값(enum)")


def names(v, depth=0):
    """칸 이름 나무(배열은 모든 요소의 합)."""
    if isinstance(v, list):
        merged, order = {}, []
        for x in v:
            if isinstance(x, dict):
                for k, y in x.items():
                    if k not in merged or (merged[k] in (None, []) and y):
                        merged[k] = y
                        order.append(k)
        return "[" + (names(merged, depth + 1) if merged else "빈 배열" if not v else "") + "]"
    if isinstance(v, dict):
        return "{" + ", ".join((k if KEY.fullmatch(k) else "(이름 안 찍음)") + (names(y, depth + 1) if isinstance(y, (dict, list)) else "") for k, y in v.items()) + "}"
    return ""


def selftest(path):
    spec, n, bad = Spec(path), 0, 0
    for p in ("accounts", "holdings", "buying-power", "prices", "stocks", "stocks/all", "candles", "exchange-rate",
              "market-calendar/KR", "market-calendar/US"):
        schema, r = spec.result("/api/v1/" + p)
        for name, ex in (r.get("examples") or {"": {"value": r.get("example")}}).items():
            o = set()
            if ex.get("value") is None:
                print(p, "예시 없음")
                continue
            diff(spec, schema, ex["value"], "응답", o)
            n += 1
            for x in sorted(o):
                bad += not x.startswith("(선택")
                print(p, name, x)
    o = set()
    diff(spec, spec.result("/api/v1/accounts")[0], {"result": [{"accountNo": 1, "zz": 2, "AAPL": 1}], "x": 1}, "응답", o)
    print("틀린 예시에서 찾은 것:", sorted(o))
    print(f"예시 {n}개 · 다름 {bad}개")
    return 0


def main(app, spec_path):
    sys.path.insert(0, app)
    from datetime import datetime
    from zoneinfo import ZoneInfo

    from sqlalchemy import select

    from moonlet_server.config import get_settings
    from moonlet_server.db import Database
    from moonlet_server.models import User
    from moonlet_server.stock.errors import StockError
    from moonlet_server.stock.service import LISTING_PACE_SECONDS, MARKETS, StockService

    spec = Spec(spec_path)
    settings = get_settings()
    db = Database(settings.database_url)
    svc = StockService(settings, db)
    with db.open() as s:
        owners = s.scalars(select(User.id).where(User.is_owner)).all()
    if len(owners) != 1 or svc.registered_at(owners[0]) is None:
        print("[멈춤] 집주인 등록 행이 없음")
        return 2
    uid = owners[0]
    last = {}
    posts = []
    send = svc._toss._send

    def spy(method, path, **kw):
        if method != "GET":
            posts.append(path)
            return send(method, path, **kw)
        last["body"] = send(method, path, **kw)
        return last["body"]

    svc._toss._send = spy
    fails = 0

    def show(name, path, call, note=lambda r: ""):
        nonlocal fails
        time.sleep(LISTING_PACE_SECONDS)  # 계좌 묶음은 초당 1번이다
        last.clear()
        try:
            r = call()
        except StockError as e:
            fails += 1
            print(f"{name}: 실패 {e.code} (HTTP {e.status})")
            return
        except Exception as e:  # 예외 글에 값이 섞일 수 있어 종류만
            fails += 1
            print(f"{name}: 실패 {type(e).__name__}")
            return
        o = set()
        body = last.get("body")
        diff(spec, spec.result(path)[0], body, "응답", o)
        inner = body.get("result") if isinstance(body, dict) else body
        if path.endswith("/holdings") and isinstance(inner, dict):  # 안쪽 칸이 보이고 안 보이고로 보유 유무가 드러난다 — 다른 점만 찍는다
            inner = {**inner, "items": ""}
        print(f"{name}: 성공{note(r)} · 칸 {names(inner)}")
        for x in sorted(o):
            print("   " + x)

    A = "/api/v1/"
    show("계좌", A + "accounts", lambda: svc.accounts(uid), lambda r: f" · 함수가 읽은 계좌가 응답과 같은 수={len(r) == len(last['body']['result'])}")
    show("보유", A + "holdings", lambda: svc.holdings(uid), lambda r: f" · 함수가 읽은 항목이 응답과 같은 수={len(r['items']) == len(last['body']['result']['items'])}")
    for c in ("KRW", "USD"):
        show(f"매수가능금액 {c}", A + "buying-power", lambda: svc.buying_power(uid, c), lambda r: f" · currency가 물은 것과 같음={r.get('currency') == c}")
    # 공개 예시 종목(문서 예시와 같은 것) — 집주인 종목이 아니다
    for c, sym in (("국내", "005930"), ("미국", "AAPL")):
        show(f"시세 {c}", A + "prices", lambda: svc.prices(uid, [sym]), lambda r: f" · {len(r)}줄")
    ny = datetime.now(ZoneInfo("America/New_York")).date()
    show("장 운영 KR", A + "market-calendar/KR", lambda: svc.market_calendar(uid, "KR"))
    show("장 운영 US(현지 날짜 넣음)", A + "market-calendar/US", lambda: svc.market_calendar(uid, "US", ny),
         lambda r: f" · today가 넣은 날짜와 같음={(r.get('today') or {}).get('date') == ny.isoformat()}")
    for m in MARKETS:
        show(f"종목 목록 {m}", A + "stocks/all", lambda: svc._get(uid, A + "stocks/all", {"market": m}),
             lambda r: f" · 응답 {len(r)}줄 · 저장할 꼴로 읽힘 {len(svc._market_rows(m, r))}줄")
    show("종목 정보", A + "stocks", lambda: svc.stocks(uid, ["005930", "AAPL"]), lambda r: f" · {len(r)}줄")
    for c, sym in (("국내", "005930"), ("미국", "AAPL")):
        show(f"일봉 {c}", A + "candles", lambda: svc.daily_candles(uid, sym, 5), lambda r: f" · {len(r)}줄")
    show("환율", A + "exchange-rate", lambda: svc.exchange_rate(uid))
    print(f"POST {len(posts)}번(모두 토큰 발급={set(posts) <= {'/oauth2/token'}}) · 실패 {fails}")
    svc.close()
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(selftest(sys.argv[2]) if sys.argv[1] == "--selftest" else main(*sys.argv[1:3]))
