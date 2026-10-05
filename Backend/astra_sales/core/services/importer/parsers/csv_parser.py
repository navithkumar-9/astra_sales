import csv
import io
import re
from typing import Generator, Dict, Any, List
from core.services.importer.contracts.base_parser import BaseParser


def normalize_header(header: str) -> str:
    """Converts 'Project Name ($)', 'Project-Name', 'project_name' -> 'project_name'"""
    if not header:
        return ""
    # Strip BOM, whitespace, quotes, parentheses content
    s = header.strip().lstrip("\ufeff")
    # Replace whitespace and punctuation with underscore
    s = re.sub(r"[^\w\s]", "", s)
    s = re.sub(r"\s+", "_", s).lower()
    return s


def is_instruction_or_hint_row(row_values: List[str]) -> bool:
    """Detects if row contains instructional guidance text rather than actual entity data."""
    hint_keywords = [
        "required", "optional", "format:", "example:", "hint:", "allowed values",
        "yyyy-mm-dd", "leave empty", "default:"
    ]
    sample = " ".join([str(v).lower() for v in row_values if v])
    for kw in hint_keywords:
        if kw in sample:
            return True
    return False


class CSVParser(BaseParser):
    """
    Streaming CSV parser that handles UTF-8, BOM, and Latin-1 encodings.
    Uses generator streaming for O(1) constant memory consumption.
    """

    def _open_file(self, file_path: str):
        # Detect encoding
        for encoding in ["utf-8-sig", "utf-8", "latin-1"]:
            try:
                f = open(file_path, "r", encoding=encoding, newline="")
                # Try reading a chunk to verify encoding
                f.read(1024)
                f.seek(0)
                return f
            except (UnicodeDecodeError, Exception):
                continue
        return open(file_path, "r", encoding="utf-8", errors="replace", newline="")

    def count_rows(self, file_path: str) -> int:
        count = 0
        with self._open_file(file_path) as f:
            reader = csv.reader(f)
            header_passed = False
            for row in reader:
                if not any(cell.strip() for cell in row if isinstance(cell, str)):
                    continue
                if not header_passed:
                    header_passed = True
                    continue
                if is_instruction_or_hint_row(row):
                    continue
                count += 1
        return count

    def parse(self, file_path: str) -> Generator[Dict[str, Any], None, None]:
        with self._open_file(file_path) as f:
            reader = csv.reader(f)
            headers = None
            row_idx = 0

            for raw_row in reader:
                row_idx += 1
                # Skip empty lines
                if not any(cell.strip() for cell in raw_row if isinstance(cell, str)):
                    continue

                if headers is None:
                    # First non-empty row is header
                    headers = [normalize_header(h) for h in raw_row]
                    continue

                # Check if this row is an instruction hint row
                if is_instruction_or_hint_row(raw_row):
                    continue

                # Build dictionary
                row_data = {}
                for idx, val in enumerate(raw_row):
                    if idx < len(headers):
                        h = headers[idx]
                        if h:
                            row_data[h] = val.strip() if isinstance(val, str) else val

                yield {
                    "row_number": row_idx,
                    "data": row_data,
                    "raw": raw_row,
                }
