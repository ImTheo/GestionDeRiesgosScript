from dataclasses import dataclass


SHEET_NAME = "Activos de Información"
DEFAULT_AREA = "Área no detectada"
START_ROW = 18


@dataclass(frozen=True)
class ColumnMap:
    codigo_activo: str = "D"
    nombre_activo: str = "E"
    descripcion: str = "F"
    custodio: str = "I"
    propietario: str = "H"
    responsable: str = "J"
    clasificacion_final: str = "AI"
    importancia_activo: str = "AJ"


COLUMNS = ColumnMap()
COLUMN_HEADERS = {
    "codigo_activo": "código de activo",
    "nombre_activo": "nombre activo",
    "descripcion": "descripción",
    "custodio": "custodio",
    "propietario": "propietario de activo",
    "responsable": "responsable",
    "clasificacion_final": "clasificación final",
    "importancia_activo": "importancia del activo",
}
SUMMARY_COLUMNS = [
    "nombre_archivo",
    "area",
    "total_activos",
    "activos_calificados",
    "activos_no_calificados",
    "porcentaje_avance",
]
