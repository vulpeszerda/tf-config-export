# ST-128 원본 (출처: DV-678)

- Moonlet client의 로컬 Gradle build cache(~/.gradle)는 worktree 사이에 공유된다 — 새 worktree에서도 main과 같은 작업은 FROM-CACHE(2026-11-10 실측)
- 새 worktree 첫 빌드는 설정 단계에 약 45초(iOS klib 의존성 해석 37초 포함)가 들고, 같은 폴더를 다시 쓰면 configuration cache로 0초
- shared:ui jvmTest 전체는 약 70초, 관련 시험 하나는 약 11초; assembleDebug의 APK 묶기는 약 1.5분 — compileDebugKotlin만으로 android 컴파일 확인이 된다
- DV의 Gradle은 python3 bin/dvops.py build gradle|snap으로만 돈다(빌드 자리 2개, 고정 빌드 worktree work/build/b1·b2)
