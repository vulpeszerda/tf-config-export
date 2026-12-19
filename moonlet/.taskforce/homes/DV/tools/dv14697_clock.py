"""on-digest.jsonl의 time 줄을 고친 rp.clock_of로 다시 더해 턴별 시각을 본다. 인자: rp.py 폴더, digest 파일."""
import importlib.util
import json
import sys

spec = importlib.util.spec_from_file_location("rp", sys.argv[1] + "/rp.py")
rp = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rp)
rows = [json.loads(x) for x in open(sys.argv[2]) if x.strip()]
timed = [r for r in rows if r.get("time")]
for k in range(1, len(timed) + 1):
    t, known = rp.clock_of(timed[:k], None, [])
    print(timed[k - 1]["turn"], t, rp.clock_text(t, known, ""))
