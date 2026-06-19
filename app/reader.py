import unicodedata
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from openpyxl import load_workbook

from app.config import COLUMN_HEADERS, COLUMNS, DEFAULT_AREA, SHEET_NAME, START_ROW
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
            raise ValueError(f"no existe la hoja requerida '{SHEET_NAME}'")

        sheet = workbook[SHEET_NAME]
        _validate_column_map(sheet)
        area = _extract_area(sheet, warnings)
        assets: list[dict[str, Any]] = []

        for row_number in range(START_ROW, sheet.max_row + 1):
            nombre_activo = sheet[f"{COLUMNS.nombre_activo}{row_number}"].value
            if normalize_text(nombre_activo) == "":
                continue

            codigo = sheet[f"{COLUMNS.codigo_activo}{row_number}"].value
            asset = {
                "archivo_origen": str(path),
                "nombre_archivo": path.name,
                "area": area,
                "fila_excel": row_number,
                "codigo_activo": codigo,
                "nombre_activo": nombre_activo,
                "descripcion": sheet[f"{COLUMNS.descripcion}{row_number}"].value,
                "custodio": sheet[f"{COLUMNS.custodio}{row_number}"].value,
                "propietario": sheet[f"{COLUMNS.propietario}{row_number}"].value,
                "responsable": sheet[f"{COLUMNS.responsable}{row_number}"].value,
                "clasificacion_final": sheet[f"{COLUMNS.clasificacion_final}{row_number}"].value,
                "importancia_activo": sheet[f"{COLUMNS.importancia_activo}{row_number}"].value,
            }
            validation = validate_asset(asset)
            asset["calificado"] = validation.is_qualified
            assets.append(asset)

        return FileResult(path=path, assets=assets, warnings=warnings)
    finally:
        workbook.close()


def _extract_area(sheet: Any, warnings: list[str]) -> str:
    preferred_area = normalize_text(sheet["B18"].value)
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


def _validate_column_map(sheet: Any) -> None:
    invalid_columns: list[str] = []

    for field, expected_header in COLUMN_HEADERS.items():
        column = getattr(COLUMNS, field)
        values = (
            _normalize_header(sheet[f"{column}{row}"].value)
            for row in range(1, START_ROW)
        )
        if not any(_normalize_header(expected_header) in value for value in values):
            invalid_columns.append(f"{column} ({expected_header})")

    if invalid_columns:
        details = ", ".join(invalid_columns)
        raise ValueError(f"el mapa de columnas no coincide: {details}")


def _normalize_header(value: Any) -> str:
    text = " ".join(normalize_text(value).casefold().split())
    return "".join(
        character
        for character in unicodedata.normalize("NFD", text)
        if unicodedata.category(character) != "Mn"
    )
