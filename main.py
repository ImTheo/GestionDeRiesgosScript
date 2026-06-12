from pathlib import Path

import typer
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn

from app.processor import process_folder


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
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console,
    ) as progress:
        task = progress.add_task("Procesando archivos Excel...", total=None)

        def update(message: str) -> None:
            if verbose:
                console.print(message)
            progress.update(task, description=message)

        try:
            report = process_folder(
                input_dir=input,
                output_path=output,
                recursive=recursive,
                fail_fast=fail_fast,
                progress_callback=update,
            )
        except ValueError as exc:
            raise typer.BadParameter(str(exc)) from exc
        except RuntimeError as exc:
            console.print(f"[red]Error:[/red] {exc}")
            raise typer.Exit(code=1) from exc

    for warning in report.warnings:
        console.print(f"[yellow]Advertencia:[/yellow] {warning}")
    for error in report.errors:
        console.print(f"[red]Error:[/red] {error}")

    if report.total_assets == 0:
        console.print("[yellow]No se detectaron activos válidos para resumir.[/yellow]")
    console.print(f"[green]Resumen generado correctamente en:[/green] {report.output_path}")


if __name__ == "__main__":
    app()
