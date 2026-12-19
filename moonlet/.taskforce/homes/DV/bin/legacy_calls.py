"""DV-5189: 그리핀 옛 길(5단계 걷기 후보)이 기간 안에 불렸나 — 운영 이용 기록(moonlet.db usage_events) 읽기 전용.

  python3 bin/dvops.py legacy-calls <시작일> <끝일> [화면 like=admin.cc%]
    날짜는 KST YYYY-MM-DD(끝일 포함). 서버가 남긴 screen·action·request 줄을
    (종류 · 화면 · detail · 플랫폼 · 앱 버전)별 수 · 기기 수 · 처음·마지막 시각(KST)으로 찍는다.
    REST 데이터 길은 detail=native(목록·새 세션·작은 화면), state·git(새 길), SDUI 화면은 detail 없음, SDUI 액션은 detail=동작 이름.
"""
import sqlite3
import sys

DB = "file:/Users/stella/srv/moonlet/data/moonlet.db?mode=ro"


def main(start, end, like="admin.cc%"):
    db = sqlite3.connect(DB, uri=True)
    k = "datetime(at,'+9 hours')"
    rows = db.execute(
        f"select name, target, coalesce(detail,'-'), coalesce(platform,'-'), coalesce(app_version,'-'), count(*), "
        f"count(distinct device_id), min({k}), max({k}) from usage_events where source='server' "
        f"and name in ('screen','action','request') and target like ? and {k} between ? and ? "
        "group by 1,2,3,4,5 order by 2,1,3,4,5", (like, f"{start} 00:00:00", f"{end} 23:59:59")).fetchall()
    print("종류 · 화면 · detail · 플랫폼 · 버전 | 수 · 기기 수 · 처음 · 마지막 (KST)")
    for r in rows:
        print(*r[:5], "|", *r[5:])
    print(f"== 줄 {len(rows)}개 · 합 {sum(r[5] for r in rows)}")
    return 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:]))
