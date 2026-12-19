"""DV-6912: 층 config.toml의 [[hooks]]를 엔진과 같은 파서(taskforce.hooks.parse)로 검사.
사용: <venv python> tools/dv6912_hookparse.py <config.toml>"""
import sys
import tomllib

sys.path.insert(0, "/Users/stella/workspace/moonlet/.venv/lib/python3.15/site-packages")
from taskforce import hooks  # noqa: E402

with open(sys.argv[1], "rb") as f:
    c = tomllib.load(f)
specs = hooks.parse(c.get("hooks"))
print(specs)
print("module.backoff 받음:", hooks.Hooks(specs, ".", lambda *a: None).wants("module.backoff"))
