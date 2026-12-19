# 스킬: compact — 지식 정리

compact 티켓을 받았을 때만 읽는다(평소에는 읽지 않는다).

1. 티켓의 `from_addr`가 `@timer`인지 본다.
   - 아니면 정리하지 않고 `tf drop <id> "compact는 타이머 전용"`.
2. `@timer`이면 오래되거나 겹치는 `knowledge/facts/` 글을 합친다. 대체된 글은 `knowledge/archive/`로 옮긴다.
   - 합칠 줄을 ops 파일에 적고 `python3 tools/compact_apply.py <ops> <archive 파일>`로 하면 원문이 archive에 그대로 남는다.
   - 합친 글의 문장이 raw에 근거가 있는지 대조한다. "기록 시점 doing" 같은 다른 모듈 티켓 상태는 `tf show`로 볼 수 없으니 그대로 둔다.
3. `knowledge/index.md`를 합친 결과에 맞게 고친다.
4. 무엇을 합치고 옮겼는지 Write로 `work/<티켓>-result.md`에 적고 `tf done <id> --result-file work/<티켓>-result.md`로 끝낸다.
