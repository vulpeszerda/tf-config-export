"""DV-14186: 파일 노바 운영 확인용 시험 PDF(글 있는 것, ASCII) 만들기. 인자: 출력 폴더."""
import sys
from pathlib import Path


def pdf(pages: list[list[str]]) -> bytes:
    n = len(pages)
    objs = [b"<</Type/Catalog/Pages 2 0 R>>",
            b"<</Type/Pages/Kids[" + b" ".join(b"%d 0 R" % (4 + 2 * i) for i in range(n)) + b"]/Count %d>>" % n,
            b"<</Type/Font/Subtype/Type1/BaseFont/Helvetica>>"]
    for i, lines in enumerate(pages):
        body = b"BT /F1 11 Tf 40 760 Td 14 TL " + b" ".join(b"(" + ln.encode() + b") '" for ln in lines) + b" ET"
        objs.append(b"<</Type/Page/Parent 2 0 R/MediaBox[0 0 612 792]/Contents %d 0 R/Resources<</Font<</F1 3 0 R>>>>>>" % (5 + 2 * i))
        objs.append(b"<</Length " + str(len(body)).encode() + b">>stream\n" + body + b"\nendstream")
    out, offsets = bytearray(b"%PDF-1.4\n"), []
    for i, o in enumerate(objs, 1):
        offsets.append(len(out))
        out += str(i).encode() + b" 0 obj\n" + o + b"\nendobj\n"
    xref = len(out)
    out += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objs) + 1) + b"".join(b"%010d 00000 n \n" % o for o in offsets)
    out += b"trailer<</Size %d/Root 1 0 R>>\nstartxref\n" % (len(objs) + 1) + str(xref).encode() + b"\n%%EOF"
    return bytes(out)


def contract(deposit: str, rent: str, end: str) -> list[list[str]]:
    pages = []
    for p in range(1, 31):
        lines = [f"Apartment Lease Agreement - page {p}"]
        if p == 1:
            lines += ["Landlord: Kim Minsu. Tenant: Lee Jiwoo.", "Address: 12 Hangang-ro, Seoul.",
                      f"Article 1. Deposit: KRW {deposit}.", f"Article 2. Monthly rent: KRW {rent}, due on the 5th.",
                      f"Article 3. Term: 2025-03-01 to {end}."]
        elif p == 17:
            lines += ["Article 9. Early termination: tenant must give 2 months notice;",
                      "the penalty is one month of rent."]
        else:
            lines += [f"Article {p + 2}. General clause {p}: the parties shall act in good faith.",
                      "Repairs under KRW 100,000 are the tenant's responsibility." if p % 2 else "Pets are not allowed without consent."]
        pages.append(lines)
    return pages


def main() -> None:
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    (out / "novatest_school_notice.pdf").write_bytes(pdf([[
        "Haneul Elementary School - Field Trip Notice", "Destination: National Science Museum.",
        "Trip date: 2027-01-22 (Fri).", "Consent form deadline: 2027-01-15 (Fri), submit to homeroom teacher.",
        "Fee: KRW 18,000 per student."]]))
    (out / "novatest_lease_v1.pdf").write_bytes(pdf(contract("50,000,000", "800,000", "2027-02-28")))
    (out / "novatest_lease_v2.pdf").write_bytes(pdf(contract("50,000,000", "850,000", "2028-02-29")))
    (out / "novatest_car_insurance.pdf").write_bytes(pdf([[
        "Hanbit Insurance - Car Insurance Policy", "Policy no. HB-2026-0042. Insured car: 12GA 3456.",
        "Coverage period: 2026-03-02 to 2027-03-02.", "Annual premium: KRW 840,000."]]))
    for f in sorted(out.glob("novatest_*.pdf")):
        print(f, f.stat().st_size)


if __name__ == "__main__":
    main()
