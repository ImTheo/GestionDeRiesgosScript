from pathlib import Path

import typer
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn

from app.exporter import export_summary
from app.reader import find_xlsx_files, read_asset_file
from app.summarizer import summarize_assets


app = typer.Typer(help="Consolida el avance de valoración de activos de información.")
console = Console()


@app.callback()
def main() -> None:
    """Herramienta CLI para reportes de activos de información."""


@app.command()
def process(
    input: Path = typer.Option(..., "--input", "-i", help="Carpeta con archivos .xlsx."),
    output: Path = typer.Option(..., "--output", "-o", help="Ruta completa del resumen .xlsx."),
    recursive: bool = typer.Option(False, "--recursive", help="Buscar archivos .xlsx en subcarpetas."),
    verbose: bool = typer.Option(False, "--verbose", help="Mostrar detalle adicional."),
    fail_fast: bool = typer.Option(False, "--fail-fast", help="Detener al primer error grave."),
) -> None:
    if not input.exists() or not input.is_dir():
        raise typer.BadParameter(f"La carpeta de entrada no existe o no es válida: {input}")

    files = find_xlsx_files(input, recursive=recursive)
    if not files:
        console.print("[yellow]No se encontraron archivos .xlsx para procesar.[/yellow]")
        export_summary(summarize_assets([]), output)
        console.print(f"[green]Resumen vacío generado en:[/green] {output}")
        return

    all_assets: list[dict] = []
    processed_files = 0

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console,
    ) as progress:
        task = progress.add_task("Procesando archivos Excel...", total=None)
        for file_path in files:
            if verbose:
                console.print(f"[cyan]Leyendo:[/cyan] {file_path}")

            try:
                result = read_asset_file(file_path)
                processed_files += 1
                all_assets.extend(result.assets)
                for warning in result.warnings:
                    console.print(f"[yellow]Advertencia en {file_path.name}:[/yellow] {warning}")
            except Exception as exc:
                console.print(f"[red]Error procesando {file_path.name}:[/red] {exc}")
                if fail_fast:
                    raise typer.Exit(code=1) from exc

            progress.update(task, description=f"Procesados {processed_files}/{len(files)} archivos")

    summary = summarize_assets(all_assets)
    export_summary(summary, output)

    if summary.empty:
        console.print("[yellow]No se detectaron activos válidos para resumir.[/yellow]")
    console.print(f"[green]Resumen generado correctamente en:[/green] {output}")


if __name__ == "__main__":
    app()
