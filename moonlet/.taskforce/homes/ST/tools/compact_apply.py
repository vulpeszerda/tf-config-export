"""compact: facts 줄을 합치며 바뀌기 전 원문을 archive에 그대로 남긴다.
쓰기: python3 tools/compact_apply.py <ops 파일> <archive 파일>
ops 꼴: `@@ <facts 파일> <줄,줄,...> | <제목>` 다음 줄부터 새 글(비면 지움). 줄 번호는 모두 고치기 전 기준.
첫 줄 번호 자리에 새 글이 들어가고 나머지 줄은 빠진다.
"""
import pathlib
import sys

facts = pathlib.Path(__file__).resolve().parent.parent / "knowledge" / "facts"
ops = []
for line in pathlib.Path(sys.argv[1]).read_text().splitlines():
    if line.startswith("@@ "):
        head, title = line[3:].split(" | ", 1)
        name, nums = head.split()
        ops.append((name, [int(n) for n in nums.split(",")], title, []))
    elif ops:
        ops[-1][3].append(line)

archive = pathlib.Path(sys.argv[2])
if archive.exists():
    sys.exit(f"이미 있음: {archive}")
src, new, out = {}, {}, ["# compact로 대체된 원문", "", "facts를 합치면서 고쳐 쓴 줄의 바뀌기 전 원문이다. 지금 사실은 facts 쪽을 본다."]
for name, nums, title, text in ops:
    if name not in src:
        src[name] = (facts / name).read_text().splitlines()
        new[name] = dict(enumerate(src[name], 1))
    while text and not text[-1].strip():
        text.pop()
    out += ["", f"## {name} — {title}"] + [src[name][n - 1] for n in nums if src[name][n - 1].strip()]
    for n in nums:
        if new[name][n] is None or new[name][n] != src[name][n - 1]:
            sys.exit(f"두 번 고친 줄: {name} {n}")
        new[name][n] = None
    if text:
        new[name][nums[0]] = "\n".join(text)
archive.write_text("\n".join(out) + "\n")
for name, lines in new.items():
    (facts / name).write_text("\n".join(v for v in lines.values() if v is not None) + "\n")
    print(name, len(src[name]), "→", sum(v.count("\n") + 1 for v in lines.values() if v is not None), "줄")
