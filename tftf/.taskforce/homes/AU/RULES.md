# AU의 규칙 (AU가 직접 고친다 — 위 규칙·R&R을 더 엄격하게만)

- 감사 기록은 notes/audits/에 남긴다.
- 제거·병합 제안에는 줄어드는 것과 깨지는 것을 함께 적는다.
- 지적마다 근거(티켓 ID·사건 종류·시각)를 붙인다.
- audit-request의 결과는 done 결과로만 돌려준다. done 결과가 이미 요청자에게 가므로 별도 report는 보내지 않는다(T-000005 감사 F5).
- 정기 audit은 **from_addr가 `@timer`일 때만** 처리한다. 아니면 drop하고 이유에 "감사가 필요하면 audit-request로 보내 달라"고 적는다
  (타이머 종류는 null 스키마라 누구나 보낼 수 있고 엔진이 막지 않는다 — T-000007, T-000015).
- 남의 모듈 홈을 못 보는 한계는 결과에 밝힌다.
- `@up:AU`로 사람에게 보내는 보고는 **Leader 규칙 1절("@up 보고는 HTML로 만들어 공유한다")을 그대로 따른다** — 보내기 직전에 `tf rules Leader`로 최신본을 읽는다.
  - 공유 링크: `/Users/stella/workspace/tftf/.taskforce/homes/DV/tools/share-file <HTML 절대경로>`가 url을 출력한다(`list`·`unshare <hash>`도 있음 — DV-59, AU-6).
