"""DV-2214: 주식 노바 한 턴 비용을 재려고, 가짜 토스(시안 값·보유 5종목)로 만든 실제 하네스 프롬프트를 work/dv2214-nova-prompt.json에 쓴다.
python3 bin/dvops.py pytest work/wt/directive-DV-2214 <이 파일 절대 경로> -n 0 -p no:cacheprovider"""
import json
import sys
from pathlib import Path

W = Path("/Users/stella/workspace/moonlet/.taskforce/homes/DV/work/wt/directive-DV-2214/server")
sys.path[:0] = [str(W / "tests"), str(W)]

from test_messaging import auth, client, push  # noqa: E402,F401
from test_nova import engine  # noqa: E402
from test_stock import me  # noqa: E402,F401
from test_stock_screens import _fresh, clock, desk, svc, toss  # noqa: E402,F401
from test_stock_nova import _harness, book  # noqa: E402,F401

OUT = Path("/Users/stella/workspace/moonlet/.taskforce/homes/DV/work")


def test_write_prompt(client, auth, svc, toss, desk, me):  # noqa: F811
    e = engine(client)
    for target, name in (("stock", "home"), ("stock:000001", "item")):
        h = _harness(client, auth, e, target, f"cost-{name}")
        (OUT / f"dv2214-nova-{name}.json").write_text(json.dumps(
            {"system": h["prompt"], "prompt": "지금 장 어때? 가나전자 2주를 78,100원에 사는 초안 만들어 줘", "articles": [], "issues": []},
            ensure_ascii=False))
