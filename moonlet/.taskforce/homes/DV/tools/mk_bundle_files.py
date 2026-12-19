"""DV-14188: 서류 묶음 운영 확인용 시험 파일(연말정산 흉내) 만들기. 인자: 출력 폴더.
PDF 2개(글 있음, 1쪽·2쪽) · PNG 그림 1장 · hwp 흉내 1개 — 이름은 모두 novatest_ 로 시작한다."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from mk_nova_pdfs import pdf  # noqa: E402
from mk_png import png  # noqa: E402

out = Path(sys.argv[1])
out.mkdir(parents=True, exist_ok=True)
(out / "novatest_yeonmal_medical_receipt_2025.pdf").write_bytes(pdf([[
    "Medical expense payment receipt 2025 (year-end tax settlement)", "Patient: Lee Jiwoo", "Total medical payment: 1,240,000 KRW"]]))
(out / "novatest_yeonmal_card_usage_2025.pdf").write_bytes(pdf([
    ["Credit card usage statement 2025 (for year-end tax settlement)", "Page 1: Jan - Jun total 8,100,000 KRW"],
    ["Page 2: Jul - Dec total 7,450,000 KRW"]]))
(out / "novatest_yeonmal_donation_receipt.png").write_bytes(png(1200, 1600))
(out / "novatest_yeonmal_rent_contract.hwp").write_bytes(b"HWP Document File novatest")
print("\n".join(sorted(p.name for p in out.iterdir())))
