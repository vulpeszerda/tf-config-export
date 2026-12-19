# ST-334 record (from /DV, source moonlet.DV-12123)
- **facts**:
  - scripts/ui-snapshot.sh는 ComicDesktopTest를 돌리지 않는다(origin/main 1ce6842 기준)
  - reader-comic-two-*·reader-comic-view-*·reader-comic-keys 장면은 python3 bin/dvops.py build gradle <ID> <W> --snap-dir <work 아래 폴더> :shared:ui:jvmTest --tests *ComicDesktopTest로 찍는다(12초)
- **배경**: PR #1022 만화 데스크톱 장면을 다음 화면 검증이 헤매지 않고 찾게.

반영: facts/investigations.md "키보드(IME) 여백 중복과 스냅샷 한계" 절 — GriffinDesktopTest 줄 바로 아래에 한 줄 추가. index.md 해당 줄에 `comic-desktop` 태그 추가.
