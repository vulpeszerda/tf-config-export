"""원격 조종 없이 그냥 N초 기다린다(조종 표시 창이 사라지게 하는 시험 등, DV-15266). 쓰기: python3 tools/sleep_s.py <초>"""
import sys
import time

time.sleep(float(sys.argv[1]))
print(f"{sys.argv[1]}초 기다림")
