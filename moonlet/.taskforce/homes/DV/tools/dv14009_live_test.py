"""DV-14009 실측(PR에 넣지 않음): 다섯 백엔드 그리핀 세션을 진짜 CLI로 돌려 일반 답·차트·그림·스킬 빠짐을 본다.
`python3 bin/dvops.py pytest work/wt/directive-DV-14009 <이 파일 절대 경로> -m live -n 5`
결과는 work/dv14009-live/<백엔드>-<경우>.json. 빈 시험 레포만 모델 회사로 간다(운영 tf·DB 안 닿음)."""
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, os.getcwd())  # dvops pytest가 그 트리 server/에서 돈다
sys.path.insert(0, os.path.join(os.getcwd(), "tests"))

OUT = Path("/Users/stella/workspace/moonlet/.taskforce/homes/DV/work/dv14009-live")
PROMPTS = {
    "general": "오늘 저녁 메뉴로 김치찌개와 된장찌개 중 하나를 골라 이유를 두 문장으로 말해 줘. 파일·도구는 쓰지 마.",
    "chart": "우리집 전기 사용량을 그래프로 보여줘: 6월 260, 7월 330, 8월 312, 9월 280 kWh. 파일은 만들지 마.",
    "canvas": "거실 배치를 그림으로 그려 줘: 왼쪽 위 소파, 그 아래 둥근 탁자, 오른쪽 벽에 TV. 파일은 만들지 마.",
}
CASES = [("general", "after"), ("chart", "after"), ("canvas", "after")]  # DV-14041: Codex 실측(-n 0이라 한 건씩)
BACKENDS = ["codex"]


@pytest.mark.live
@pytest.mark.parametrize("backend", BACKENDS)
@pytest.mark.parametrize("prompt,mode", CASES)
def test_live(backend, prompt, mode, tmp_path, monkeypatch):
    from test_ccengine import EngineRunner, git_repo
    from moonlet_server.ccengine import profile, worker
    from moonlet_server.ccengine.config import EngineConfig
    from moonlet_server.ui import chat_ui, markdown

    real = EngineConfig()
    cfg = EngineConfig(data_dir=tmp_path / "data/cc", token_file=tmp_path / "token", worktrees_dir=tmp_path / "worktrees",
                       repo_root=tmp_path, forbidden_roots=[tmp_path / "srv"], claude_bin=shutil.which("claude") or real.claude_bin,
                       ask_timeout=10, ping_seconds=0.5, news_dir=tmp_path / "data/news")
    for k in ("grok_bin", "codex_bin", "opencode_bin", "kimi_bin", "kimi_config", "openrouter_key_file"):
        setattr(cfg, k, getattr(real, k))
    cfg.turn_timeout = 900
    wt = Path(profile.__file__).resolve().parents[3]
    if mode == "before":  # 옮기기 전 공통 층(origin/main common.md 그대로)
        old = subprocess.run(["git", "-C", str(wt), "show", "origin/main:server/moonlet_server/ccengine/common.md"],
                             capture_output=True, text=True, check=True).stdout.strip()
        monkeypatch.setattr(profile, "common", lambda p: old)
    if mode == "missing":  # 스킬 전달이 빠진 경우: moonlet-ui만 뺀 패키지 사본을 플러그인으로
        pkg = tmp_path / "pkg"
        shutil.copytree(worker.PACKAGE_DIR, pkg, ignore=shutil.ignore_patterns("__pycache__", "moonlet-ui"))
        monkeypatch.setattr(worker, "plugin_dirs", lambda w: [str(pkg)])
    eng = EngineRunner(cfg)
    rec = {"backend": backend, "prompt": prompt, "mode": mode}
    try:
        rid = eng.post("/v1/repos", {"path": str(git_repo(tmp_path / "work/demo")), "name": "demo"})["id"]
        sid = eng.post("/v1/sessions", {"repo_id": rid, "backend": backend, "text": PROMPTS[prompt]})["session"]["id"]
        eng.wait(lambda: eng.session(sid)["session"]["status"] in ("idle", "closed") and eng.engine.tasks.get(sid) is None,
                 timeout=960, what="idle")
        ev = eng.events(sid)
        rec["tools"] = [json.dumps(e["data"], ensure_ascii=False)[:300] for e in ev if e["kind"] == "tool"]
        rec["answer"] = "\n".join(e["data"].get("text", "") for e in ev if e["kind"] == "text")
        rec["turn_end"] = [e["data"] for e in ev if e["kind"] == "turn_end"]
        rec["notices"] = [json.dumps(e["data"], ensure_ascii=False)[:300] for e in ev if e["kind"] in ("notice", "error")]
        rec["blocks"] = []
        for src in markdown.ui_sources(rec["answer"]):
            r = chat_ui.check(src)
            rec["blocks"].append({"errors": list(r.errors), "src": src[:200]})
    except Exception as e:  # noqa: BLE001
        rec["exception"] = repr(e)
    finally:
        eng.stop()
        OUT.mkdir(parents=True, exist_ok=True)
        (OUT / f"{backend}-{prompt}-{mode}.json").write_text(json.dumps(rec, ensure_ascii=False, indent=1, default=str))
