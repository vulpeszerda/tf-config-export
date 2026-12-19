"""화면 녹화(mp4)를 프레임으로 나누고 깜빡임(잠깐 바뀌었다 돌아오는 자리)을 찾는다 — DV-1110(LEADER-880).

dvops_android.py `frames`가 `uv run --with imageio-ffmpeg --with pillow`로 부른다(이 맥에 ffmpeg가 없다).
  python dvops_frames.py <mp4> <출력 폴더> [띠 높이 px=24]
  → <출력>/f0000.png …(녹화의 모든 프레임, 폭 540) · <출력>/blips.txt
깜빡임 판정: 화면을 가로 띠로 나눠 띠마다 평균 밝기를 잰다. 어떤 띠가 프레임 i에서 앞 프레임과 달라졌다가
그 뒤 3프레임 안에 앞 값으로 돌아오면 "깜빡임"으로 적는다(시각·띠 y 범위·크기).
"""
import os
import subprocess
import sys

import imageio_ffmpeg
from PIL import Image, ImageStat

src, out = sys.argv[1], sys.argv[2]
band = int(sys.argv[3]) if len(sys.argv) > 3 else 24
os.makedirs(out, exist_ok=True)
ff = imageio_ffmpeg.get_ffmpeg_exe()
# 프레임마다 한 장(번호는 차례), 시각은 showinfo의 pts_time(ffmpeg 9에는 -vsync가 없고, -frame_pts 이름은 겹쳐 덮인다)
r = subprocess.run([ff, "-i", src, "-fps_mode", "passthrough", "-vf", "scale=540:-1,showinfo", "-start_number", "0",
                    f"{out}/f%04d.png"], capture_output=True, text=True)
if r.returncode:
    sys.exit(r.stderr[-2000:])
times = [float(p.split("pts_time:")[1].split()[0]) for p in r.stderr.splitlines() if "pts_time:" in p]
names = sorted(n for n in os.listdir(out) if n.startswith("f") and n.endswith(".png"))
frames = [(n, times[i] if i < len(times) else float(i)) for i, n in enumerate(names)]
rows = []
for new, t in frames:
    im = Image.open(f"{out}/{new}").convert("L")
    w, h = im.size
    rows.append([ImageStat.Stat(im.crop((0, y, w, min(h, y + band)))).mean[0] for y in range(0, h, band)])
lines = [f"프레임 {len(frames)}개 · 띠 {band}px(폭 540 기준, 원본 y는 ×2) · 길이 {frames[-1][1] if frames else 0:.2f}초"]
TH = 1.5
for i in range(1, len(rows)):
    for b in range(len(rows[i])):
        before, now = rows[i - 1][b], rows[i][b]
        if abs(now - before) < TH:
            continue
        back = next((j for j in range(i + 1, min(len(rows), i + 4)) if abs(rows[j][b] - before) < TH), None)
        if back is not None:
            lines.append(f"깜빡임 {frames[i][0]}~{frames[back - 1][0]} t={frames[i][1]:.3f}s 띠 y={b * band}-{(b + 1) * band} "
                         f"밝기 {before:.1f}→{now:.1f}→{rows[back][b]:.1f}")
change = [f"{frames[i][0]} t={frames[i][1]:.3f}s 바뀐 띠 " + ",".join(str(b * band) for b in range(len(rows[i]))
          if abs(rows[i][b] - rows[i - 1][b]) >= TH) for i in range(1, len(rows))]
open(f"{out}/blips.txt", "w").write("\n".join(lines + ["", "# 프레임마다 바뀐 띠(y)"] + change) + "\n")
print("\n".join(lines[:60]))
