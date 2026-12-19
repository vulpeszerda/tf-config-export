"""DV-14321: 이 맥(맥미니) 홈 디스크의 실제 사용량을 앱 기기 시트 글 꼴(FilesStorage.kt diskSize·usageLine·nearlyFull·freeLine)로 찍는다(읽기만)."""

import shutil
from pathlib import Path


def disk_size(n: int) -> str:
    if n < 1024:
        return f"{n}B"
    v = float(n)
    for unit in ("KB", "MB", "GB", "TB"):
        v /= 1024
        if v < 1024 or unit == "TB":
            if v >= 10:
                return f"{round(v)}{unit}"
            s = f"{round(v * 10) / 10}{unit}"
            return s.replace(f".0{unit}", unit)
    return f"{n}B"


d = shutil.disk_usage(Path.home())
used = d.total - d.free
print(f"{disk_size(used)} / {disk_size(d.total)} 사용")
print(f"비율 {used / d.total:.3f} · 90% 넘음 {used / d.total > 0.9} · 남은 공간 {disk_size(d.free)}")
