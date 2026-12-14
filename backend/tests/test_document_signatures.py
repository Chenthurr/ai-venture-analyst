from pathlib import Path

import pytest

from app.services.document_parser import validate_file_signature


def test_pdf_signature_accepts_pdf_header(tmp_path: Path):
    path = tmp_path / "sample.pdf"
    path.write_bytes(b"%PDF-1.7\\nexample")
    validate_file_signature(str(path), "sample.pdf")


@pytest.mark.parametrize("filename,payload", [
    ("fake.pdf", b"not a pdf"),
    ("fake.xlsx", b"plain text"),
    ("fake.pptx", b"plain text"),
])
def test_document_signature_rejects_extension_mismatch(tmp_path: Path, filename: str, payload: bytes):
    path = tmp_path / filename
    path.write_bytes(payload)
    with pytest.raises(ValueError, match="does not match"):
        validate_file_signature(str(path), filename)


def test_text_upload_rejects_binary_null_bytes(tmp_path: Path):
    path = tmp_path / "binary.txt"
    path.write_bytes(b"hello\x00world")
    with pytest.raises(ValueError, match="does not match"):
        validate_file_signature(str(path), "binary.txt")


def test_office_document_rejects_zip_bomb_ratio(tmp_path: Path):
    import zipfile

    path = tmp_path / "suspicious.xlsx"
    with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("[Content_Types].xml", b"<Types/>")
        archive.writestr("xl/workbook.xml", b"A" * 2_000_000)

    with pytest.raises(ValueError, match="compression ratio"):
        validate_file_signature(str(path), "suspicious.xlsx")
