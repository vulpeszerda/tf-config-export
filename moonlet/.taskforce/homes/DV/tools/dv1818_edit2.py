"""DV-1818 한 번짜리: 스냅샷·토큰 시험에 주식 장면을 더한다."""
import sys
from pathlib import Path

root = Path(sys.argv[1]) / "server/tests"


def sub(name, *pairs):
    p = root / name
    s = p.read_text()
    for a, b in pairs:
        assert s.count(a) == 1, (name, s.count(a), a)
        s = s.replace(a, b)
    p.write_text(s)


sub("stock_fixtures.py", ('"closePrice": self.last[r.url.params["symbol"]]}', '"closePrice": self.last.get(r.url.params["symbol"])}'))
sub("test_stock_screens.py",
    ('    assert [n["type"] for n in p["body"]] == ["empty_state"] and p["actions"] == [] and find_button(p, "키 등록하기") is None\n',
     '    assert [n["type"] for n in p["body"]] == ["empty_state"] and p["actions"] == []  # ⋮도 없다\n'),
    ('    assert errors.MSG_NO_STOCK in shown(page("stock/item", symbol="NOPE")) or page("stock/item", symbol="NOPE")["body"][0]["text"] == errors.MSG_NO_STOCK\n',
     '    assert page("stock/item", symbol="NOPE")["body"][0]["text"] == errors.MSG_NO_STOCK\n'))
scenes = '''    # 주식(LEADER-1081, UX-314): 홈(보통 · 큰 금액 · 키 없음은 가족) · 찾기 · 종목(보통 · 1주 미만) · 입력(보통 · 등록 전 · PC) · 확인은 상태마다 · 내역 ·
    # 확인 필요 · 증권 키 · 주문용 휴대폰(등록됨 · 등록 전 · PC). 값은 모두 가짜(stock_fixtures)
    ("stock", "stock", {}),
    ("stock-big", "stock", {}),
    ("stock-empty", "stock", {}),
    ("stock-nokey.family", "stock", {}),
    ("stock-find", "stock/find", {}),
    ("stock-item", "stock/item", {"symbol": "000001"}),
    ("stock-item-fraction", "stock/item", {"symbol": "BETA"}),
    ("stock-order", "stock/order", {"symbol": "000001", "side": "sell"}),
    ("stock-order-enroll", "stock/order", {"symbol": "000002", "side": "buy"}),
    ("stock-order-pending", "stock/order", {"symbol": "000001", "side": "buy"}),
    ("stock-order-pc", "stock/order", {"symbol": "000001", "side": "buy"}),
    *((f"stock-confirm-{s}", "stock/confirm", {"id": f"{{stock-{s}}}"}) for s in CONFIRM_SCENES),
    ("stock-orders", "stock/orders", {}),
    ("stock-orders-one", "stock/orders/one", {"id": "TOSS-OPEN"}),
    ("stock-unknown", "stock/unknown", {"id": "{stock-unknown}"}),
    ("stock-key", "stock/key", {}),
    ("stock-key-edit", "stock/key/edit", {}),
    ("stock-device", "stock/device", {}),
    ("stock-device-none", "stock/device", {}),
    ("stock-device-pc", "stock/device", {}),
    ("tf", "tf", {}),
'''
sub("test_ui_snapshot.py",
    ('    ("tf", "tf", {}),\n', scenes),
    ('from studio_fixtures import make_character_set', 'from stock_fixtures import BIG, CONFIRM_SCENES, EMPTY, HOLDINGS, PHONE_HEADERS, fill_stock\nfrom studio_fixtures import make_character_set'),
    ('          "deploy": {"X-Moonlet-Client": "desktop/38/snapshot", "X-Moonlet-Release": "desktop"}}\n',
     '          "deploy": {"X-Moonlet-Client": "desktop/38/snapshot", "X-Moonlet-Release": "desktop"}}\n'
     'STOCK_OTHER = {"X-Moonlet-Client": "android/117/phone-0009"}  # 아직 등록하지 않은 휴대폰\n'
     'STOCK_PC = {"X-Moonlet-Client": "desktop/38/desktop-0001"}\n'
     'STOCK_HELD = {"stock-big": BIG, "stock-empty": EMPTY}  # 이 장면만 다른 보유\n\n\n'
     'def stock_device(name: str) -> dict:\n'
     '    """주식 장면을 연 기기: 등록한 휴대폰이 기본."""\n'
     '    return STOCK_PC if name.endswith("-pc") else STOCK_OTHER if name.endswith(("-enroll", "-none")) else PHONE_HEADERS\n'),
    ('    fill_calc(client, owner)\n\n    out = []\n',
     '    fill_calc(client, owner)\n'
     '    owner_id = next(u["id"] for u in client.get("/api/admin/members", headers=owner).json() if u["email"] == OWNER)\n'
     '    with client.app.state.db.open() as session:  # 키 없는 가족의 주식 홈(UP-315 — 운영 역할은 그대로, 시험 DB에만)\n'
     '        session.get(Role, "crew").permissions.append(RolePermission(permission_key="stock"))\n'
     '        session.commit()\n'
     '    stock_ids, broker = fill_stock(client.app, owner_id)\n'
     '    studio_ids |= stock_ids\n\n    out = []\n'),
    ('            out.append((name, _post(client, user | DEVICE.get(name, {}), route, params, ui)))\n',
     '            broker.held = STOCK_HELD.get(name, HOLDINGS)\n'
     '            device = stock_device(name) if route.split("/")[0] == "stock" else DEVICE.get(name, {})\n'
     '            out.append((name, _post(client, user | device, route, params, ui)))\n'),
    ('from moonlet_server.models import StudioSet, User\n', 'from moonlet_server.models import Role, RolePermission, StudioSet, User\n'),
    ('MENU_SHEETS = {"tf-module",', 'MENU_SHEETS = {"stock", "tf-module",'),
    ('"admin-cc-new-codex", "admin-cc-new-kimi"}\n', '"admin-cc-new-codex", "admin-cc-new-kimi"}\n'))
sub("stock_fixtures.py", ("    return {f\"{{stock-{k}}}\": str(v) for k, v in ids.items()}\n", "    return {f\"{{stock-{k}}}\": str(v) for k, v in ids.items()}, broker\n"))
sub("test_ui_design_tokens.py",
    ('    bgs = {name: r.json().get("bg")', '    grouped |= {name for name, route, _ in SNAPSHOTS if route.split("/")[0] == "stock"}\n    bgs = {name: r.json().get("bg")'),
    ("from test_ui_snapshot import render_snapshots\n", "from test_ui_snapshot import SNAPSHOTS, render_snapshots\n"))
