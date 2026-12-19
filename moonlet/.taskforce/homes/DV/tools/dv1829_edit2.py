"""DV-1829: 시험 손질(한 번 쓰고 버림)."""
from pathlib import Path

W = Path(__file__).resolve().parent.parent / "work/wt/issue-890/server/tests"

p = W / "test_stock_screens.py"
s = p.read_text()
a, b = s.index("def test_no_button_inside_a_blocked_card"), s.index("def test_calendar_uses")
s = s[:a] + s[b:]
p.write_text(s)

p = W / "test_ui_snapshot.py"
s = p.read_text()
old = "        for _, title in ROW_SHEETS.get(name, ()):\n            assert row_sheet"
assert s.count(old) == 1
s = s.replace(old, """        if r.json()["route"].split("/")[0] == "stock":  # 막음 카드 바탕에서 단추 글자(accent)는 4.5:1에 못 미친다(#890)
            stops = [n for n in walk(r.json()["body"]) if n.get("color") == "status_blocked_bg"]
            assert not [x for x in walk(stops) if x.get("type") == "button"], (name, "단추는 막음 카드 아래에")
            blocked += len(stops)
""" + old)
old = "    natives: dict = {}\n    for name, r in render_snapshots(env, natives=natives):"
assert s.count(old) == 1
s = s.replace(old, "    natives: dict = {}\n    blocked = 0\n    for name, r in render_snapshots(env, natives=natives):")
old = "    assert natives and all("
assert s.count(old) == 1
s = s.replace(old, "    assert blocked >= 4\n" + old)
p.write_text(s)
