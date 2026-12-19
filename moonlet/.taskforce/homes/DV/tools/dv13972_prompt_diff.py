"""DV-13972: 옛 nova_packs.py와 새 nova_packs.py의 STOCK_PROMPT를 맞대 본다(숫자 규칙을 상수로 뺀 뒤 글이 그대로인지).
쓰기: python3 tools/dv13972_prompt_diff.py <옛 파일> <새 파일>
"""

import difflib
import sys
import types


def prompt(path: str) -> str:
    src = open(path, encoding="utf-8").read().replace("from .ui import links", "links = None")
    ns: dict = {"__name__": "x"}
    sys.modules.setdefault("x", types.ModuleType("x"))
    exec(compile(src, path, "exec"), ns)
    return ns["STOCK_PROMPT"]


old, new = prompt(sys.argv[1]), prompt(sys.argv[2])
for line in difflib.unified_diff(old.splitlines(), new.splitlines(), lineterm="", n=0):
    print(line)
print("같음" if old == new else "다름")
