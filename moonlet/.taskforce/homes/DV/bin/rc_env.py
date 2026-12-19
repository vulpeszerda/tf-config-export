"""원격 조종 설정 두 줄만 다루는 고정 스크립트 — DV-106(사람 승인 UP-69, R&R 예외 UP-71).

server.env의 다른 줄은 출력하지 않는다. 토큰 파일은 권한만 보고 내용은 읽지 않는다.
  count  — MOONLET_RC_ 로 시작하는 줄 수
  append — 정해진 두 줄 덧붙이기(이미 하나라도 있으면 아무것도 안 하고 종료 1)
  remove — 정해진 두 줄만 지우기
  token  — 토큰 파일 권한과 주인이 나인지
"""
import os
import stat
import sys

ENV = "/Users/stella/srv/moonlet/server.env"
TOKEN = "/Users/stella/srv/moonlet/secrets/rc-local.token"
LINES = ("MOONLET_RC_LOCAL_PORT=8792", f"MOONLET_RC_TOKEN_FILE={TOKEN}")


def count():
    with open(ENV) as f:
        return sum(1 for l in f if l.startswith("MOONLET_RC_"))


def main(cmd):
    if cmd == "count":
        print(count())
    elif cmd == "append":
        if count() != 0:
            print("이미 MOONLET_RC_ 줄이 있어 덧붙이지 않음")
            return 1
        with open(ENV, "a") as f:
            f.write("\n" + "\n".join(LINES) + "\n")
        print(count())
    elif cmd == "remove":
        with open(ENV) as f:
            kept = [l for l in f if l.rstrip("\n") not in LINES]
        with open(ENV, "w") as f:
            f.writelines(kept)
        print(count())
    elif cmd == "token":
        s = os.stat(TOKEN)
        print(stat.filemode(s.st_mode), s.st_uid == os.getuid())
    else:
        print("count|append|remove|token")
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else ""))
