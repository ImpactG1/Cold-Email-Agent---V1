"""Excel file handler for prospect data."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from openpyxl import Workbook, load_workbook
from openpyxl.worksheet.worksheet import Worksheet

from src.config import REQUIRED_COLUMNS, STATUS_COLUMNS


@dataclass
class Prospect:
    row_num: int
    prospect_full_name: str
    prospect_company_name: str
    contact_professions_email: str
    email_status: str = ""
    sent_at: str = ""
    email_subject: str = ""
    error_message: str = ""
    excel_row: int = 0

    @property
    def first_name(self) -> str:
        return self.prospect_full_name.split()[0] if self.prospect_full_name else ""

    @property
    def is_sent(self) -> bool:
        return self.email_status.lower() == "sent"

    @property
    def is_valid(self) -> bool:
        return bool(
            self.prospect_full_name.strip()
            and self.prospect_company_name.strip()
            and "@" in self.contact_professions_email
        )


class ExcelHandler:
    def __init__(self, file_path: Path):
        self.file_path = Path(file_path)
        if not self.file_path.exists():
            raise FileNotFoundError(f"Excel file not found: {self.file_path}")

    def _get_header_map(self, sheet: Worksheet) -> dict[str, int]:
        headers = {}
        for col_idx, cell in enumerate(sheet[1], start=1):
            if cell.value:
                headers[str(cell.value).strip().lower()] = col_idx
        return headers

    def _validate_columns(self, headers: dict[str, int]) -> None:
        missing = [col for col in REQUIRED_COLUMNS if col not in headers]
        if missing:
            raise ValueError(
                f"Missing required columns: {', '.join(missing)}. "
                f"Expected: {', '.join(REQUIRED_COLUMNS)}"
            )

    def _ensure_status_columns(self, sheet: Worksheet, headers: dict[str, int]) -> dict[str, int]:
        next_col = sheet.max_column + 1
        for col_name in STATUS_COLUMNS:
            if col_name not in headers:
                sheet.cell(row=1, column=next_col, value=col_name)
                headers[col_name] = next_col
                next_col += 1
        return headers

    def _read_cell(self, sheet: Worksheet, row: int, headers: dict[str, int], col: str) -> str:
        col_idx = headers.get(col)
        if not col_idx:
            return ""
        value = sheet.cell(row=row, column=col_idx).value
        return str(value).strip() if value is not None else ""

    def load_prospects(self, skip_sent: bool = True) -> list[Prospect]:
        wb = load_workbook(self.file_path)
        sheet = wb.active
        headers = self._get_header_map(sheet)
        self._validate_columns(headers)
        headers = self._ensure_status_columns(sheet, headers)

        prospects = []
        for row_idx in range(2, sheet.max_row + 1):
            row_num_raw = self._read_cell(sheet, row_idx, headers, "row_num")
            prospect = Prospect(
                row_num=int(row_num_raw) if row_num_raw.isdigit() else row_idx - 1,
                prospect_full_name=self._read_cell(sheet, row_idx, headers, "prospect_full_name"),
                prospect_company_name=self._read_cell(
                    sheet, row_idx, headers, "prospect_company_name"
                ),
                contact_professions_email=self._read_cell(
                    sheet, row_idx, headers, "contact_professions_email"
                ),
                email_status=self._read_cell(sheet, row_idx, headers, "email_status"),
                sent_at=self._read_cell(sheet, row_idx, headers, "sent_at"),
                email_subject=self._read_cell(sheet, row_idx, headers, "email_subject"),
                error_message=self._read_cell(sheet, row_idx, headers, "error_message"),
                excel_row=row_idx,
            )
            if not prospect.contact_professions_email:
                continue
            if skip_sent and prospect.is_sent:
                continue
            prospects.append(prospect)

        wb.save(self.file_path)
        wb.close()
        return prospects

    def update_prospect(
        self,
        prospect: Prospect,
        status: str,
        subject: str = "",
        error: str = "",
    ) -> None:
        wb = load_workbook(self.file_path)
        sheet = wb.active
        headers = self._get_header_map(sheet)
        headers = self._ensure_status_columns(sheet, headers)

        row = prospect.excel_row
        sheet.cell(row=row, column=headers["email_status"], value=status)
        sheet.cell(row=row, column=headers["email_subject"], value=subject)
        sheet.cell(row=row, column=headers["error_message"], value=error)
        if status == "sent":
            sheet.cell(
                row=row,
                column=headers["sent_at"],
                value=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            )

        wb.save(self.file_path)
        wb.close()


def create_sample_excel(path: Path) -> None:
    """Create a sample Excel file with the required column structure."""
    wb = Workbook()
    sheet = wb.active
    sheet.title = "Prospects"

    all_columns = REQUIRED_COLUMNS + STATUS_COLUMNS
    for col_idx, col_name in enumerate(all_columns, start=1):
        sheet.cell(row=1, column=col_idx, value=col_name)

    sample_rows = [
        (1, "Sarah Johnson", "TechRecruit Inc", "sarah.johnson@techrecruit.com"),
        (2, "Michael Chen", "Global Talent Partners", "mchen@globaltalent.com"),
        (3, "Emily Rodriguez", "HireRight Solutions", "emily.r@hireright.com"),
    ]
    for row_idx, (num, name, company, email) in enumerate(sample_rows, start=2):
        sheet.cell(row=row_idx, column=1, value=num)
        sheet.cell(row=row_idx, column=2, value=name)
        sheet.cell(row=row_idx, column=3, value=company)
        sheet.cell(row=row_idx, column=4, value=email)

    path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(path)
    wb.close()
