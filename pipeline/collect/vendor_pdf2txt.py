"""Extract the text layer of a downloaded PDF page by page (pypdf), for the vendor collectors.

Usage: python -I vendor_pdf2txt.py IN.pdf OUT.txt
pypdf is not in the project venv; the extracts in data/raw/vendor_*/pdf_text/ were made with an interpreter that
has pypdf installed. The text layer drops empty table cells, so tables are transcribed by hand (see the
vendor_*_manual.py scripts), never parsed blindly.
"""
import pathlib
import sys

import pypdf


def main(src, out):
    r = pypdf.PdfReader(str(src))
    with open(out, "w", encoding="utf-8") as f:
        for i, p in enumerate(r.pages):
            try:
                t = p.extract_text()
            except Exception as e:  # noqa: BLE001
                t = f"[extract error {e}]"
            f.write(f"\n=== PAGE {i + 1} ===\n{t}\n")
    print(out, len(r.pages))


if __name__ == "__main__":
    main(pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2]))
