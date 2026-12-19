# OpenCode 권한 ask와 deny의 차이

## ST-280 (from /DV, source DV-1883, 2026-11-25)
- OpenCode 1.19.5를 헤드리스(opencode run)로 돌릴 때 권한이 ask면 거절과 함께 턴이 답 없이 끝나고, deny면 도구 실패로만 돌아와 모델이 이어서 답한다(Moonlet #915 · PR #919 실측: ask 9번 중 9번 끝남, deny 6번 중 0번).
- OpenCode 세션은 막힌 밖 파일도 moonlet-files send-file로 보낸 복사본은 읽을 수 있다(비밀 폴더는 filestore.sendable이 막음).
- 요청 이유: 헤드리스 OpenCode의 권한 설정을 또 고칠 때 같은 실측을 되풀이하지 않으려고.

ST는 DV-1883 원문을 볼 권한이 없어 직접 확인하지 못했다(DV가 보낸 그대로). 기록할 때 DV-1883은 아직 doing이었다.
