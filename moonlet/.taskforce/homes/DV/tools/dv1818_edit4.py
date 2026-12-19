"""DV-1818 한 번짜리: 그림을 보고 고친 것."""
import sys
from pathlib import Path

root = Path(sys.argv[1]) / "server"


def sub(name, *pairs):
    p = root / name
    s = p.read_text()
    for a, b in pairs:
        assert s.count(a) == 1, (name, s.count(a), a)
        s = s.replace(a, b)
    p.write_text(s)


sub("moonlet_server/ui/screens/stock.py",
    ('trailing=text(v, style="body_large", font_weight="semibold", align="end") if isinstance(v, str) else v)',
     'trailing=text(v, style="body_large", font_weight="semibold", color="text", align="end"))'),
    ('def _rows(*pairs: tuple[str, str | Node]) -> Node:', 'def _rows(*pairs: tuple[str, str]) -> Node:'),
    ('trailing=column(text(t.money(amount, cur), style="body_large", font_weight="semibold", align="end"),',
     'trailing=column(text(t.money(amount, cur), style="body_large", font_weight="semibold", color="text", align="end"),'),
    ('[("장", t.market(view.get("session"), cur))]', '[("장", t.market(view.get("session"), cur, short=True))]'),
    ('    cells: list[tuple[str, str, str | None]] = []\n    if o.order_type == "MARKET":\n', '    cells: list[tuple[str, str]] = []\n    base = None\n    if o.order_type == "MARKET":\n'),
    ('            cells += [("예상 금액", f"약 {amount}", None), ("기준", t.money(o.view.get("last"), cur), _as_of(o))]\n',
     '            cells.append(("예상 금액", f"약 {amount}"))\n'
     '            base = _muted(" · ".join(x for x in (f"기준 {t.money(o.view.get(\'last\'), cur)}", _as_of(o)) if x))\n'),
    ('cells.append(("주문 금액", amount, None))', 'cells.append(("주문 금액", amount))'),
    ('cells.append(("계좌", t.account(o.view.get("account")), None))', 'cells.append(("계좌", t.account(o.view.get("account"))))'),
    ('_muted(price), extra,\n', '_muted(price), base, extra,\n'),
    ('text(v, style="title_medium"), more and _muted(more) or None,\n                             spacing="none", weight=1) for n, v, more in cells]',
     'text(v, style="title_medium"),\n                             spacing="none", weight=1) for n, v in cells]'))
sub("moonlet_server/ui/screens/stock_text.py",
    ('def market(session: Any, currency: str) -> str:', 'def market(session: Any, currency: str, short: bool = False) -> str:'),
    ('else f"{country} · 지금은 장이 열리지 않은 시간이에요"', 'else f"{country} · {\'닫혀 있음\' if short else \'지금은 장이 열리지 않은 시간이에요\'}"'))
sub("tests/stock_fixtures.py",
    ('        self.override[p + "orders"] = self.order_list\n',
     '        self.override[p + "orders"] = self.order_list\n'),
    ('    stock_ui._FINDS.put((user_id,), "가나")\n',
     '    broker.override["/cdn-cgi/trace"] = lambda r: httpx.Response(200, text="ip=203.0.113.10\\n")\n    stock_ui._FINDS.put((user_id,), "가나")\n'),
    ('from sqlalchemy import insert, update\n', 'import httpx\nfrom sqlalchemy import insert, update\n'))
sub("tests/test_stock_screens.py",
    ('"예상 금액", "약 235,500원", "기준", "78,500원", "오후 2:31",', '"예상 금액", "약 235,500원", "기준 78,500원 · 오후 2:31",'))
