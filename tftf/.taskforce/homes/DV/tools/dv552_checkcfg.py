"""DV-552: tftf config.toml의 [[hooks]]를 설치본 엔진의 검사(hooks.parse)로 미리 확인한다 — 재시작 전에 거절될 설정을 막는다."""
import tomllib

from taskforce import hooks

with open("/Users/stella/workspace/tftf/.taskforce/config.toml", "rb") as f:
    cfg = tomllib.load(f)
print(hooks.parse(cfg.get("hooks")))
