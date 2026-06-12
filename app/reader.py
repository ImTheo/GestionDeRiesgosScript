from dataclasses import dataclass
from pathlib import Path
from typing import Any

from openpyxl import load_workbook
from openpyxl.utils.cell import column_index_from_string

from app.config import COLUMNS, DEFAULT_AREA, SHEET_NAME, START_ROW
from app.validator import normalize_text, validate_asset


@dataclass(frozen=True)
class FileResult:
    path: Path
    assets: list[dict[str, Any]]
    warnings: list[str]


def find_xlsx_files(input_dir: Path, recursive: bool = False) -> list[Path]:
    pattern = "**/*.xlsx" if recursive else "*.xlsx"
    return sorted(
        path
        for path in input_dir.glob(pattern)
        if path.is_file() and not path.name.startswith("~$")
    )


def read_asset_file(path: Path) -> FileResult:
    warnings: list[str] = []

    workbook = load_workbook(path, data_only=True, read_only=True)
    try:
        if SHEET_NAME not in workbook.sheetnames:
            sheet = workbook.active
            warnings.append(
                f"No existe la hoja exacta '{SHEET_NAME}'; se usará la hoja activa '{sheet.title}'."
            )
        else:
            sheet = workbook[SHEET_NAME]

        area = _extract_area(sheet, warnings)
        structure_warning = _has_structure_warning(sheet, warnings)
        assets: list[dict[str, Any]] = []

        for row_number in range(START_ROW, sheet.max_row + 1):
            codigo = sheet[f"{COLUMNS.codigo_activo}{row_number}"].value
            if normalize_text(codigo) == "":
                continue

            asset = {
                "archivo_origen": str(path),
                "nombre_archivo": path.name,
                "area": area,
                "fila_excel": row_number,
                "codigo_activo": codigo,
                "nombre_activo": sheet[f"{COLUMNS.nombre_activo}{row_number}"].value,
                "descripcion": sheet[f"{COLUMNS.descripcion}{row_number}"].value,
                "custodio": sheet[f"{COLUMNS.custodio}{row_number}"].value,
                "propietario": sheet[f"{COLUMNS.propietario}{row_number}"].value,
                "responsable": sheet[f"{COLUMNS.responsable}{row_number}"].value,
                "clasificacion_final": sheet[f"{COLUMNS.clasificacion_final}{row_number}"].value,
                "importancia_activo": sheet[f"{COLUMNS.importancia_activo}{row_number}"].value,
            }
            validation = validate_asset(asset, structure_warning=structure_warning)
            asset["calificado"] = validation.is_qualified
            assets.append(asset)

        return FileResult(path=path, assets=assets, warnings=warnings)
    finally:
        workbook.close()


def _extract_area(sheet: Any, warnings: list[str]) -> str:
    preferred_area = normalize_text(sheet["B7"].value)
    if preferred_area:
        return preferred_area

    for row in sheet.iter_rows():
        for cell in row:
            if normalize_text(cell.value).casefold() == "área:":
                right_cell = sheet.cell(row=cell.row, column=cell.column + 1)
                detected_area = normalize_text(right_cell.value)
                if detected_area:
                    return detected_area

    warnings.append("No se pudo detectar el área; se usará 'Área no detectada'.")
    return DEFAULT_AREA


def _has_structure_warning(sheet: Any, warnings: list[str]) -> bool:
    at_index = column_index_from_string(COLUMNS.importancia_activo)
    if sheet.max_column < at_index:
        warnings.append("La hoja no tiene suficientes columnas para llegar hasta AT.")
        return True

    suspicious_headers = _suspicious_result_headers(sheet)
    if suspicious_headers:
        warnings.append(
            "No se reconocen encabezados cercanos a AS/AT; los activos se contarán como no calificados."
        )
        return True

    return False


def _suspicious_result_headers(sheet: Any) -> bool:
    header_rows = range(max(1, START_ROW - 5), START_ROW)
    as_values = [
        normalize_text(sheet[f"{COLUMNS.clasificacion_final}{row}"].value).casefold()
        for row in header_rows
    ]
    at_values = [
        normalize_text(sheet[f"{COLUMNS.importancia_activo}{row}"].value).casefold()
        for row in header_rows
    ]

    has_any_header = any(as_values) or any(at_values)
    if not has_any_header:
        return False

    as_ok = any("clasificación final" in value or "clasificacion final" in value for value in as_values)
    at_ok = any("importancia" in value and "activo" in value for value in at_values)
    return not (as_ok and at_ok)
