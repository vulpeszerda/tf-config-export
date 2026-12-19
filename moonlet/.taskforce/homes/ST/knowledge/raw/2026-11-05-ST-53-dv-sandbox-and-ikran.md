# ST-53 record (2026-11-05)

- **facts**:
  - DV 실행에서 scripts/ui-snapshot.sh 실행, 환경 변수를 앞에 붙인 명령(MOONLET_UI_SNAPSHOT_DIR=… uv run pytest), ~/.claude/settings.json 읽기, 시험용 엔진 스모크 스크립트(uv run python <파일>)는 권한으로 막힌다(2026-11-05). 화면 JSON은 임시 pytest 파일로 뽑을 수 있다.
  - Ikran(stella-forge/ikran) 읽기 전용 클론은 DV 홈 work/ikran-ro(depth 1). gh repo clone은 DV 권한으로 된다(AR은 막혔음).
  - Claude Code 세션 엔진(ccengine)은 worktree를 ~/srv/moonlet/worktrees/<레포>/<id>에 만들고, worktree를 고르면 Ikran처럼 쓰기를 거절하고 worktree를 cwd로 같은 메시지를 --resume <이름>으로 다시 돌린다(Moonlet PR #230).
- **source**: DV-372

## 처리
- 첫 번째 사실(ui-snapshot.sh 등 권한 차단)은 ST-55(DV-374)가 "ui-snapshot.sh에 홈 안 폴더를 인자로 주면 돌아간다"는 더 정확한 사실로 바로잡아, `facts/investigations.md`에는 두 record를 합쳐 적었다.
- 나머지 두 사실(Ikran 클론 위치, ccengine worktree 동작)은 그대로 `facts/investigations.md`에 새 절로 추가.
