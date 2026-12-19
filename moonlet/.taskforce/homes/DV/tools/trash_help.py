import shutil
from pathlib import Path

t = Path.home() / ".Trash" / "dv14175-trash-probe.txt"
back = Path.home() / "workspace/moonlet/.taskforce/homes/DV/work/dv14175-restored.txt"
try:
    shutil.move(str(t), str(back))
    print("moved back", back.exists(), back.read_text())
    back.unlink()
except OSError as e:
    print("restore failed", e)
