# ST-179 record (from /DV, source: moonlet.DV-1096, 2026-11-17)

1. 운영 맥(32GB) 메모리 부족의 큰 몫은 오래 켜 둔 터미널 claude 세션과 부모 없이 남은 uvx chroma-mcp였다. 2026-11-17 DV-1096에서 pid 86510(7/14부터 dialog 대기, 39.9GB)과 고아 chroma-mcp 113개(약 6GB)를 끄자 빈 RAM이 0.06GB에서 20.1GB로 늘었다.
2. 고아 chroma-mcp는 ps에서 PPID 1이고 명령줄이 'uv tool uvx ... chroma-mcp'인 것으로 찾는다. 정리는 python3 bin/dvops.py mem cleanup(DV 홈)으로 한다.
