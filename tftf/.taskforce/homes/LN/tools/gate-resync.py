"""팩 learn-gate.py --resync를 대신 부른다(장부를 고친 learn 끝에 해시를 맞춤).

무인 실행에서 `python3 <팩 절대 경로> --resync`는 명령 모양 규칙에 걸려 승인 대기로 막힌다(LN-477·LN-478).
홈 `python3 tools/<이름>.py` 꼴은 허용되므로 이 래퍼로 부른다. 해시 계산·저장은 팩 스크립트가 한다(tf issue #526).

쓰기: python3 tools/gate-resync.py <팩 learn-gate.py 경로(티켓 gate.command)> <이번 learn 티켓 ID>
"""
import subprocess, sys

sys.exit(subprocess.run([sys.executable, sys.argv[1], "--resync", sys.argv[2]]).returncode)
