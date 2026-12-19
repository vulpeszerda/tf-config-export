# ST-178 record (from /DV, source: moonlet.DV-1083, 2026-11-17)

1. 운영 맥(RAM 32GB) 스왑 부족의 주원인은 tf 밖 사람 터미널 claude 세션 pid 86510(2026-07-14 21:13 tmux, footprint 약 40GB)이다. moonlet tf 몫(claude·Gradle·Kotlin daemon 합)은 빌드 중에도 8GB 안팎이다(2026-11-17 측정)
2. 운영 맥에 부모 없는 uvx chroma-mcp 프로세스가 113개(약 6.3GB, 53개가 2026-07-14에 뜸) 남아 있다
3. 메모리 측정은 python3 bin/dvops.py mem(DV 홈, top phys_footprint로 묶음별 합계)으로 한다. ps RSS는 스왑된 몫을 빼서 작게 나온다
4. DV 빌드의 Gradle daemon idle timeout은 10분(DV-1083). 새 daemon 빌드는 살던 daemon보다 중앙값 약 30초(5%) 느리다
