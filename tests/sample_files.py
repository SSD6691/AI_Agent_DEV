"""
tests/sample_files.py

Builds FICTIONAL sample files for the tests, so the test suite never needs anyone's real
documents. The main one is a one-page payslip PDF for "Alex Example" at "Example Corp" with
fake identifiers and round amounts:

    BASIC PAY 40000 + SUPPLEMENTARY ALLOWANCE 20000      = GROSS EARNINGS 60000
    PROVIDENT FUND 4800 + PROFESSION TAX 200 + INCOME TAX 5000 = GROSS DEDUCTIONS 10000
    NET PAY 50000
    PAN ABCDE1234F, PF AB/CDE/12345/678, UAN 100200300400, account 111122223333444 (all fake)

use_sample_input_folder() writes it into a temporary folder and points assistant_5's
default files folder (Input_Files) and the shared document index at that folder, so
"terminal mode" tests run against the sample instead of the real Input_Files.
The folder is deleted when the test process ends.
"""

import atexit
import io
import shutil
import tempfile
from pathlib import Path

SAMPLE_PAYSLIP = "Sample_Payslip_Dec2025.pdf"

PAYSLIP_LINES = [
    "Example Corp Private Ltd",
    "Pay Slip for the Month of DECEMBER 2025",
    "EMP CODE : 10002000 PAN : ABCDE1234F",
    "EMPNAME : Alex Example PF NO : AB/CDE/12345/678",
    "DOJ : 01/04/2020 UAN : 100200300400",
    "BANK NAME : Example Bank ACCOUNT NUMBER : 111122223333444",
    "EARNINGS AMOUNT",
    "BASIC PAY 40000",
    "SUPPLEMENTARY ALLOWANCE 20000",
    "DEDUCTIONS AMOUNT",
    "PROVIDENT FUND 4800",
    "PROFESSION TAX 200",
    "INCOME TAX 5000",
    "GROSS EARNINGS 60000 GROSS DEDUCTIONS 10000",
    "NET PAY : 50000",
    "IN WORDS : Rupees Fifty Thousand Only",
]


def make_pdf(pages):
    """
    Hand-build a small PDF with real, extractable text on each page (Helvetica, no extra libraries).

    Inputs:
        pages (list[list[str]]): The lines of text for each page.

    Returns:
        bytes: The PDF file.
    """
    def escape(text):
        """
        Escape the characters PDF strings treat specially.

        Inputs:
            text (str): One line.

        Returns:
            str: The escaped line.
        """
        return text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")

    objects = ["<< /Type /Catalog /Pages 2 0 R >>", None, "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"]
    kids = []
    for lines in pages:
        stream = "BT /F1 11 Tf 60 760 Td 16 TL " + " ".join(f"({escape(line)}) Tj T*" for line in lines) + " ET"
        objects.append(f"<< /Length {len(stream)} >>\nstream\n{stream}\nendstream")
        content_id = len(objects)
        objects.append(f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents {content_id} 0 R "
                       f"/Resources << /Font << /F1 3 0 R >> >> >>")
        kids.append(len(objects))
    objects[1] = f"<< /Type /Pages /Kids [{' '.join(f'{k} 0 R' for k in kids)}] /Count {len(kids)} >>"
    out = io.BytesIO()
    out.write(b"%PDF-1.4\n")
    offsets = []
    for number, body in enumerate(objects, start=1):
        offsets.append(out.tell())
        out.write(f"{number} 0 obj\n{body}\nendobj\n".encode("latin-1"))
    xref = out.tell()
    out.write(f"xref\n0 {len(objects) + 1}\n0000000000 65535 f \n".encode())
    for offset in offsets:
        out.write(f"{offset:010d} 00000 n \n".encode())
    out.write(f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF".encode())
    return out.getvalue()


def use_sample_input_folder():
    """
    Create a temporary folder with the fictional payslip and make it assistant_5's default files folder.

    Points toolbox.document_reader.INPUT_FOLDER at the folder and resets the shared document
    index, so the terminal-mode file tools, /files, /search and auto-context use the sample.

    Inputs:
        None.

    Returns:
        tuple[Path, str]: (the folder, the sample payslip's file name)

    Raises:
        OSError: If the temporary folder cannot be written.
    """
    from toolbox import document_reader, document_search

    folder = Path(tempfile.mkdtemp(prefix="assistant5_sample_"))
    (folder / SAMPLE_PAYSLIP).write_bytes(make_pdf([PAYSLIP_LINES]))
    atexit.register(shutil.rmtree, folder, True)
    document_reader.INPUT_FOLDER = folder
    document_search._shared_index = None
    return folder, SAMPLE_PAYSLIP
