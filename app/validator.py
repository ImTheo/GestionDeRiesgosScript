from dataclasses import dataclass
from typing import Any


REVIEW_VALUE = "revisar"


@dataclass(frozen=True)
class AssetValidation:
    is_qualified: bool
    reasons: tuple[str, ...] = ()


def normalize_text(value: Any) -> str:
    if value is None:
        return ""
    return str(value).strip()


def is_empty(value: Any) -> bool:
    return normalize_text(value) == ""


def is_excel_error(value: Any) -> bool:
    return normalize_text(value).startswith("#")


def is_review(value: Any) -> bool:
    return normalize_text(value).casefold() == REVIEW_VALUE


def has_valid_result(value: Any) -> bool:
    return not is_empty(value) and not is_excel_error(value) and not is_review(value)


def validate_asset(asset: dict[str, Any], structure_warning: bool = False) -> AssetValidation:
    reasons: list[str] = []

    required_fields = [
        "codigo_activo",
        "nombre_activo",
        "descripcion",
        "custodio",
        "propietario",
        "responsable",
    ]
    for field in required_fields:
        if is_empty(asset.get(field)):
            reasons.append(f"{field} vacío")

    for field in ("clasificacion_final", "importancia_activo"):
        value = asset.get(field)
        if is_empty(value):
            reasons.append(f"{field} vacío")
        elif is_excel_error(value):
            reasons.append(f"{field} contiene error de Excel")
        elif is_review(value):
            reasons.append(f"{field} requiere revisión")

    if structure_warning:
        reasons.append("estructura no reconocida")

    return AssetValidation(is_qualified=len(reasons) == 0, reasons=tuple(reasons))

