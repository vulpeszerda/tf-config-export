---
name: engine-issue
description: "엔진 레포(vulpeszerda/taskforce-engine)에 issue를 올릴 때(engine-issue · 기다릴 대상이 없어 tf 기능이 필요할 때) — 중복·같은 파일 issue 묶기, 등록, depends-on"
---

# 스킬 engine-issue — 엔진 레포에 issue 올리기 (engine-issue · 기다릴 대상이 없어 tf 기능이 필요할 때)
엔진에는 issue 등록만 한다(코드·PR·머지 금지, R&R).
1) 원칙·있는 기능·중복 확인(#502): `git -C work/taskforce-engine pull -q --ff-only` 뒤 `work/taskforce-engine/docs/INTERFACE.md`(0절 원칙)·`docs/ENGINE.md`를 핵심어로 Grep 해, 안이 원칙을 바꾸는지와 이미 있는 기능(`[[hooks]]`·`[gates]`·`[[timers]]`·`tf` 명령)으로 되는지 보고 그 결과를 issue 본문과 판정 요청에 적는다(있는 기능으로 되면 올리지 않고 그 방법으로 done). 작업본이 없으면 `git clone -q git@github.com:vulpeszerda/taskforce-engine.git work/taskforce-engine`.
   그다음 중복·같은 파일: `gh issue list -R vulpeszerda/taskforce-engine --state open --search "<핵심어>"`, 고칠 파일을 알면 `--search "<파일 경로>"`도.
   - 같은 것이 열려 있으면 새로 올리지 않고 그 링크로 done(필요하면 근거를 코멘트로 더한다).
   - 다른 문제라도 같은 파일을 고치는 열린 issue가 구현 중(`in-progress`)이 아니면 묶는다 — issue 하나의 처리 사슬(등록→판정→구현·머지→보고→홈 반영)은 고칠 양과 관계없이 비용이 거의 같다. `gh issue view <N> -R … --json body`로 본문을 받아 끝에 `## 추가 범위` 단락을 붙인 파일로 `gh issue edit <N> -R … --body-file <파일>` 뒤 그 링크로 done.
   - 그 issue가 구현 중이면 새로 올리고 본문에 `depends-on: #N`(구현 중인 PR 범위는 바꾸지 않는다).
2) `gh issue create -R vulpeszerda/taskforce-engine -t "<title>" --body-file <파일> -l instance:moonlet`. 본문은 층 규칙 1절대로(첫 줄 요약 · 배경 · 근거 · 바라는 것).
   `instance:moonlet`(티켓 번호 접두어 `moonlet.`)으로 tftf가 사람 issue와 인스턴스 issue를 가른다 — 빼지 않는다.
   라벨이 없다고 거절되면 `gh label create instance:moonlet -R vulpeszerda/taskforce-engine` 뒤 다시 올린다.
   다른 열린 issue가 먼저 끝나야 하면 본문에 `depends-on: #N`(여럿이면 `#45, #46`).
3) 링크로 done.
