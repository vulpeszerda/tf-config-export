# ST-352 record (2026-12-16)

- **title**: UX view에서 스냅샷이 겹치면 jvmTest가 EOFException으로 깨진다(추정)
- **facts**:
  - UX 스냅샷 jvmTest EOFException(AW-518)은 같은 UX view에서 UX-440이 view-sync·스냅샷을 겹쳐 돌린 때 났다(추정)
  - 같은 커밋 9f5af31을 DV 빌드 자리에서 혼자 돌리면 통과, PNG 290개(AW-531)
- **body**: 같은 EOFException이 다시 나면 코드보다 실행 겹침부터 보라고 남긴다.
- **source**: moonlet.DV-14335

반영: facts/investigations.md "키보드(IME) 여백 중복과 스냅샷 한계" 절 — 동시 실행 섞임(DV-494) 줄 아래 하위 줄로 추가. index.md 해당 줄에 `snapshot-eof` · `실행-겹침` 태그 추가.
