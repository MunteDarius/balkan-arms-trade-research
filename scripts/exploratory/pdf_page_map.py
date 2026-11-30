import pdfplumber, sys

for path in ["data/serbia_report_2014.pdf", "data/seesac_regional_2013.pdf"]:
    print("=" * 70)
    print(path)
    with pdfplumber.open(path) as pdf:
        print("pages:", len(pdf.pages))
        for i, page in enumerate(pdf.pages, start=1):
            text = page.extract_text() or ""
            low = text.lower()
            hits = [k for k in ("bosnia", "serbia", "ammunition", "actual export", "annex") if k in low]
            ntab = len(page.extract_tables())
            if hits or ntab:
                first = text.strip().splitlines()[0][:70] if text.strip() else ""
                print(f"p{i:3d} tables={ntab} hits={','.join(hits)}  | {first}")
