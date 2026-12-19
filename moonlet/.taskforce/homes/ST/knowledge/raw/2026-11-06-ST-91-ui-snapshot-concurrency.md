# ST-91 record (2026-11-06)

- **facts**: Moonlet scripts/ui-snapshot.sh를 두 작업본에서 동시에 돌리면 Gradle 데몬을 같이 써서 MOONLET_UI_SNAPSHOT_DIR 출력이 섞인다(전후 그림이 같아짐). 전·후 그림은 차례로 하나씩 그린다.
- **source**: DV-494

## 처리
- `facts/investigations.md`의 "Moonlet 앱 — 키보드(IME) 여백 중복과 스냅샷 한계" 절(기존 ui-snapshot 관련 사실)에 이 사실을 보탰다.
- index.md의 `ui-snapshot` 태그는 이미 investigations.md를 가리키고 있어 그대로 둔다.
