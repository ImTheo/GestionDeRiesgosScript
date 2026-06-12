from dataclasses import dataclass


SHEET_NAME = "Activos de Información"
DEFAULT_AREA = "Área no detectada"
START_ROW = 17


@dataclass(frozen=True)
class ColumnMap:
    codigo_activo: str = "A"
    nombre_activo: str = "B"
    descripcion: str = "C"
    custodio: str = "D"
    propietario: str = "E"
    responsable: str = "F"
    clasificacion_final: str = "AS"
    importancia_activo: str = "AT"


COLUMNS = ColumnMap()
SUMMARY_COLUMNS = [
    "nombre_archivo",
    "area",
    "total_activos",
    "activos_calificados",
    "activos_no_calificados",
    "porcentaje_avance",
]
