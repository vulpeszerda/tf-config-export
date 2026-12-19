# ST-204 record (출처: moonlet.DV-1237, trace LEADER-889) — 2026-11-19
- **facts**: Moonlet 스냅샷(dvops build snap)은 매번 서버 화면 JSON을 새로 만들어, 시각이 든 화면 55개쯤이 코드 변경 없이도 달라진다(PNG 510장 바이트 다름). 앱 코드만 바뀐 PR의 전/후가 같은지는 before의 json을 snap-input으로 복사해 build gradle --snap-dir로 새 코드로 다시 그린 뒤 snap-same으로 바이트 비교한다(DV-1237: 1,810장 모두 같음).

반영: facts/investigations.md — "Moonlet 앱 — 키보드(IME) 여백 중복과 스냅샷 한계" 절에 한 줄 추가. index.md에 `snap-same` 태그 추가(ui-snapshot·dvops 태그는 이미 같은 파일을 가리킴).
