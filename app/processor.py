from dataclasses import dataclass
from pathlib import Path
from typing import Callable

from app.exporter import export_summary
from app.reader import find_xlsx_files, read_asset_file
from app.summarizer import summarize_assets


ProgressCallback = Callable[[str], None]


@dataclass(frozen=True)
class ProcessReport:
    output_path: Path
    files_found: int
    files_processed: int
    total_assets: int
    warnings: tuple[str, ...]
    errors: tuple[str, ...]


@dataclass(frozen=True)
class SummaryResult:
    files_found: int
    files_processed: int
    total_assets: int
    warnings: tuple[str, ...]
    errors: tuple[str, ...]
    summary: object


def process_folder(
    input_dir: Path,
    output_path: Path,
    recursive: bool = False,
    fail_fast: bool = False,
    progress_callback: ProgressCallback | None = None,
) -> ProcessReport:
    result = build_summary(
        input_dir=input_dir,
        recursive=recursive,
        fail_fast=fail_fast,
        progress_callback=progress_callback,
    )
    export_summary(result.summary, output_path)
    _notify(progress_callback, f"Resumen generado: {output_path}")

    return ProcessReport(
        output_path=output_path,
        files_found=result.files_found,
        files_processed=result.files_processed,
        total_assets=result.total_assets,
        warnings=result.warnings,
        errors=result.errors,
    )


def build_summary(
    input_dir: Path,
    recursive: bool = False,
    fail_fast: bool = False,
    progress_callback: ProgressCallback | None = None,
) -> SummaryResult:
    if not input_dir.exists() or not input_dir.is_dir():
        raise ValueError(f"La carpeta de entrada no existe o no es válida: {input_dir}")

    files = find_xlsx_files(input_dir, recursive=recursive)
    warnings: list[str] = []
    errors: list[str] = []
    all_assets: list[dict] = []
    files_processed = 0

    if not files:
        message = "No se encontraron archivos .xlsx para procesar."
        warnings.append(message)
        _notify(progress_callback, message)
        return SummaryResult(
            files_found=0,
            files_processed=0,
            total_assets=0,
            warnings=tuple(warnings),
            errors=tuple(errors),
            summary=summarize_assets([]),
        )

    for file_path in files:
        _notify(progress_callback, f"Leyendo: {file_path.name}")
        try:
            result = read_asset_file(file_path)
            files_processed += 1
            all_assets.extend(result.assets)
            for warning in result.warnings:
                warnings.append(f"{file_path.name}: {warning}")
        except Exception as exc:
            error = f"{file_path.name}: {exc}"
            errors.append(error)
            if fail_fast:
                raise RuntimeError(error) from exc

        _notify(progress_callback, f"Procesados {files_processed}/{len(files)} archivos")

    summary = summarize_assets(all_assets)

    return SummaryResult(
        files_found=len(files),
        files_processed=files_processed,
        total_assets=len(all_assets),
        warnings=tuple(warnings),
        errors=tuple(errors),
        summary=summary,
    )


def _notify(callback: ProgressCallback | None, message: str) -> None:
    if callback is not None:
        callback(message)
