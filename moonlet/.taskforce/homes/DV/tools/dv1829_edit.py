"""DV-1829: issue #890 고침을 worktree에 적용(한 번 쓰고 버림)."""
from pathlib import Path

W = Path(__file__).resolve().parent.parent / "work/wt/issue-890/server"


def sub(path, *pairs):
    p = W / path
    s = p.read_text()
    for a, b in pairs:
        assert s.count(a) == 1, (path, s.count(a), a)
        s = s.replace(a, b)
    p.write_text(s)


sub("moonlet_server/ui/screens/stock.py",
    ("bg: str, *more: Node | None, **kw: Any) -> Node | None:", "bg: str) -> Node | None:"),
    ("color=color) for x in shown], *more, color=bg, spacing=\"xs\", **kw) if shown else None", "color=color) for x in shown], color=bg, spacing=\"xs\") if shown else None"),
    ("""def _stop(*lines: str | None, more: Node | None = None) -> Node | None:
    return _tone_card(list(lines), "■", "danger", "status_blocked_bg", more)
""", """def _stop(*lines: str | None) -> Node | None:
    \"\"\"막음 카드. 단추는 안에 두지 않고 카드 아래에 둔다(accent 글자가 이 바탕에서 4.5:1에 못 미친다, #890).\"\"\"
    return _tone_card(list(lines), "■", "danger", "status_blocked_bg")
"""),
    ("""def _facts(total: Any, rate: Any, today: Any, room: Any, currency: str) -> Node:
    \"\"\"요약 세 칸(총 손익 · 오늘 · 살 수 있는 돈). 값 하나라도 11자를 넘으면 세 줄. 총 손익의 %는 늘 둘째 줄.\"\"\"
    cells = [("총 손익", t.signed(total, currency), t.tint(total), t.percent(rate)), ("오늘", t.signed(today, currency), t.tint(today), ""),
             ("살 수 있는 돈", t.number(room, currency), "text" if room is not None else "text_muted", "")]
    wide""", """def _cells(*cells: tuple[str, str, str, str]) -> Node:
    \"\"\"(이름, 값, 색, %) 세 칸. 값 하나라도 11자를 넘으면 이름 왼쪽·값 오른쪽 세 줄. %는 늘 둘째 줄.\"\"\"
    wide"""),
    ("""               spacing="sm", align="top", width="fill")


def _money_block""", """               spacing="sm", align="top", width="fill")


def _facts(total: Any, rate: Any, today: Any, room: Any, currency: str) -> Node:
    \"\"\"홈 요약 — 총 손익 · 오늘 · 살 수 있는 돈.\"\"\"
    return _cells(("총 손익", t.signed(total, currency), t.tint(total), t.percent(rate)), ("오늘", t.signed(today, currency), t.tint(today), ""),
                  ("살 수 있는 돈", t.number(room, currency), "text" if room is not None else "text_muted", ""))


def _money_block"""),
    ("""        cells = [("수량", t.count(qty), "text", ""), ("평균", t.number(mine.get("averagePurchasePrice"), cur), "text", ""),
                 ("손익", t.signed(pnl.get("amount"), cur), t.tint(pnl.get("amount")), t.percent(pnl.get("rate")))]
        body.append(card(text("내 보유", style="title_medium"), row(*[column(
            text(n, style="label_medium", color="text_muted"), text(v, style="body_medium", color=c), pct and text(pct, style="body_medium", color=c) or None,
            spacing="none", weight=1) for n, v, c, pct in cells], spacing="sm", align="top", width="fill")))
""", """        body.append(card(text("내 보유", style="title_medium"), _cells(
            ("수량", t.count(qty), "text", ""), ("평균", t.number(mine.get("averagePurchasePrice"), cur), "text", ""),
            ("손익", t.signed(pnl.get("amount"), cur), t.tint(pnl.get("amount")), t.percent(pnl.get("rate"))))))
"""),
    ("""        body.append(_stop(stock_errors.MSG_PENDING, more=button("확인하러 가기", navigate(UNKNOWN, id=pending.id), variant="text")))
""", """        body += [_stop(stock_errors.MSG_PENDING), button("확인하러 가기", navigate(UNKNOWN, id=pending.id), variant="outlined", width="fill")]
"""),
    ("""def _notice_card(note: tuple[str, str] | None, enroll: bool = True) -> Node | None:
    if note is None:
        return None
    more = button("이 휴대폰 등록하기", navigate(DEVICE), variant="text") if enroll and note[0] in NEED_ENROLL else None
    return _stop(note[1], more=more)
""", """def _notice_card(note: tuple[str, str] | None, enroll: bool = True) -> list[Node | None]:
    \"\"\"막힘·실패 카드와 (등록이 풀렸으면) 그 아래 등록 단추.\"\"\"
    if note is None:
        return []
    more = button("이 휴대폰 등록하기", navigate(DEVICE), variant="outlined", width="fill") if enroll and note[0] in NEED_ENROLL else None
    return [_stop(note[1]), more]
"""),
    ("        _notice_card(note, enroll=top is None)]", "        *_notice_card(note, enroll=top is None)]"),
    ("                _notice_card(note if note and", "                *_notice_card(note if note and"),
    ("나가지 않았어요\"), _notice_card(note), again]", "나가지 않았어요\"), *_notice_card(note), again]"),
    ("                    _notice_card(note, enroll=False),\n                    row(", "                    *_notice_card(note, enroll=False),\n                    row("),
    ("                    _notice_card(note, enroll=False),\n                    None", "                    *_notice_card(note, enroll=False),\n                    None"),
    )

sub("tests/stock_fixtures.py",
    ("EMPTY = overview([])\n", """EMPTY = overview([])
MILLIONS = overview([holding("000001", "가나전자", "KR", "1200", "68211.935", "78500", "94200000", "12345678", "0.1508")],
                    ("81854322", "94200000", "12345678", "1440000"))  # 손익 8자리(#890)
SIX = overview([holding("000001", "가나전자", "KR", "12", "68212", "78500", "942000", "123456", "0.1508")],
               ("818544", "942000", "123456", "14400"))  # 손익 6자리 — 홈 세 칸이 버티는지 잰다(#890)
"""),
    ('    ids["unknown"] = buy().id\n', '''    ids["lostkey"] = buy(made_on="android").id  # 기다리는 새 등록이 풀림(#890)
    set_order(app, ids["lostkey"], status="expired")
    stock_ui._NOTICES.put((user_id, "confirm", str(ids["lostkey"])), ("changed", APPROVAL_MESSAGES["changed"], float("inf")))
    ids["unknown"] = buy().id
'''),
    ("from moonlet_server.stock import StockService\n", "from moonlet_server.stock import StockService\nfrom moonlet_server.stock.errors import APPROVAL_MESSAGES\n"),
    )

sub("tests/test_ui_snapshot.py",
    ("from stock_fixtures import BIG, CONFIRM_SCENES, EMPTY, HOLDINGS, PHONE_HEADERS, fill_stock", "from stock_fixtures import BIG, CONFIRM_SCENES, EMPTY, HOLDINGS, MILLIONS, PHONE_HEADERS, SIX, fill_stock"),
    ('STOCK_HELD = {"stock-big": BIG, "stock-empty": EMPTY}', 'STOCK_HELD = {"stock-big": BIG, "stock-empty": EMPTY, "stock-six": SIX, "stock-item-big": MILLIONS}'),
    ('    ("stock-empty", "stock", {}),\n', '    ("stock-six", "stock", {}),\n    ("stock-empty", "stock", {}),\n'),
    ('    ("stock-item-fraction",', '    ("stock-item-big", "stock/item", {"symbol": "000001"}),\n    ("stock-item-fraction",'),
    ('    ("stock-orders", "stock/orders", {}),\n', '    ("stock-confirm-lostkey-enroll", "stock/confirm", {"id": "{stock-lostkey}"}),\n    ("stock-orders", "stock/orders", {}),\n'),
    )

sub("tests/test_stock_screens.py",
    ("    BIG, EMPTY, HOLDINGS, NOW, PHONE,", "    BIG, EMPTY, HOLDINGS, MILLIONS, NOW, PHONE, SIX,"),
    ("\ndef test_item_below_one_share_cannot_be_sold", '''
def test_item_big_amounts_become_three_lines(svc, toss, page):
    """홈 요약과 같은 규칙(#890) — 11자를 넘으면 이름 왼쪽·값 오른쪽 세 줄, %는 손익 아래 줄."""
    mine = lambda symbol: next(n for n in page("stock/item", symbol=symbol)["body"] if n["type"] == "card")["children"]  # noqa: E731
    toss.held = MILLIONS
    title, facts = mine("000001")
    assert title["text"] == "내 보유" and facts["type"] == "column"
    assert [[r["children"][0]["text"], *(v["text"] for v in r["children"][1]["children"])] for r in facts["children"]] == [
        ["수량", "1,200주"], ["평균", "68,212"], ["손익", "▲ +12,345,678", "+15.1%"]]
    assert {(v["align"], v["color"]) for v in facts["children"][2]["children"][1]["children"]} == {("end", "danger")}
    toss.held = BIG
    assert mine("000009")[1]["type"] == "column"
    for held, pnl in ((HOLDINGS, "▲ +87,600"), (SIX, "▲ +123,456")):
        toss.held = held
        facts = mine("000001")[1]
        assert facts["type"] == "row" and [v["text"] for v in facts["children"][2]["children"]][:2] == ["손익", pnl]


def test_item_below_one_share_cannot_be_sold'''),
    ("""    assert find_button(p, "확인하러 가기")["action"]["params"] == {"id": str(o.id)}
    assert "enabled" not""", """    i = next(i for i, n in enumerate(p["body"]) if n.get("color") == "status_blocked_bg")  # 카드 · 단추 · 확인 화면 보기
    assert [n["label"] for n in p["body"][i + 1:i + 3]] == ["확인하러 가기", "확인 화면 보기"]
    assert p["body"][i + 1] | {"variant": "outlined", "width": "fill"} == p["body"][i + 1] and p["body"][i + 1]["action"]["params"] == {"id": str(o.id)}
    assert "enabled" not"""),
    ("""    assert desk.get(me, o.id).status == "waiting"


def test_calendar_uses""", """    assert desk.get(me, o.id).status == "waiting"


@pytest.mark.parametrize("state", [{"status": "expired"}, {"status": "canceled", "code": "price_moved"}])
def test_enroll_button_is_below_the_blocked_card(client, svc, phone, desk, page, me, state):  # noqa: F811
    o = desk.draft(me, "buy", "000001", 3, price="78000")
    set_order(client.app, o.id, **state)
    stock_ui._NOTICES.put((me, "confirm", str(o.id)), ("changed", errors.APPROVAL_MESSAGES["changed"], float("inf")))
    body = page("stock/confirm", id=o.id, device="phone-0009")["body"]
    i = next(i for i, n in enumerate(body) if n.get("color") == "status_blocked_bg" and errors.APPROVAL_MESSAGES["changed"] in n["children"][0]["text"])
    more = body[i + 1]
    assert (more["label"], more["variant"], more["width"], more["action"]["route"]) == ("이 휴대폰 등록하기", "outlined", "fill", "stock/device")


def test_no_button_inside_a_blocked_card(client, svc, toss, desk, phone, page, tap, me):  # noqa: F811
    \"\"\"막음 카드 바탕에서 accent 글자는 4.5:1에 못 미친다(#890).\"\"\"
    screens = every_screen(client, toss, desk, me)
    lost = desk.draft(me, "buy", "000002", 1, price="112000")
    set_order(client.app, lost.id, status="expired")
    stock_ui._NOTICES.put((me, "confirm", str(lost.id)), ("missing", errors.APPROVAL_MESSAGES["missing"], float("inf")))
    tap("stock/device", "enroll_finish", error="changed")
    seen = 0
    for route, params in [*screens, ("stock/confirm", {"id": lost.id})]:
        for kw in ({}, {"platform": "desktop"}, {"device": "phone-0009"}):
            for n in walk(page(route, **kw, **params)["body"]):
                if n.get("color") == "status_blocked_bg":
                    seen += 1
                    assert not [x for x in walk(n) if x.get("type") == "button"], route
    assert seen >= 4


def test_calendar_uses"""),
    )
