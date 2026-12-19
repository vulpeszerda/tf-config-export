# OpenRouter 기본 모델은 deepseek-chat 그대로

## ST-281 (from /Leader, source UP-335, 2026-11-25)
- OpenRouter 기본 모델(OpenCode·OpenRouter 채팅 공용)은 deepseek/deepseek-chat 그대로 둔다(UP-335 라, 2026-11-25, 코멘트 없음, 추천 OpenCode만 deepseek-v4.1-flash와 다름, 이유 모름).
- OpenCode가 도구를 안 부르고 글로 끝나는 때(issue #909)가 남는 것을 알리고 물은 답이다. 같은 시험 결과만으로 모델 교체를 다시 묻지 않는다.
- 이 결정은 기본 모델 값에 한한다. 폴더 읽기가 거절되면 답 없이 끝나는 고장(issue #915)은 따로다.
- 앞선 조회 ST-278에서는 이 주제의 결정이 없었다.

## ST가 UP-335 원문에서 확인한 것
- 답: "keep: 라. 그대로"(@outer, 코멘트 없음). 선택지 가(OpenCode만 deepseek-v4.1-flash, 추천) · 나(둘 다 deepseek-v4.1-flash) · 다(둘 다 claude-haiku-5.5) · 라(그대로).
- 질문에 적힌 시험(DV-1871, 끝을 본 것 가운데 글로 끝난 수): 가·나 모델 4번 중 0, 다 모델 3번 중 0, 지금 모델 오늘 3번 중 1·앞 시험 2번 중 2.
- 질문에 적힌 값(2026-11-25 OpenRouter 공개 목록, 100만 토큰 입력/출력): deepseek-v4.1-flash $0.14/$0.42, claude-haiku-5.5 $0.10/$0.50, 지금 deepseek-chat $0.257/$1.029.
- 모델을 직접 고른 대화는 어느 안이든 안 바뀐다.
