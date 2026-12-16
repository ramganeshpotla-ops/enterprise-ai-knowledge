from pathlib import Path

from pypdf import PdfWriter

from app.services.pdf_service import extract_text_from_pdf
import pytest
from pypdf.errors import PdfReadError

SAMPLE_PDF = Path(__file__).resolve().parents[1] / "sample.pdf"


def test_extract_text_from_pdf():
    extracted_text = extract_text_from_pdf(str(SAMPLE_PDF))

    assert "Northstar Solutions" in extracted_text
    assert "Document Processing Guidelines" in extracted_text


def test_extract_text_from_blank_pdf(tmp_path):
    pdf_path = tmp_path / "blank.pdf"

    writer = PdfWriter()
    writer.add_blank_page(width=300, height=300)

    with open(pdf_path, "wb") as pdf_file:
        writer.write(pdf_file)

    extracted_text = extract_text_from_pdf(str(pdf_path))

    assert extracted_text == ""

def test_extract_text_from_invalid_pdf(tmp_path):
    pdf_path = tmp_path / "invalid.pdf"
    pdf_path.write_text("This is not a PDF file")

    with pytest.raises(PdfReadError):
        extract_text_from_pdf(str(pdf_path))