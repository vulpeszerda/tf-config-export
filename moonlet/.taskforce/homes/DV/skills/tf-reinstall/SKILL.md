---
name: tf-reinstall
description: "tf 설치본 재설치·확인, 엔진 재시작(ops reinstall_tf·check_tf)"
---

# 스킬 tf-reinstall — tf 설치본 재설치·엔진 재시작 (ops `reinstall_tf` · `check_tf`)
`tf charter DV`에 "tf 설치본·엔진"과 "층 규칙 2절을 따른다"가 함께 든 줄이 있을 때만. 없으면 "R&R 등록 대기"로 drop. 명령 원문은 층 규칙 2절.

1) `python3 bin/dvops.py tf-check` — 0 "정상"이면 그 출력으로 done(엔진 #162 뒤로 `requested_revision`이 SHA여도 installed = latest = ls-remote main이면 정상).
   `engine-upgrade --check`의 종료 3은 거절이 아니라 `pending`(새 버전 또는 코어 팩 변경이 Leader 판단 대기)이다.
2) 문제가 있으면:
   - 새 버전이 있으면 `tf engine-upgrade --reason "<이유>"`.
   - `--check`가 거절되면(따라갈 곳이 main 아님) 층 규칙 2절의 pip 재설치 명령을 그대로(따옴표 없이 — 허용 목록이 그 글자로 열려 있다):
     `/Users/stella/workspace/moonlet/.venv/bin/pip install --force-reinstall --no-deps git+ssh://git@github.com/vulpeszerda/taskforce-engine.git@main`
     → `python3 bin/dvops.py tf-check`의 `requested_revision`이 `main`이 아니면 재시작하지 않고 "실패하면".
3) 확인 걸기: `tf send /DV ops --title "tf 재설치 뒤 확인(<이 ID>)" --body "<한 일과 볼 것>" --data '{"action":"check_tf","target":"<이 ID>"}'`. `notes/<티켓>-tf.md`에 1)·2)를 적는다.
4) report("재설치함, 확인은 <3)의 티켓>") → done → pip으로 고쳤을 때만 맨 마지막에 `tf restart "<이유>"` 하나만 부르고 끝낸다.
5) `check_tf`: `python3 bin/dvops.py tf-check` 출력을 `## 확인`에 적어 report → done. 1이면 "실패하면".
- 실패하면: 더 손대지 않고 /Leader에 P0 report(`[tf 재설치 실패] …`, 명령과 에러 원문).
