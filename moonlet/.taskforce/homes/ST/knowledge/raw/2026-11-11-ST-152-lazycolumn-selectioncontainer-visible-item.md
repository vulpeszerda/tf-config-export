# ST-152 — LazyColumn + SelectionContainer 첫 보이는 줄 오판 (원본, moonlet.DV-825)

## facts
- Moonlet Compose LazyColumn: 항목을 SelectionContainer(SelectableText)로 감싸면 화면 위로 벗어난 항목 하나가 layoutInfo.visibleItemsInfo에 함께 들어온다. 보이는 첫 줄을 셀 때는 visibleItemsInfo.first 대신 index >= firstVisibleItemIndex로 거른다(그리핀 스크롤 자리 기억이 한 줄 위를 적던 원인, PR #530).

## source
- moonlet.DV-825
