"""sips가 만든 PDF를 pypdf로 읽고 줄여 붙여 본다(예외를 그대로): python tools/pdf_probe.py <pdf>"""
import io
import sys
import traceback

from pypdf import PdfReader, PdfWriter

try:
    data = open(sys.argv[1], "rb").read()
    pages = list(PdfReader(io.BytesIO(data)).pages)
    p = pages[0]
    print("box", p.mediabox, len(pages))
    p.scale_by(0.2)
    print("scaled", p.mediabox)
    w = PdfWriter()
    w.add_page(p)
    w.write(io.BytesIO())
    print("ok")
except Exception:
    traceback.print_exc()
