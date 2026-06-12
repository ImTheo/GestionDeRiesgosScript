from pathlib import Path

import pandas as pd
from openpyxl.styles import Font
from openpyxl.utils import get_column_letter

from app.config import SUMMARY_COLUMNS


def export_summary(summary: pd.DataFrame, output_path: Path) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output = summary.copy()
    if output.empty:
        output = pd.DataFrame(columns=SUMMARY_COLUMNS)

    with pd.ExcelWriter(output_path, engine="openpyxl") as writer:
        output.to_excel(writer, sheet_name="Resumen", index=False)
        worksheet = writer.sheets["Resumen"]
        worksheet.freeze_panes = "A2"
        worksheet.auto_filter.ref = worksheet.dimensions

        for cell in worksheet[1]:
            cell.font = Font(bold=True)

        porcentaje_column = SUMMARY_COLUMNS.index("porcentaje_avance") + 1
        for row in range(2, worksheet.max_row + 1):
            worksheet.cell(row=row, column=porcentaje_column).number_format = "0.00"

        for column_cells in worksheet.columns:
            max_length = max(
                len(str(cell.value)) if cell.value is not None else 0
                for cell in column_cells
            )
            column_letter = get_column_letter(column_cells[0].column)
            worksheet.column_dimensions[column_letter].width = max(max_length + 2, 12)

