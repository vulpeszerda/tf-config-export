"""DV-1818 한 번짜리: 키 없는 주식 홈 장면을 역할 변경 없이."""
import sys
from pathlib import Path

p = Path(sys.argv[1]) / "server/tests/test_ui_snapshot.py"
s = p.read_text()
for a, b in (
    ('    with client.app.state.db.open() as session:  # 키 없는 가족의 주식 홈(UP-315 — 운영 역할은 그대로, 시험 DB에만)\n'
     '        session.get(Role, "crew").permissions.append(RolePermission(permission_key="stock"))\n'
     '        session.commit()\n', ''),
    ('import Role, RolePermission, StudioSet, User', 'import StudioSet, User'),
    ('("stock-nokey.family", "stock", {}),', '("stock-nokey", "stock", {}),'),
    ('홈(보통 · 큰 금액 · 키 없음은 가족)', '홈(보통 · 큰 금액 · 보유 없음 · 키 없음)'),
    ('                node_scene(bin_dir, NODE_SCENES.get(name)):\n',
     '                node_scene(bin_dir, NODE_SCENES.get(name)), \\\n'
     '                mock.patch.object(client.app.state.stock, "registered_at", lambda u: None) if name == "stock-nokey" else contextlib.nullcontext():\n'),
):
    assert s.count(a) == 1, a
    s = s.replace(a, b)
p.write_text(s)
