"""DV-14733: 켬 쪽 어긋남·떡밥·전개 칸 글 보기(판정용, 보고엔 안 옮김)."""
import json
import sys

d = sys.argv[1]
for x in open(f"{d}/on-digest.jsonl"):
    r = json.loads(x)
    print(f"dg{r.get('turn')} slip={r.get('slip')!r} open={r.get('thread_open')} close={r.get('thread_close')}")
for x in open(f"{d}/on-directives.jsonl"):
    r = json.loads(x)
    print(f"dir t{r.get('turn')} slip={r.get('slip')!r} plot={r.get('plot')!r}")
