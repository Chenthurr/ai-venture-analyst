"""
Document parsing service.

Extracts real text and tables from uploaded files. No mocked output --
every branch below actually opens and reads the file with the relevant
library.
"""
from __future__ import annotations

import csv
import io
import os
import zipfile
from typing import Tuple, List

from pypdf import PdfReader
from pptx import Presentation
import openpyxl


SUPPORTED_EXTENSIONS = {".pdf", ".pptx", ".xlsx", ".xlsm", ".csv", ".txt", ".md"}
MAX_ARCHIVE_ENTRIES = 5_000
MAX_ARCHIVE_UNCOMPRESSED_BYTES = 150 * 1024 * 1024
MAX_ARCHIVE_ENTRY_BYTES = 50 * 1024 * 1024
MAX_COMPRESSION_RATIO = 500
MAX_XLSX_SHEETS = 100
MAX_XLSX_CELLS = 500_000



def _validate_archive_limits(archive: zipfile.ZipFile) -> None:
    entries = archive.infolist()
    if len(entries) > MAX_ARCHIVE_ENTRIES:
        raise ValueError("Office document contains too many archive entries")
    if sum(item.file_size for item in entries) > MAX_ARCHIVE_UNCOMPRESSED_BYTES:
        raise ValueError("Office document expands beyond the permitted size")
    for item in entries:
        if item.file_size > MAX_ARCHIVE_ENTRY_BYTES:
            raise ValueError("Office document contains an oversized archive entry")
        if item.file_size > 1_000_000 and item.file_size / max(item.compress_size, 1) > MAX_COMPRESSION_RATIO:
            raise ValueError("Office document has a suspicious compression ratio")


def validate_file_signature(file_path: str, filename: str) -> None:
    """Reject files whose content does not match the declared supported type."""
    ext = os.path.splitext(filename)[1].lower()
    with open(file_path, "rb") as source:
        header = source.read(8)

    if ext == ".pdf":
        valid = header.startswith(b"%PDF-")
    elif ext in {".pptx", ".xlsx", ".xlsm"}:
        valid = zipfile.is_zipfile(file_path)
        if valid:
            try:
                with zipfile.ZipFile(file_path) as archive:
                    _validate_archive_limits(archive)
                    names = set(archive.namelist())
                    if ext == ".pptx":
                        valid = "[Content_Types].xml" in names and any(n.startswith("ppt/") for n in names)
                    else:
                        valid = "[Content_Types].xml" in names and any(n.startswith("xl/") for n in names)
            except zipfile.BadZipFile as exc:
                raise ValueError("Office document archive is invalid") from exc
    else:
        # CSV, TXT and Markdown are expected to be text, not binary payloads.
        valid = b"\x00" not in header
        if valid:
            try:
                with open(file_path, "r", encoding="utf-8") as source:
                    source.read(4096)
            except UnicodeDecodeError:
                valid = False

    if not valid:
        raise ValueError("File content does not match its declared extension")

def detect_file_type(filename: str) -> str:
    ext = os.path.splitext(filename)[1].lower()
    return {
        ".pdf": "pdf",
        ".pptx": "pptx",
        ".xlsx": "xlsx",
        ".xlsm": "xlsx",
        ".csv": "csv",
        ".txt": "text",
        ".md": "markdown",
    }.get(ext, "unknown")


def parse_pdf(file_path: str) -> Tuple[str, List[List[List[str]]]]:
    """Returns (full_text, tables). PDF table extraction here is heuristic:
    pypdf doesn't do true table detection, so we extract text per page;
    real table structure recognition is layered on for xlsx/csv sources."""
    reader = PdfReader(file_path)
    if len(reader.pages) > 500:
        raise ValueError("PDF contains more than 500 pages")
    pages_text = []
    for i, page in enumerate(reader.pages):
        text = page.extract_text() or ""
        pages_text.append(f"\n--- Page {i + 1} ---\n{text}")
    return "".join(pages_text), []


def parse_pptx(file_path: str) -> Tuple[str, List[List[List[str]]]]:
    prs = Presentation(file_path)
    if len(prs.slides) > 500:
        raise ValueError("Presentation contains more than 500 slides")
    slides_text = []
    tables: List[List[List[str]]] = []
    for i, slide in enumerate(prs.slides):
        slide_lines = [f"\n--- Slide {i + 1} ---"]
        for shape in slide.shapes:
            if shape.has_text_frame:
                for para in shape.text_frame.paragraphs:
                    line = "".join(run.text for run in para.runs)
                    if line.strip():
                        slide_lines.append(line)
            if shape.has_table:
                table_data = []
                for row in shape.table.rows:
                    table_data.append([cell.text for cell in row.cells])
                tables.append(table_data)
            if shape.shape_type == 13:  # PICTURE
                slide_lines.append("[image on slide]")
        slides_text.append("\n".join(slide_lines))
    return "\n".join(slides_text), tables


def parse_xlsx(file_path: str) -> Tuple[str, List[List[List[str]]]]:
    wb = openpyxl.load_workbook(file_path, data_only=True, read_only=True)
    all_tables: List[List[List[str]]] = []
    text_parts = []
    total_cells = 0
    try:
        if len(wb.worksheets) > MAX_XLSX_SHEETS:
            raise ValueError(f"Spreadsheet contains more than {MAX_XLSX_SHEETS} worksheets")

        for sheet in wb.worksheets:
            rows = []
            if sheet.max_row and sheet.max_row > 10_000:
                raise ValueError(f"Spreadsheet sheet '{sheet.title}' exceeds 10,000 rows")
            if sheet.max_column and sheet.max_column > 200:
                raise ValueError(f"Spreadsheet sheet '{sheet.title}' exceeds 200 columns")

            for row in sheet.iter_rows(values_only=True, max_row=10_000, max_col=200):
                total_cells += len(row)
                if total_cells > MAX_XLSX_CELLS:
                    raise ValueError(
                        f"Spreadsheet exceeds the {MAX_XLSX_CELLS:,}-cell extraction limit"
                    )
                rows.append(["" if cell is None else str(cell) for cell in row])

            # Trim fully empty trailing rows
            while rows and all(cell == "" for cell in rows[-1]):
                rows.pop()
            if rows:
                all_tables.append(rows)
                text_parts.append(f"\n--- Sheet: {sheet.title} ---\n")
                for row in rows[:200]:  # cap text sent to retrieval for each sheet
                    text_parts.append(" | ".join(row))
    finally:
        wb.close()

    return "\n".join(text_parts), all_tables


def parse_csv(file_path: str) -> Tuple[str, List[List[List[str]]]]:
    with open(file_path, newline="", encoding="utf-8") as f:
        reader = csv.reader(f)
        rows = []
        for row_number, row in enumerate(reader, start=1):
            if row_number > 10_000:
                raise ValueError("CSV contains more than 10,000 rows")
            if len(row) > 200:
                raise ValueError("CSV contains more than 200 columns")
            rows.append(row)
    text = "\n".join(" | ".join(row) for row in rows[:500])
    return text, [rows] if rows else []


def parse_text(file_path: str) -> Tuple[str, List[List[List[str]]]]:
    with open(file_path, encoding="utf-8") as f:
        return f.read(), []


def parse_document(file_path: str, file_type: str) -> Tuple[str, List[List[List[str]]]]:
    """
    Dispatches to the correct real parser. Returns (extracted_text, tables).
    Raises ValueError for unsupported types -- callers should catch this and
    mark the document as failed rather than silently faking output.
    """
    if file_type == "pdf":
        return parse_pdf(file_path)
    if file_type == "pptx":
        return parse_pptx(file_path)
    if file_type == "xlsx":
        return parse_xlsx(file_path)
    if file_type == "csv":
        return parse_csv(file_path)
    if file_type in ("text", "markdown"):
        return parse_text(file_path)
    raise ValueError(f"Unsupported file type: {file_type}")


def chunk_text(text: str, chunk_size: int = 800, overlap: int = 120) -> List[str]:
    """
    Simple sliding-window chunker measured in characters (fast, dependency-free).
    Skips empty chunks. Overlap preserves context across chunk boundaries for
    retrieval quality.
    """
    text = text.strip()
    if not text:
        return []
    chunks = []
    start = 0
    n = len(text)
    while start < n:
        end = min(start + chunk_size, n)
        chunk = text[start:end].strip()
        if chunk:
            chunks.append(chunk)
        if end == n:
            break
        start = end - overlap
    return chunks
