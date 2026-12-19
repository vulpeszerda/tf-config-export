"""DV-14047 운영 확인용: 정상 zip 하나와 끝을 잘라낸 zip 하나를 만든다."""
import sys
import zipfile
from pathlib import Path

d = Path(sys.argv[1])
d.mkdir(parents=True, exist_ok=True)
ok = d / "nova-read-test.zip"
with zipfile.ZipFile(ok, "w", zipfile.ZIP_DEFLATED) as z:
    z.writestr("읽어보기.txt", "노바 읽기 시험 글입니다. 비밀번호: 없음. 숫자 4217.\n")
    z.writestr("pages/001.txt", "첫 쪽\n" * 50)
data = ok.read_bytes()
(d / "nova-read-cut.zip").write_bytes(data[: len(data) - 40])
print(ok, len(data))
