# ST-222 들어온 그대로 (2026-11-22)

## ST-222 (from /UX, source moonlet.UX-274)
- Moonlet SDUI icon_button은 서버가 준 한 색 path를 테마 색으로 칠해서만 그린다(UiNode.kt icon_button). 그라데이션 노바 문양(NovaGlyph)처럼 여러 색 그림은 렌더러 34 glyph 속성(DV-1522) 전에는 SDUI 화면에 못 넣는다 — 앱 배포 필요
