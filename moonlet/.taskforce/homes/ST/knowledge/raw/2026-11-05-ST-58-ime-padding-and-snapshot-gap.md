# ST-58 record (2026-11-05, from DV-404)

## facts
- Moonlet 앱 뿌리(MoonletApp)의 safeDrawingPadding()이 이미 키보드(IME) 높이만큼 본문을 줄인다. 그 안의 화면에서 WindowInsets.ime 높이를 또 여백으로 주면 키보드 높이만큼 빈칸이 생긴다(그리핀 입력창 버그, PR #252).
- Moonlet 화면 스냅샷(scripts/ui-snapshot.sh)의 키보드 장면(*.ime)은 화면 높이만 줄여 그린 것이라 실제 IME inset 버그를 재현하지 못한다.

## source
DV-404
