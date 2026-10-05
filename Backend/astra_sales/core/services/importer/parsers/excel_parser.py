import openpyxl
from datetime import datetime, date
from typing import Generator, Dict, Any, List
from core.services.importer.contracts.base_parser import BaseParser
from core.services.importer.parsers.csv_parser import normalize_header, is_instruction_or_hint_row


class ExcelParser(BaseParser):
    """
    Memory-efficient Excel parser using openpyxl streaming generator (read_only=True).
    Streams row by row to prevent loading huge workbook DOM into memory.
    """

    def count_rows(self, file_path: str) -> int:
        wb = openpyxl.load_workbook(file_path, read_only=True, data_only=True)
        sheet = wb.active
        count = 0
        header_passed = False
        try:
            for row in sheet.iter_rows(values_only=True):
                if not any(row):
                    continue
                row_str_list = [str(c).strip() for c in row if c is not None]
                if not any(row_str_list):
                    continue
                if not header_passed:
                    header_passed = True
                    continue
                if is_instruction_or_hint_row(row_str_list):
                    continue
                count += 1
        finally:
            wb.close()
        return count

    def parse(self, file_path: str) -> Generator[Dict[str, Any], None, None]:
        wb = openpyxl.load_workbook(file_path, read_only=True, data_only=True)
        sheet = wb.active
        headers = None
        row_idx = 0

        try:
            for raw_row in sheet.iter_rows(values_only=True):
                row_idx += 1
                if not any(raw_row):
                    continue
                row_str_list = [str(c).strip() for c in raw_row if c is not None]
                if not any(row_str_list):
                    continue

                if headers is None:
                    headers = [normalize_header(str(c or "")) for c in raw_row]
                    continue

                if is_instruction_or_hint_row(row_str_list):
                    continue

                row_data = {}
                for idx, cell_val in enumerate(raw_row):
                    if idx < len(headers):
                        h = headers[idx]
                        if not h:
                            continue
                        # Format dates/times cleanly
                        if isinstance(cell_val, (datetime, date)):
                            row_data[h] = cell_val.strftime("%Y-%m-%d")
                        elif cell_val is not None:
                            val_str = str(cell_val).strip()
                            # Strip .0 from integer-like numbers in excel (e.g. 100.0 -> 100)
                            if val_str.endswith(".0") and val_str[:-2].isdigit():
                                val_str = val_str[:-2]
                            row_data[h] = val_str
                        else:
                            row_data[h] = ""

                yield {
                    "row_number": row_idx,
                    "data": row_data,
                    "raw": list(raw_row),
                }
        finally:
            wb.close()
