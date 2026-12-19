"""DV-1818 한 번짜리: 주식 화면의 시각을 서비스 시계로 바꾼다."""
import sys
from pathlib import Path

p = Path(sys.argv[1]) / "server/moonlet_server/ui/screens/stock.py"
s = p.read_text()
s = s.replace("datetime.now(UTC).astimezone(checks.KST)", "_now(ctx)")
s = s.replace("def _origin(ctx: UiContext)", "def _now(ctx: UiContext) -> datetime:\n    return t.at_ms(_stock(ctx).now_ms())\n\n\ndef _origin(ctx: UiContext)", 1)
s = s.replace("since = int(time.time() * 1000) - AGAIN_MS", "since = _stock(ctx).now_ms() - AGAIN_MS")
s = s.replace("def _detail_lines(o: Order)", "def _detail_lines(ctx: UiContext, o: Order)")
s = s.replace("*_detail_lines(o)", "*_detail_lines(ctx, o)")
s = s.replace("        await hub.broadcast({\"type\": \"ui\", \"topics\": [HOME]}, user_ids={user_id})\n",
              "        try:  # 알림이 실패해도 액션 결과(주문이 나갔나)는 그대로 돌려준다\n"
              "            await hub.broadcast({\"type\": \"ui\", \"topics\": [HOME]}, user_ids={user_id})\n"
              "        except Exception as e:\n            log.warning(\"stock: 갱신 알림을 보내지 못함 %s\", type(e).__name__)\n")
p.write_text(s)
q = Path(sys.argv[1]) / "server/moonlet_server/stock/service.py"
s = q.read_text()
s = s.replace("        self.orders_desk = Orders(self, db, now_ms)", "        self.now_ms = now_ms\n        self.orders_desk = Orders(self, db, now_ms)", 1)
q.write_text(s)
