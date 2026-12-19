---
name: ledger
description: notes/signals.md 등 장부 파일을 읽거나 새 항목을 끝에 붙일 때
---

# 장부 읽기·쓰기

- signals.md는 길다. Read로 통째로 열지 말고 Grep으로 필요한 줄만 본다(티켓 ID·`UP-`·`사람이-먼저-찾음` 등, `-C`로 앞뒤 몇 줄).
- 새 항목을 붙일 때(signals.md·effects.md 모두): Grep `^## `(-n)으로 마지막 제목 줄 번호를 찾고 → Read를 그 offset부터만 →
  Edit로 붙인다. old_string은 Read로 본 마지막 줄(들)을 그대로, new_string은 그 줄 + 새 항목.
  effects.md는 짧으니 통째로 Read해도 된다. 셸로 파일에 쓰는 꼴(`python3 -c`·`>>`)은 막히니 쓰지 않는다(LN-249).
- human-work.md·on-hold.md는 짧으니 읽어도 된다.
- notes/LN-*-result.md 같은 지난 작업 파일은 읽지 않는다.
