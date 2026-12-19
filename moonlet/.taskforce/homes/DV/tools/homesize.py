"""홈 글(CHARTER·RULES·GOALS·MODULE) 글자 수 — 감사 기준선(prompt)과 견주기(DV-5992)."""
import sys

total = 0
for f in ["CHARTER.md", "RULES.md", "GOALS.md", "MODULE.md"]:
    n = len(open(f, encoding="utf-8").read())
    total += n
    print(f, n)
print("합", total, "기준선 7721 대비", f"{(total / 7721 - 1) * 100:+.1f}%")
sys.exit(0)
