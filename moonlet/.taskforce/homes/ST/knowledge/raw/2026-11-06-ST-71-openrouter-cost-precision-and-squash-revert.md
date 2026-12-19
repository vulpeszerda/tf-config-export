# ST-71 원천 — 그리핀 OpenRouter 비용 저장·squash 되돌림 (DV-443)

- Moonlet 그리핀 OpenRouter 턴의 usage(OpenRouter 스트림 끝)는 `prompt_tokens`·`completion_tokens`·`total_tokens`·`cost`(달러)·`is_byok`·`*_details` 칸을 준다(ST-68에 이미 기록). 엔진은 턴 비용을 소수 6자리로 저장한다.
- 2026-11-06 Moonlet PR #286(DV-432)의 squash 머지가 그 사이 main에 들어간 #280·#281·#283·#284·#285를 지웠다. #287이 3-way로 다시 합쳐 복구했다. 오래 산 브랜치를 머지한 뒤에는 머지 커밋의 `git show --stat`이 그 PR 파일만인지 본다.

source: DV-443
