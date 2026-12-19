# ST-68 원천 — 그리핀 OpenRouter 키 위치와 usage 모양 (DV-443)

- 그리핀 OpenRouter 키 `~/srv/moonlet/secrets/openrouter.key`는 이크란 키 파일 `/Users/stella/workspace/harness/novel/key`로의 symlink다(UP-192 A). 이크란 `.env`에는 `IKRAN_OPENROUTER_KEY_FILE`이 없어 이크란 코드 기본 경로를 쓴다.
- OpenRouter `chat/completions` stream에 `usage:{include:true}`를 주면 끝 청크 usage에 `prompt_tokens`·`completion_tokens`·`total_tokens`·`cost`(달러)·`is_byok`·`cost_details`가 온다(2026-11-06 실측).
- 그리핀 엔진 DB `_MIGRATIONS`: 3=`cc_tf_links`(DV-438), 4=`cc_session_backends`(DV-443). 표에 줄이 없는 세션은 claude.
- 운영 엔진에서 OpenRouter 세션 확인은 `python3 bin/dvops.py cc-live-openrouter <ID>`(시험 세션은 지움).

source: DV-443
