from typing import Any

import pandas as pd

from app.config import SUMMARY_COLUMNS


def summarize_assets(assets: list[dict[str, Any]]) -> pd.DataFrame:
    if not assets:
        return pd.DataFrame(columns=SUMMARY_COLUMNS)

    frame = pd.DataFrame(assets)
    grouped = (
        frame.groupby(["nombre_archivo", "area"], dropna=False)
        .agg(total_activos=("codigo_activo", "count"), activos_calificados=("calificado", "sum"))
        .reset_index()
    )
    grouped["activos_calificados"] = grouped["activos_calificados"].astype(int)
    grouped["activos_no_calificados"] = (
        grouped["total_activos"] - grouped["activos_calificados"]
    )
    grouped["porcentaje_avance"] = (
        grouped["activos_calificados"] / grouped["total_activos"] * 100
    ).fillna(0).round(2)

    return grouped[SUMMARY_COLUMNS].sort_values(["nombre_archivo", "area"]).reset_index(drop=True)
