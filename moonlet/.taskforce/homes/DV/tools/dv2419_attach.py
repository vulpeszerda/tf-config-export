import shutil, pathlib
src = pathlib.Path("work/snap-DV-2419")
out = pathlib.Path("work/dv2419-attach"); out.mkdir(exist_ok=True)
pairs = [
    ("before", "stock.phone.png"), ("after", "stock.phone.png"),
    ("before", "stock-item.phone.png"), ("after", "stock-item.phone.png"),
    ("after", "stock-item-us.phone.png"), ("after", "stock-market.phone.png"),
    ("after", "stock-sector.phone.png"), ("after", "stock-history.phone.png"),
    ("before", "stock-order-pc.desktop.png"), ("after", "stock-order-pc.desktop.png"),
]
for label, name in pairs:
    p = src / label / "png" / name
    d = out / f"{label}-{name}"
    shutil.copyfile(p, d)
    print(d, d.stat().st_size)
