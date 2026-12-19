"""DV-3748: 스냅샷 화면 JSON 폴더를 복사하며 grid 노드를 그 자식 카드로 평평하게 푼다(같은 JSON으로 1열 = 평평한 화면인지 맞대기용).
python3 tools/grid_flatten.py <원본 json 폴더> <새 json 폴더> [이름 접두어...]  — 접두어를 주면 그 이름으로 시작하는 파일만."""
import json
import os
import sys


def flat(v):
    if isinstance(v, list):
        out = []
        for x in v:
            if isinstance(x, dict) and x.get("type") == "grid":
                out.extend(flat(x.get("children") or []))
            else:
                out.append(flat(x))
        return out
    if isinstance(v, dict):
        return {k: flat(x) for k, x in v.items()}
    return v


def main():
    src, dst, *prefix = sys.argv[1:]
    os.makedirs(dst, exist_ok=True)
    n = g = 0
    for name in sorted(os.listdir(src)):
        if not name.endswith(".json") or (prefix and not any(name.startswith(p) for p in prefix)):
            continue
        with open(os.path.join(src, name), encoding="utf-8") as f:
            text = f.read()
        g += text.count('"type": "grid"') + text.count('"type":"grid"')
        with open(os.path.join(dst, name), "w", encoding="utf-8") as f:
            json.dump(flat(json.loads(text)), f, ensure_ascii=False)
        n += 1
    print(f"복사 {n}개 · 푼 grid {g}개 → {dst}")


main()
