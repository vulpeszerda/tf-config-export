# ST-55 record (2026-11-05)

- **facts**: DV 실행에서 scripts/ui-snapshot.sh <홈 안 폴더>는 돌아간다(2026-11-05). 환경변수 앞붙이기(MOONLET_UI_SNAPSHOT_DIR=… uv run)·Android emulator 명령은 권한으로 거절된다. 홈 밖(/tmp) 파일은 diff·grep이 막히므로 스냅샷은 홈 안 폴더에 쓴다.
- **source**: DV-374

## 처리
- ST-53(DV-372)이 적은 "scripts/ui-snapshot.sh 실행 자체가 막힌다"는 사실을 바로잡는다 — 실제로는 홈 안 폴더를 인자로 주면 돌아가고, 막히는 것은 환경변수 앞붙이기 명령 형태와 emulator 명령, 홈 밖 파일 접근이다.
- `facts/investigations.md`에 두 record를 합쳐 한 절로 다시 썼다.
